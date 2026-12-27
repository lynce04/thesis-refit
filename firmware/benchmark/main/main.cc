// Benchmark of the INT8 model on the ESP32-S3 (E37).
// 1. loads the model and reports flash size, tensor arena and free heap   (N3a, N3b)
// 2. checks 1,000 fixed test windows: preprocessing and prediction must match the PC   (protocol section 4)
// 3. measures the runtime: 1 warm-up run (not counted) + 100 runs, median and quartiles   (protocol section 5, N2)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "esp_chip_info.h"
#include "esp_heap_caps.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/schema/schema_generated.h"   // location in esp-tflite-micro 1.4.x

#include "model_data.h"
#include "preprocess.h"
#include "test_vectors.h"

constexpr int kArenaSize = 32 * 1024;          // upper bound; the used part is printed below
alignas(16) static uint8_t tensor_arena[kArenaSize];
constexpr int kRuns = 100;                     // timed runs (first run excluded, Vorgabe Prof. Rodner)

static int compare_int64(const void *a, const void *b) {
    int64_t x = *(const int64_t *)a, y = *(const int64_t *)b;
    return (x > y) - (x < y);
}

// median and quartiles of n sorted values
static void print_stats(const char *name, int64_t *t, int n) {
    qsort(t, n, sizeof(int64_t), compare_int64);
    printf("%-28s median %6lld us   p25 %6lld us   p75 %6lld us   min %6lld us   max %6lld us\n",
           name, t[n / 2], t[n / 4], t[(3 * n) / 4], t[0], t[n - 1]);
}

static int run_model(tflite::MicroInterpreter &interpreter, const int8_t *input_q) {
    TfLiteTensor *input = interpreter.input(0);
    memcpy(input->data.int8, input_q, MODEL_WINDOW_LENGTH);
    if (interpreter.Invoke() != kTfLiteOk) return -1;
    const int8_t *out = interpreter.output(0)->data.int8;
    int best = 0;
    for (int c = 1; c < MODEL_NUM_CLASSES; c++)
        if (out[c] > out[best]) best = c;
    return best;
}

extern "C" void app_main(void) {
    vTaskDelay(pdMS_TO_TICKS(1000));           // give the serial monitor time to connect

    // --- test hardware and versions ---
    esp_chip_info_t chip;
    esp_chip_info(&chip);
    printf("\n===== Benchmark INT8 model =====\n");
    printf("chip: ESP32-S3 rev %d, %d cores, CPU %d MHz\n", chip.revision, chip.cores, CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ);
    printf("ESP-IDF: %s, compiler: GCC %s\n", esp_get_idf_version(), __VERSION__);

    // --- 1. load model ---
    const tflite::Model *model = tflite::GetModel(g_model);
    if (model->version() != TFLITE_SCHEMA_VERSION) {
        printf("model schema %lu != supported %d\n", (unsigned long)model->version(), TFLITE_SCHEMA_VERSION);
        return;
    }
    static tflite::MicroMutableOpResolver<5> resolver;   // exactly the 5 operations of the TCN
    resolver.AddPad();
    resolver.AddReshape();
    resolver.AddConv2D();
    resolver.AddFullyConnected();
    resolver.AddSoftmax();

    static tflite::MicroInterpreter interpreter(model, resolver, tensor_arena, kArenaSize);
    if (interpreter.AllocateTensors() != kTfLiteOk) {
        printf("AllocateTensors failed (arena too small?)\n");
        return;
    }
    printf("model size (flash): %u bytes\n", g_model_len);
    printf("tensor arena used:  %u bytes (reserved %d)\n", (unsigned)interpreter.arena_used_bytes(), kArenaSize);
    printf("free heap:          %u bytes (internal %u)\n", (unsigned)esp_get_free_heap_size(),
           (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL));

    // --- 2. same behaviour as on the PC: 1,000 fixed test windows ---
    int input_mismatch = 0, pred_match = 0;
    for (int k = 0; k < TEST_VECTOR_COUNT; k++) {
        int8_t q[MODEL_WINDOW_LENGTH];
        preprocess_window(TEST_RAW_W[k], q);               // preprocessing on the ESP32 from raw watts
        if (memcmp(q, TEST_INPUT_Q[k], MODEL_WINDOW_LENGTH) != 0) input_mismatch++;
        if (run_model(interpreter, q) == TEST_PRED_PC[k]) pred_match++;
        if (k % 100 == 99) vTaskDelay(1);                  // let the idle task run (task watchdog), not timed
    }
    printf("preprocessing: %d of %d windows differ from the PC\n", input_mismatch, TEST_VECTOR_COUNT);
    printf("prediction:    %d of %d windows equal to the PC (%.1f %%)\n", pred_match, TEST_VECTOR_COUNT,
           100.0 * pred_match / TEST_VECTOR_COUNT);

    // --- 3. runtime: 1 warm-up + 100 runs, same window each time ---
    static int64_t t_infer[kRuns], t_total[kRuns];
    int8_t q[MODEL_WINDOW_LENGTH];
    preprocess_window(TEST_RAW_W[0], q);
    run_model(interpreter, q);                             // warm-up, not counted
    for (int r = 0; r < kRuns; r++) {
        int64_t t0 = esp_timer_get_time();
        run_model(interpreter, q);
        t_infer[r] = esp_timer_get_time() - t0;
    }
    run_model(interpreter, TEST_INPUT_Q[1]);               // warm-up for the second measurement
    for (int r = 0; r < kRuns; r++) {
        int64_t t0 = esp_timer_get_time();
        preprocess_window(TEST_RAW_W[r % TEST_VECTOR_COUNT], q);
        run_model(interpreter, q);
        t_total[r] = esp_timer_get_time() - t0;
    }
    printf("runtime (%d runs, first run excluded):\n", kRuns);
    print_stats("inference", t_infer, kRuns);
    print_stats("preprocessing + inference", t_total, kRuns);
    printf("===== done =====\n");
}
