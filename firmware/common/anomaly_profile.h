// Task 2 on the ESP32: 8-s grid values -> 1-min values -> window of the last 60 minutes -> INT8 model input.
// Same rules as build_profile_dataset.py and profile_data.py. No ESP32 functions here, so it can be tested on the PC.
#pragma once
#include <math.h>
#include <stdint.h>
#include "anomaly_model_data.h"

#define PROFILE_ON_W 30.0f                 // "something is running", same as ON_W in build_profile_dataset.py

struct Profile {
    float minute[ANOMALY_WINDOW] = {};     // ring: mean power of the last 60 minutes
    long n = 0;                            // number of closed minutes
    float sum = 0.0f;                      // grid values of the current minute
    int count = 0;
    int valid = 0;                         // minutes without a gap in a row (at most 60)
    int runtime = 0;                       // minutes in a row with at least 30 W (baseline "runtime limit")
};

// called for every 8-s grid point (NAN = gap)
static inline void profile_add(Profile &p, float w) {
    if (isnan(w)) return;
    p.sum += w;
    p.count++;
}

// called every 60 s: closes the current minute and returns its mean (NAN = no value in this minute)
static inline float profile_close_minute(Profile &p) {
    float w = p.count > 0 ? p.sum / p.count : NAN;
    p.sum = 0.0f;
    p.count = 0;
    p.minute[p.n % ANOMALY_WINDOW] = w;
    p.n++;
    if (isnan(w)) p.valid = 0;                             // a gap: collect 60 new minutes
    else if (p.valid < ANOMALY_WINDOW) p.valid++;
    p.runtime = (!isnan(w) && w >= PROFILE_ON_W) ? p.runtime + 1 : 0;
    return w;
}

// last 60 minutes, oldest first; false = not complete yet
static inline bool profile_window(const Profile &p, float out[ANOMALY_WINDOW]) {
    if (p.valid < ANOMALY_WINDOW) return false;
    for (int i = 0; i < ANOMALY_WINDOW; i++) out[i] = p.minute[(p.n + i) % ANOMALY_WINDOW];
    return true;
}

// watts -> INT8 (the base load is NOT removed: "always on" is the signal here)
static inline void anomaly_preprocess(const float minute_w[ANOMALY_WINDOW], int8_t out_q[ANOMALY_WINDOW]) {
    for (int i = 0; i < ANOMALY_WINDOW; i++) {
        float w = minute_w[i] > 0.0f ? minute_w[i] : 0.0f;
        float x = log1pf(w / ANOMALY_LOG_SCALE_W) / ANOMALY_SCALE;     // 1. log, 2. divide by the training scale
        if (x > 1.0f) x = 1.0f;                                        // 3. limit to 0..1
        long q = lrintf(x / ANOMALY_INPUT_SCALE) + ANOMALY_INPUT_ZERO_POINT;   // 4. float -> int8
        if (q > 127) q = 127;
        if (q < -128) q = -128;
        out_q[i] = (int8_t)q;
    }
}
