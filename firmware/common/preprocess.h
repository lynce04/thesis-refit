// Same preprocessing as src/training/data.py (E27): window of raw watts -> INT8 model input.
#pragma once
#include <math.h>
#include <stdint.h>
#include "model_data.h"

static inline void preprocess_window(const float raw_w[MODEL_WINDOW_LENGTH], int8_t out_q[MODEL_WINDOW_LENGTH]) {
    // 1. base load = mean of the points before the jump
    float base = 0.0f;
    for (int i = 0; i < MODEL_POINTS_BEFORE; i++) base += raw_w[i];
    base /= MODEL_POINTS_BEFORE;
    for (int i = 0; i < MODEL_WINDOW_LENGTH; i++) {
        float x = raw_w[i] - base;
        // 2. signed log compression: sign(x) * ln(1 + |x| / 10 W)
        float c = (x < 0.0f ? -1.0f : (x > 0.0f ? 1.0f : 0.0f)) * log1pf(fabsf(x) / MODEL_LOG_SCALE_W);
        // 3. divide by the training scale and clip to [-1, 1]
        c /= MODEL_SCALE;
        if (c > 1.0f) c = 1.0f;
        if (c < -1.0f) c = -1.0f;
        // 4. float -> int8 with the input quantization of the model
        long q = lrintf(c / MODEL_INPUT_SCALE) + MODEL_INPUT_ZERO_POINT;
        if (q > 127) q = 127;
        if (q < -128) q = -128;
        out_q[i] = (int8_t)q;
    }
}
