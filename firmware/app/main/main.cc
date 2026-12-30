// Event detection on the ESP32-S3 for the practical test (Praxistest).
// Shelly (every 1 s) -> 8-s grid -> jump >= 15 W -> wait 2 points -> window 6 + anchor + 2
// -> same preprocessing as training -> INT8 TCN -> event on the web page + log files in flash.
// The rules are the same as in the REFIT preprocessing (E6, E7, E12, E18, E20, E27).
// Task 2 (E45): 8-s grid -> 1-min mean -> last 60 minutes -> INT8 TCN -> anomaly score every minute (F3)
// -> every 10 minutes: score >= threshold? -> hint on the web page (F4).
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <sys/time.h>
#include <time.h>

#include "cJSON.h"
#include "esp_event.h"
#include "esp_http_client.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_sntp.h"
#include "esp_spiffs.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "nvs_flash.h"

#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/schema/schema_generated.h"

#include "anomaly_model_data.h"
#include "anomaly_profile.h"
#include "config.h"
#include "model_data.h"
#include "preprocess.h"
#include "secrets.h"

static const char *TAG = "app";

// ---------------------------------------------------------------- shared state
#define RING_SIZE 32                 // last grid points (window needs 9)
#define MAX_EVENTS 200               // last events kept in RAM for the web page

struct Event {
    int64_t anchor_epoch;            // time of the anchor grid point (0 = clock not set yet)
    int64_t report_epoch;            // time the event was reported
    int64_t anchor_uptime_s;
    int64_t report_uptime_s;
    int cls;                         // index in MODEL_LABELS
    float prob;                      // highest class probability
    float jump_w;                    // jump at the anchor
    bool unknown;                    // prob < CONF_THRESHOLD (E21 B)
};

static SemaphoreHandle_t g_lock;
static float g_ring[RING_SIZE];      // grid values in W (NAN = gap)
static int64_t g_ring_epoch[RING_SIZE];
static int64_t g_ring_uptime[RING_SIZE];
static long g_n = -1;                // index of the newest grid point (absolute counter)
static float g_last_power = NAN;     // newest value from the Shelly
static float g_last_freezer = NAN;   // newest value from the second Shelly (ground truth freezer)
static int g_truth_count = 0;
static unsigned g_poll_ok = 0, g_poll_fail = 0;
static Event g_events[MAX_EVENTS];
static int g_event_count = 0;        // total number of events (ring index = count % MAX_EVENTS)
static bool g_storage_ok = false;

// task 2 (anomaly detection)
#define MAX_HINTS 20                 // last hints kept in RAM for the web page
struct Hint {
    int64_t start_epoch, end_epoch;  // end 0 = still active
    int64_t start_uptime_s;
    float max_score;
};
static Profile g_profile;            // minute values (only used by poll_task)
static float g_score = NAN;          // newest anomaly score (NAN = not enough data yet)
static int g_profile_valid = 0;      // minutes collected (60 needed)
static int g_runtime_min = 0;        // minutes without a break with at least 30 W
static bool g_hint_active = false;
static Hint g_hints[MAX_HINTS];
static int g_hint_count = 0;

static float ring_at(long i) { return g_ring[i % RING_SIZE]; }

static int64_t now_epoch() {
    time_t t = time(nullptr);
    return t > 1700000000 ? (int64_t)t : 0;      // 0 until the clock was set via NTP
}
static int64_t now_uptime_s() { return esp_timer_get_time() / 1000000; }

// ---------------------------------------------------------------- model
constexpr int kArenaSize = 16 * 1024;           // benchmark used 4,924 bytes (E38)
alignas(16) static uint8_t tensor_arena[kArenaSize];
static tflite::MicroInterpreter *g_interpreter = nullptr;
constexpr int kAnomalyArenaSize = 32 * 1024;    // the used part is printed at the start
alignas(16) static uint8_t anomaly_arena[kAnomalyArenaSize];
static tflite::MicroInterpreter *g_anomaly_interpreter = nullptr;

// task 2: second model with its own memory, both models are loaded at the same time (N3a)
static bool anomaly_model_init() {
    const tflite::Model *model = tflite::GetModel(g_anomaly_model);
    static tflite::MicroMutableOpResolver<5> resolver;
    resolver.AddPad();
    resolver.AddReshape();
    resolver.AddConv2D();
    resolver.AddFullyConnected();
    resolver.AddLogistic();                                   // sigmoid: score between 0 and 1
    static tflite::MicroInterpreter interpreter(model, resolver, anomaly_arena, kAnomalyArenaSize);
    if (interpreter.AllocateTensors() != kTfLiteOk) return false;
    g_anomaly_interpreter = &interpreter;
    ESP_LOGI(TAG, "anomaly model ready: %u bytes, arena used %u bytes", g_anomaly_model_len,
             (unsigned)interpreter.arena_used_bytes());
    return true;
}

// last 60 minutes in watts -> anomaly score 0..1 (NAN = error)
static float anomaly_score(const float minute_w[ANOMALY_WINDOW]) {
    int8_t q[ANOMALY_WINDOW];
    anomaly_preprocess(minute_w, q);
    memcpy(g_anomaly_interpreter->input(0)->data.int8, q, ANOMALY_WINDOW);
    if (g_anomaly_interpreter->Invoke() != kTfLiteOk) return NAN;
    return (g_anomaly_interpreter->output(0)->data.int8[0] - ANOMALY_OUTPUT_ZERO_POINT) * ANOMALY_OUTPUT_SCALE;
}

static bool model_init() {
    const tflite::Model *model = tflite::GetModel(g_model);
    static tflite::MicroMutableOpResolver<5> resolver;   // the 5 operations of the TCN (E38)
    resolver.AddPad();
    resolver.AddReshape();
    resolver.AddConv2D();
    resolver.AddFullyConnected();
    resolver.AddSoftmax();
    static tflite::MicroInterpreter interpreter(model, resolver, tensor_arena, kArenaSize);
    if (interpreter.AllocateTensors() != kTfLiteOk) return false;
    g_interpreter = &interpreter;
    ESP_LOGI(TAG, "model ready: %u bytes, arena used %u bytes", g_model_len, (unsigned)interpreter.arena_used_bytes());
    return true;
}

// window of raw watts -> class index and probability
static int classify(const float raw_w[MODEL_WINDOW_LENGTH], float *prob) {
    int8_t q[MODEL_WINDOW_LENGTH];
    preprocess_window(raw_w, q);                              // same rules as training (E27)
    TfLiteTensor *input = g_interpreter->input(0);
    memcpy(input->data.int8, q, MODEL_WINDOW_LENGTH);
    if (g_interpreter->Invoke() != kTfLiteOk) return -1;
    TfLiteTensor *out = g_interpreter->output(0);
    int best = 0;
    for (int c = 1; c < MODEL_NUM_CLASSES; c++)
        if (out->data.int8[c] > out->data.int8[best]) best = c;
    *prob = (out->data.int8[best] - out->params.zero_point) * out->params.scale;   // int8 -> probability
    return best;
}

// ---------------------------------------------------------------- storage (logs of the practical test)
static void storage_init() {
    esp_vfs_spiffs_conf_t conf = {};
    conf.base_path = "/spiffs";
    conf.partition_label = "storage";
    conf.max_files = 4;
    conf.format_if_mount_failed = true;
    g_storage_ok = (esp_vfs_spiffs_register(&conf) == ESP_OK);
    if (!g_storage_ok) { ESP_LOGE(TAG, "SPIFFS mount failed - no log files"); return; }
    FILE *f = fopen("/spiffs/events.csv", "r");
    if (!f) {                                                 // first start: write the headers
        f = fopen("/spiffs/events.csv", "w");
        if (f) { fprintf(f, "anchor_epoch,report_epoch,anchor_uptime_s,report_uptime_s,label,prob,unknown,jump_w,w0,w1,w2,w3,w4,w5,w6,w7,w8\n"); fclose(f); }
        f = fopen("/spiffs/grid.csv", "w");
        if (f) { fprintf(f, "epoch,uptime_s,power_w,freezer_w\n"); fclose(f); }
        f = fopen("/spiffs/truth.csv", "w");
        if (f) { fprintf(f, "epoch,uptime_s,label\n"); fclose(f); }
    } else {
        fclose(f);
    }
    f = fopen("/spiffs/anomaly.csv", "r");                    // task 2: one line per minute
    if (!f) {
        f = fopen("/spiffs/anomaly.csv", "w");
        if (f) fprintf(f, "epoch,uptime_s,minute_w,score,runtime_min,hint\n");
    }
    if (f) fclose(f);
    size_t total = 0, used = 0;
    esp_spiffs_info("storage", &total, &used);
    ESP_LOGI(TAG, "storage: %u of %u bytes used", (unsigned)used, (unsigned)total);
}

static void log_grid(int64_t epoch, int64_t uptime, float w, float freezer_w) {
    if (!g_storage_ok) return;
    FILE *f = fopen("/spiffs/grid.csv", "a");
    if (!f) return;
    fprintf(f, "%lld,%lld,", epoch, uptime);
    if (!isnan(w)) fprintf(f, "%.1f", w);
    fprintf(f, ",");
    if (!isnan(freezer_w)) fprintf(f, "%.1f", freezer_w);
    fprintf(f, "\n");
    fclose(f);
}

static void log_event(const Event &e, const float win[MODEL_WINDOW_LENGTH]) {
    if (!g_storage_ok) return;
    FILE *f = fopen("/spiffs/events.csv", "a");
    if (!f) return;
    fprintf(f, "%lld,%lld,%lld,%lld,%s,%.3f,%d,%.1f", e.anchor_epoch, e.report_epoch, e.anchor_uptime_s,
            e.report_uptime_s, MODEL_LABELS[e.cls], e.prob, e.unknown ? 1 : 0, e.jump_w);
    for (int i = 0; i < MODEL_WINDOW_LENGTH; i++) fprintf(f, ",%.1f", win[i]);
    fprintf(f, "\n");
    fclose(f);
}

static void log_anomaly(int64_t epoch, int64_t uptime, float w, float score, int runtime, bool hint) {
    if (!g_storage_ok) return;
    FILE *f = fopen("/spiffs/anomaly.csv", "a");
    if (!f) return;
    fprintf(f, "%lld,%lld,", epoch, uptime);
    if (!isnan(w)) fprintf(f, "%.1f", w);
    fprintf(f, ",");
    if (!isnan(score)) fprintf(f, "%.3f", score);
    fprintf(f, ",%d,%d\n", runtime, hint ? 1 : 0);
    fclose(f);
}

// ---------------------------------------------------------------- Shelly
static bool shelly_read(esp_http_client_handle_t client, float *power) {
    char buf[1024];
    if (esp_http_client_open(client, 0) != ESP_OK) return false;
    esp_http_client_fetch_headers(client);
    int len = esp_http_client_read_response(client, buf, sizeof(buf) - 1);
    int status = esp_http_client_get_status_code(client);
    esp_http_client_close(client);
    if (len <= 0 || status != 200) return false;
    buf[len] = '\0';
    cJSON *root = cJSON_Parse(buf);
    if (!root) return false;
    cJSON *apower = cJSON_GetObjectItem(root, "apower");
    bool ok = cJSON_IsNumber(apower);
    if (ok) *power = (float)apower->valuedouble;
    cJSON_Delete(root);
    return ok;
}

// ---------------------------------------------------------------- event detection
static long g_pending = -1;          // grid index of the current jump candidate (anchor)
static float g_pending_jump = 0.0f;
static long g_last_anchor = -100;    // last reported anchor (no second event in the same window)

// called under g_lock after every new grid point n
static void detect(long n) {
    if (n < 1) return;
    float a = ring_at(n - 1), b = ring_at(n);
    float d = (isnan(a) || isnan(b)) ? 0.0f : b - a;          // jump between two grid points

    if (fabsf(d) >= MIN_JUMP_W && n > g_last_anchor + POINTS_AFTER) {
        // anchor = largest jump among the next points, like the anchoring in training (E18)
        if (g_pending < 0 || fabsf(d) > fabsf(g_pending_jump)) {
            g_pending = n;
            g_pending_jump = d;
        }
    }
    if (g_pending < 0 || n - g_pending < POINTS_AFTER) return;   // wait for 2 points after the jump

    long anchor = g_pending;
    g_pending = -1;
    if (anchor < MODEL_POINTS_BEFORE) return;                 // not enough history yet
    float win[MODEL_WINDOW_LENGTH];
    for (int i = 0; i < MODEL_WINDOW_LENGTH; i++) {
        win[i] = ring_at(anchor - MODEL_POINTS_BEFORE + i);
        if (isnan(win[i])) { ESP_LOGW(TAG, "window with gap skipped"); return; }
    }
    Event e = {};
    e.cls = classify(win, &e.prob);
    if (e.cls < 0) { ESP_LOGE(TAG, "inference failed"); return; }
    e.anchor_epoch = g_ring_epoch[anchor % RING_SIZE];
    e.anchor_uptime_s = g_ring_uptime[anchor % RING_SIZE];
    e.report_epoch = now_epoch();
    e.report_uptime_s = now_uptime_s();
    e.jump_w = g_pending_jump;
    e.unknown = e.prob < CONF_THRESHOLD;
    g_events[g_event_count % MAX_EVENTS] = e;
    g_event_count++;
    g_last_anchor = anchor;
    log_event(e, win);
    ESP_LOGI(TAG, "EVENT %s (p=%.2f, jump %+.0f W, reported after %lld s)", MODEL_LABELS[e.cls], e.prob,
             e.jump_w, e.report_uptime_s - e.anchor_uptime_s);
}

// ---------------------------------------------------------------- task 2: anomaly detection
// called every 60 s by poll_task
static void anomaly_minute() {
    float minute_w = profile_close_minute(g_profile);         // mean of the 7-8 grid points of this minute
    float win[ANOMALY_WINDOW];
    float score = NAN;
    if (profile_window(g_profile, win)) score = anomaly_score(win);      // needs 60 minutes without a gap

    int64_t ep = now_epoch(), up = now_uptime_s();
    xSemaphoreTake(g_lock, portMAX_DELAY);
    g_score = score;                                          // new score every minute (F3)
    g_profile_valid = g_profile.valid;
    g_runtime_min = g_profile.runtime;
    if (g_profile.n % ANOMALY_STEP_MIN == 0) {                // decide every 10 minutes, like in the evaluation (N6b)
        bool alarm = !isnan(score) && score >= ANOMALY_THRESHOLD;
        if (alarm && !g_hint_active) {                        // a new hint starts
            g_hints[g_hint_count % MAX_HINTS] = {ep, 0, up, score};
            g_hint_count++;
            ESP_LOGW(TAG, "HINT started (score %.2f)", score);
        } else if (!alarm && g_hint_active) {                 // the hint is over
            g_hints[(g_hint_count - 1) % MAX_HINTS].end_epoch = ep;
            ESP_LOGI(TAG, "HINT ended");
        }
        g_hint_active = alarm;
    }
    if (g_hint_active && !isnan(score)) {
        Hint &h = g_hints[(g_hint_count - 1) % MAX_HINTS];
        if (score > h.max_score) h.max_score = score;
    }
    bool hint = g_hint_active;
    xSemaphoreGive(g_lock);
    log_anomaly(ep, up, minute_w, score, g_profile.runtime, hint);
}

static void poll_task(void *) {
    esp_http_client_config_t cfg = {};
    cfg.url = SHELLY_URL;
    cfg.timeout_ms = 400;                                   // both Shellies must fit into the 1-s rhythm
    esp_http_client_handle_t client = esp_http_client_init(&cfg);
    esp_http_client_handle_t client2 = nullptr;              // second Shelly (freezer), optional
    if (strlen(SHELLY2_URL) > 0) {
        esp_http_client_config_t cfg2 = {};
        cfg2.url = SHELLY2_URL;
        cfg2.timeout_ms = 400;
        client2 = esp_http_client_init(&cfg2);
    }
    float bin_freezer = NAN;         // last freezer value in the current bin (ground truth only)

    float bin_value = NAN;           // last value received in the current 8-s bin
    float last_valid = NAN;          // for filling short gaps (E6)
    int gap_bins = 0;
    int second = 0;
    int minute_second = 0;           // seconds in the current minute (task 2)
    TickType_t wake = xTaskGetTickCount();
    while (true) {
        float p;
        bool ok = shelly_read(client, &p);
        float p2;
        bool ok2 = client2 && shelly_read(client2, &p2);
        xSemaphoreTake(g_lock, portMAX_DELAY);
        if (ok) { g_poll_ok++; g_last_power = p; bin_value = p; }
        else g_poll_fail++;
        if (ok2) { g_last_freezer = p2; bin_freezer = p2; }
        xSemaphoreGive(g_lock);

        if (++second == GRID_S) {                             // end of the 8-s bin
            second = 0;
            float w;
            if (!isnan(bin_value)) { w = bin_value; last_valid = w; gap_bins = 0; }
            else if (!isnan(last_valid) && ++gap_bins <= MAX_FILL_BINS) w = last_valid;   // short gap: last value
            else w = NAN;                                     // long gap: no value
            bin_value = NAN;
            float freezer = bin_freezer;                      // ground truth: no gap filling
            bin_freezer = NAN;

            xSemaphoreTake(g_lock, portMAX_DELAY);
            g_n++;
            g_ring[g_n % RING_SIZE] = w;
            g_ring_epoch[g_n % RING_SIZE] = now_epoch();
            g_ring_uptime[g_n % RING_SIZE] = now_uptime_s();
            detect(g_n);
            int64_t ep = g_ring_epoch[g_n % RING_SIZE], up = g_ring_uptime[g_n % RING_SIZE];
            xSemaphoreGive(g_lock);
            log_grid(ep, up, w, freezer);
            profile_add(g_profile, w);                        // task 2: collect the grid points of this minute
        }
        if (++minute_second == 60) {                          // task 2: a minute is over
            minute_second = 0;
            anomaly_minute();
        }
        vTaskDelayUntil(&wake, pdMS_TO_TICKS(POLL_PERIOD_MS));
    }
}

// ---------------------------------------------------------------- web page
static const char INDEX_HTML[] = R"HTML(<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Eventerkennung ESP32-S3</title>
<style>body{font-family:system-ui,sans-serif;margin:16px;max-width:720px}h1{font-size:1.3em}
.big{font-size:2.2em;font-weight:600}table{border-collapse:collapse;width:100%}td,th{padding:6px;border-bottom:1px solid #ddd;text-align:left}
.unk{color:#999}.box{margin-top:12px;padding:12px;border-radius:8px;background:#f0f0f0}.box.warn{background:#ffe3b3;border:1px solid #d08a00}.btns{display:grid;grid-template-columns:1fr 1fr;gap:8px}button{padding:14px;font-size:1em;border-radius:8px;border:1px solid #888;background:#f4f4f4}.small{color:#666;font-size:.85em}</style></head><body>
<h1>Eventerkennung (lokal, ohne Cloud)</h1>
<div class="big" id="power">– W</div>
<div class="small" id="info"></div>
<div id="anom" class="box">Verhalten: –</div>
<h2>Ich habe gerade geschaltet</h2>
<div class="btns">
<button onclick="truth('kettle_on')">Wasserkocher EIN</button><button onclick="truth('kettle_off')">Wasserkocher AUS</button>
<button onclick="truth('tv_on')">Fernseher EIN</button><button onclick="truth('tv_off')">Fernseher AUS</button>
<button onclick="truth('freezer_lid_open')">Truhe Deckel auf</button><button onclick="truth('freezer_lid_closed')">Truhe Deckel zu</button>
</div>
<div class="small" id="truthmsg"></div>
<h2>Letzte Schaltvorgänge</h2>
<table><thead><tr><th>Zeit</th><th>Gerätetyp</th><th>Sicherheit</th><th>Sprung</th></tr></thead><tbody id="ev"></tbody></table>
<h2>Letzte Hinweise</h2>
<table><thead><tr><th>Beginn</th><th>Ende</th><th>Höchster Score</th></tr></thead><tbody id="hi"></tbody></table>
<p class="small"><a href="/anomaly.csv">anomaly.csv</a> · <a href="/events.csv">events.csv</a> · <a href="/grid.csv">grid.csv</a> · <a href="/truth.csv">truth.csv</a></p>
<script>
const DE={continuous_load_off:"Dauerlast AUS",continuous_load_on:"Dauerlast EIN",high_load_off:"Hochlast AUS",
high_load_on:"Hochlast EIN",motor_load_off:"Motorlast AUS",motor_load_on:"Motorlast EIN"};
const TL={kettle_on:"Wasserkocher EIN",kettle_off:"Wasserkocher AUS",tv_on:"Fernseher EIN",tv_off:"Fernseher AUS",
freezer_lid_open:"Truhe Deckel auf",freezer_lid_closed:"Truhe Deckel zu"};
async function truth(l){try{const r=await fetch("/api/truth?label="+l,{method:"POST"});
 document.getElementById("truthmsg").textContent=(r.ok?"gespeichert: ":"Fehler: ")+TL[l]+" um "+new Date().toLocaleTimeString("de-DE");
}catch(x){document.getElementById("truthmsg").textContent="nicht gespeichert – keine Verbindung";}}
function anom(s){const b=document.getElementById("anom");b.className=s.hint?"box warn":"box";
 if(s.score===null)b.textContent="Verhalten: sammelt Daten ("+s.profile_min+" von 60 min)";
 else b.textContent=(s.hint?"Hinweis: Das Verbrauchsprofil ist ungewöhnlich, z. B. läuft das Kühlgerät ungewöhnlich lange. "+
  "Bitte prüfen, ob die Tür geschlossen ist. (Statistischer Hinweis, keine Fehlerdiagnose)":"Verhalten: unauffällig")+
  " · Score "+s.score.toFixed(2)+" · ohne Pause seit "+s.runtime_min+" min";
 document.getElementById("hi").innerHTML=s.hints.slice().reverse().map(h=>`<tr><td>${t(h.start_epoch,h.start_uptime_s)}</td>`+
  `<td>${h.active?"läuft noch":t(h.end_epoch,"?")}</td><td>${h.max_score.toFixed(2)}</td></tr>`).join("")||"<tr><td colspan=3>keine</td></tr>";}
function t(e,u){return e>0?new Date(e*1000).toLocaleString("de-DE"):"Laufzeit "+u+" s";}
async function upd(){try{
 const s=await (await fetch("/api/status")).json();
 document.getElementById("power").textContent=(s.power_w===null?"–":s.power_w.toFixed(1))+" W";
 document.getElementById("info").textContent="Abfragen ok "+s.poll_ok+", fehlgeschlagen "+s.poll_fail+
  " · Rasterpunkte "+s.grid_points+" · Events "+s.events+" · Eingaben "+s.truth_entries+
  (s.freezer_w===null?"":" · Truhe "+s.freezer_w.toFixed(1)+" W")+(s.time_synced?"":" · Uhrzeit noch nicht gesetzt");
 anom(s);
 const ev=await (await fetch("/api/events")).json();
 document.getElementById("ev").innerHTML=ev.reverse().map(e=>`<tr class="${e.unknown?"unk":""}"><td>${t(e.anchor_epoch,e.anchor_uptime_s)}</td>`+
  `<td>${e.unknown?"unbekannt ("+DE[e.label]+")":DE[e.label]}</td><td>${(e.prob*100).toFixed(0)} %</td><td>${e.jump_w>0?"+":""}${e.jump_w.toFixed(0)} W</td></tr>`).join("");
}catch(x){document.getElementById("info").textContent="keine Verbindung zum ESP32";}}
upd();setInterval(upd,4000);
</script></body></html>)HTML";

static esp_err_t index_handler(httpd_req_t *req) {
    httpd_resp_set_type(req, "text/html; charset=utf-8");
    return httpd_resp_send(req, INDEX_HTML, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t send_json(httpd_req_t *req, cJSON *root) {
    char *text = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    httpd_resp_set_type(req, "application/json");
    esp_err_t r = httpd_resp_send(req, text, HTTPD_RESP_USE_STRLEN);
    cJSON_free(text);
    return r;
}

static esp_err_t status_handler(httpd_req_t *req) {
    cJSON *root = cJSON_CreateObject();
    xSemaphoreTake(g_lock, portMAX_DELAY);
    if (isnan(g_last_power)) cJSON_AddNullToObject(root, "power_w");
    else cJSON_AddNumberToObject(root, "power_w", g_last_power);
    if (isnan(g_last_freezer)) cJSON_AddNullToObject(root, "freezer_w");
    else cJSON_AddNumberToObject(root, "freezer_w", g_last_freezer);
    cJSON_AddNumberToObject(root, "truth_entries", g_truth_count);
    cJSON_AddNumberToObject(root, "poll_ok", g_poll_ok);
    cJSON_AddNumberToObject(root, "poll_fail", g_poll_fail);
    cJSON_AddNumberToObject(root, "grid_points", g_n + 1);
    cJSON_AddNumberToObject(root, "events", g_event_count);
    if (isnan(g_score)) cJSON_AddNullToObject(root, "score");             // task 2
    else cJSON_AddNumberToObject(root, "score", g_score);
    cJSON_AddNumberToObject(root, "profile_min", g_profile_valid);
    cJSON_AddNumberToObject(root, "runtime_min", g_runtime_min);
    cJSON_AddBoolToObject(root, "hint", g_hint_active);
    cJSON *hints = cJSON_AddArrayToObject(root, "hints");
    for (int i = g_hint_count > MAX_HINTS ? g_hint_count - MAX_HINTS : 0; i < g_hint_count; i++) {
        const Hint &h = g_hints[i % MAX_HINTS];
        cJSON *o = cJSON_CreateObject();
        cJSON_AddNumberToObject(o, "start_epoch", (double)h.start_epoch);
        cJSON_AddNumberToObject(o, "end_epoch", (double)h.end_epoch);
        cJSON_AddNumberToObject(o, "start_uptime_s", (double)h.start_uptime_s);
        cJSON_AddNumberToObject(o, "max_score", h.max_score);
        cJSON_AddBoolToObject(o, "active", i == g_hint_count - 1 && g_hint_active);
        cJSON_AddItemToArray(hints, o);
    }
    xSemaphoreGive(g_lock);
    cJSON_AddNumberToObject(root, "uptime_s", (double)now_uptime_s());
    cJSON_AddBoolToObject(root, "time_synced", now_epoch() > 0);
    return send_json(req, root);
}

static esp_err_t events_handler(httpd_req_t *req) {
    cJSON *arr = cJSON_CreateArray();
    xSemaphoreTake(g_lock, portMAX_DELAY);
    int first = g_event_count > 50 ? g_event_count - 50 : 0;     // last 50 events
    for (int i = first; i < g_event_count; i++) {
        const Event &e = g_events[i % MAX_EVENTS];
        cJSON *o = cJSON_CreateObject();
        cJSON_AddNumberToObject(o, "anchor_epoch", (double)e.anchor_epoch);
        cJSON_AddNumberToObject(o, "anchor_uptime_s", (double)e.anchor_uptime_s);
        cJSON_AddNumberToObject(o, "report_delay_s", (double)(e.report_uptime_s - e.anchor_uptime_s));
        cJSON_AddStringToObject(o, "label", MODEL_LABELS[e.cls]);
        cJSON_AddNumberToObject(o, "prob", e.prob);
        cJSON_AddNumberToObject(o, "jump_w", e.jump_w);
        cJSON_AddBoolToObject(o, "unknown", e.unknown);
        cJSON_AddItemToArray(arr, o);
    }
    xSemaphoreGive(g_lock);
    return send_json(req, arr);
}

static esp_err_t file_handler(httpd_req_t *req) {
    const char *path = (const char *)req->user_ctx;
    FILE *f = fopen(path, "r");
    if (!f) return httpd_resp_send_404(req);
    httpd_resp_set_type(req, "text/csv");
    char chunk[1024];
    size_t n;
    while ((n = fread(chunk, 1, sizeof(chunk), f)) > 0) {
        if (httpd_resp_send_chunk(req, chunk, n) != ESP_OK) { fclose(f); return ESP_FAIL; }
    }
    fclose(f);
    return httpd_resp_send_chunk(req, nullptr, 0);
}

// ground truth buttons on the web page: POST /api/truth?label=kettle_on (Evaluationsprotokoll Abschnitt 7)
static esp_err_t truth_handler(httpd_req_t *req) {
    char query[64], label[24];
    if (httpd_req_get_url_query_str(req, query, sizeof(query)) != ESP_OK ||
        httpd_query_key_value(query, "label", label, sizeof(label)) != ESP_OK) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "label missing");
    }
    static const char *allowed[] = {"kettle_on", "kettle_off", "tv_on", "tv_off", "freezer_lid_open", "freezer_lid_closed"};
    bool ok = false;
    for (const char *a : allowed) ok |= (strcmp(label, a) == 0);
    if (!ok) return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "unknown label");
    int64_t ep = now_epoch(), up = now_uptime_s();
    if (g_storage_ok) {
        FILE *f = fopen("/spiffs/truth.csv", "a");
        if (f) { fprintf(f, "%lld,%lld,%s\n", ep, up, label); fclose(f); }
    }
    xSemaphoreTake(g_lock, portMAX_DELAY);
    g_truth_count++;
    xSemaphoreGive(g_lock);
    ESP_LOGI(TAG, "TRUTH %s", label);
    httpd_resp_set_type(req, "text/plain");
    return httpd_resp_sendstr(req, "ok");
}

static void web_start() {
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.stack_size = 8192;
    config.max_uri_handlers = 12;                             // default 8 is too small for all pages
    httpd_handle_t server = nullptr;
    if (httpd_start(&server, &config) != ESP_OK) { ESP_LOGE(TAG, "web server failed"); return; }
    static httpd_uri_t uris[] = {
        {"/", HTTP_GET, index_handler, nullptr},
        {"/api/status", HTTP_GET, status_handler, nullptr},
        {"/api/events", HTTP_GET, events_handler, nullptr},
        {"/events.csv", HTTP_GET, file_handler, (void *)"/spiffs/events.csv"},
        {"/grid.csv", HTTP_GET, file_handler, (void *)"/spiffs/grid.csv"},
        {"/anomaly.csv", HTTP_GET, file_handler, (void *)"/spiffs/anomaly.csv"},
        {"/truth.csv", HTTP_GET, file_handler, (void *)"/spiffs/truth.csv"},
        {"/api/truth", HTTP_POST, truth_handler, nullptr},
    };
    for (auto &u : uris) httpd_register_uri_handler(server, &u);
}

// ---------------------------------------------------------------- WiFi + time
static EventGroupHandle_t g_wifi_events;
#define WIFI_CONNECTED_BIT BIT0

static void wifi_handler(void *, esp_event_base_t base, int32_t id, void *data) {
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        xEventGroupClearBits(g_wifi_events, WIFI_CONNECTED_BIT);
        ESP_LOGW(TAG, "WiFi lost, reconnecting");
        esp_wifi_connect();                                   // keep trying (5-7 days without the PC)
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *e = (ip_event_got_ip_t *)data;
        ESP_LOGI(TAG, "WiFi connected, web page: http://" IPSTR "/", IP2STR(&e->ip_info.ip));
        xEventGroupSetBits(g_wifi_events, WIFI_CONNECTED_BIT);
    }
}

static void wifi_start() {
    g_wifi_events = xEventGroupCreate();
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(WIFI_EVENT, ESP_EVENT_ANY_ID, &wifi_handler, nullptr, nullptr));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(IP_EVENT, IP_EVENT_STA_GOT_IP, &wifi_handler, nullptr, nullptr));
    wifi_config_t wc = {};
    strncpy((char *)wc.sta.ssid, WIFI_SSID, sizeof(wc.sta.ssid));
    strncpy((char *)wc.sta.password, WIFI_PASS, sizeof(wc.sta.password));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &wc));
    ESP_ERROR_CHECK(esp_wifi_start());
    esp_wifi_set_ps(WIFI_PS_NONE);                            // no power save: steady 1-s polling
    xEventGroupWaitBits(g_wifi_events, WIFI_CONNECTED_BIT, pdFALSE, pdTRUE, portMAX_DELAY);
}

static void time_start() {
    setenv("TZ", TIMEZONE, 1);
    tzset();
    esp_sntp_setoperatingmode(ESP_SNTP_OPMODE_POLL);
    esp_sntp_setservername(0, NTP_SERVER_LOCAL);
    esp_sntp_setservername(1, NTP_SERVER_FALLBACK);
    esp_sntp_init();
    for (int i = 0; i < 20 && now_epoch() == 0; i++) vTaskDelay(pdMS_TO_TICKS(500));
    if (now_epoch()) ESP_LOGI(TAG, "clock set via NTP");
    else ESP_LOGW(TAG, "clock not set yet (events keep the uptime)");
}

// ---------------------------------------------------------------- main
extern "C" void app_main(void) {
    esp_err_t r = nvs_flash_init();
    if (r == ESP_ERR_NVS_NO_FREE_PAGES || r == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }
    g_lock = xSemaphoreCreateMutex();
    for (int i = 0; i < RING_SIZE; i++) g_ring[i] = NAN;

    storage_init();
    if (!anomaly_model_init()) { ESP_LOGE(TAG, "anomaly model could not be loaded"); return; }
    if (!model_init()) { ESP_LOGE(TAG, "model could not be loaded"); return; }
    wifi_start();
    time_start();
    web_start();
    xTaskCreate(poll_task, "poll", 8192, nullptr, 5, nullptr);
    ESP_LOGI(TAG, "running: Shelly %s, grid %d s, jump >= %.0f W", SHELLY_URL, GRID_S, MIN_JUMP_W);
}
