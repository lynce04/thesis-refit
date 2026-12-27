"""
INT8 conversion (E35, N5): trained Keras model -> pure INT8 TFLite model for the ESP32-S3.
1. rebuilds the model with batch size 1 (TFLite Micro needs a fixed shape, E25) and copies the weights
2. converts to INT8 with real training windows as representative data
3. compares float and INT8 on the test houses (N5: at most 3 pp Macro-F1 loss)
4. writes the model as C array + preprocessing constants for the firmware
5. writes 1,000 fixed test windows (raw watts, INT8 input, PC prediction) to check the ESP32 against the PC
Usage: python -m src.training.convert_int8 <tcn|transformer|lstm>   (default: tcn, E37)
"""
import os
import sys

import keras
import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import f1_score

from src.training.data import LABELS, POINTS_BEFORE, LOG_SCALE_W, load_split, load_test, encode_labels, fit_scale, normalize
import src.training.models as models   # also registers PositionEmbedding for load_model

CONFIGS = {                                    # best variant per model type (E30)
    "tcn": {"filters": 32, "kernel_size": 2},
    "transformer": {"d_model": 32, "num_heads": 1},
    "lstm": {"units": 8, "num_layers": 2},
}
MODEL_NAME = sys.argv[1] if len(sys.argv) > 1 else "tcn"   # TCN on the ESP32 (E37: Transformer fails N5)
CONFIG = CONFIGS[MODEL_NAME]
SEED = 0                                      # fixed before the conversion (E35)
N_REPRESENTATIVE = 1000                       # training windows used to measure value ranges

KERAS_PATH = f"models/{MODEL_NAME}_seed{SEED}.keras"
TFLITE_PATH = f"models/{MODEL_NAME}_seed{SEED}_int8.tflite"
HEADER_PATH = "firmware/model/model_data.h"
VECTORS_PATH = "firmware/model/test_vectors.h"
N_VECTORS = 1000                              # fixed test windows for the PC/ESP32 comparison
REPORT_PATH = f"reports/int8_{MODEL_NAME}.csv"

# --- 1. data: scale from train only (same as training, E27) ---
(X_train, _), _ = load_split()
X_test, y_test = load_test()
scale = fit_scale(X_train)
Xn_train = normalize(X_train, scale).astype(np.float32)
Xn_test = normalize(X_test, scale).astype(np.float32)
yi_test = encode_labels(y_test)
print(f"scale: {scale:.6f}, test windows: {len(X_test)}", flush=True)

# --- 2. same model with batch size 1, trained weights copied over ---
trained = keras.models.load_model(KERAS_PATH)
assert isinstance(trained, keras.Model)
model = models.BUILDERS[MODEL_NAME](**CONFIG, batch_size=1)
model.set_weights(trained.get_weights())

# --- 3. INT8 conversion ---
rng = np.random.default_rng(SEED)
rep_index = rng.choice(len(Xn_train), N_REPRESENTATIVE, replace=False)


def representative_data():
    for i in rep_index:
        yield [Xn_train[i:i + 1]]               # one real window per step, shape (1, 9, 1)


converter = tf.lite.TFLiteConverter.from_keras_model(model)
converter.optimizations = [tf.lite.Optimize.DEFAULT]
converter.representative_dataset = representative_data
converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]   # pure INT8 or fail
converter.inference_input_type = tf.int8
converter.inference_output_type = tf.int8
tflite_model = converter.convert()

os.makedirs("models", exist_ok=True)
with open(TFLITE_PATH, "wb") as f:
    f.write(tflite_model)
size_kb = len(tflite_model) / 1024
print(f"saved {TFLITE_PATH}: {size_kb:.1f} KB", flush=True)

# --- 4. float model on test ---
pred_float = trained.predict(Xn_test, batch_size=2048, verbose=0).argmax(axis=1)
f1_float = float(f1_score(yi_test, pred_float, average="macro"))

# --- 5. INT8 model on test (same interpreter rules as on the ESP32) ---
interpreter = tf.lite.Interpreter(model_content=tflite_model)
interpreter.allocate_tensors()
inp = interpreter.get_input_details()[0]
out = interpreter.get_output_details()[0]
in_scale, in_zero = inp["quantization"]
Xq_test = np.clip(np.rint(Xn_test / in_scale + in_zero), -128, 127).astype(np.int8)   # rint = lrintf on the ESP32

pred_int8 = np.empty(len(Xq_test), dtype=np.int64)
for i in range(len(Xq_test)):
    interpreter.set_tensor(inp["index"], Xq_test[i:i + 1])
    interpreter.invoke()
    pred_int8[i] = interpreter.get_tensor(out["index"])[0].argmax()
    if i % 20000 == 0:
        print(f"  INT8 {i}/{len(Xq_test)}", flush=True)
f1_int8 = float(f1_score(yi_test, pred_int8, average="macro"))

loss_pp = (f1_float - f1_int8) * 100
agreement = float((pred_float == pred_int8).mean())
print(f"\nMacro-F1 test  float: {f1_float:.4f}   INT8: {f1_int8:.4f}   loss: {loss_pp:.2f} pp "
      f"({'OK' if loss_pp <= 3 else 'FAIL'}, N5: <= 3 pp)")
print(f"same prediction float vs INT8: {agreement * 100:.2f} %")
print(f"input quantization: scale {in_scale:.8f}, zero point {in_zero}")

os.makedirs("reports", exist_ok=True)
pd.DataFrame([{"model": MODEL_NAME, "seed": SEED, "size_kb": round(size_kb, 1),
               "macro_f1_float": round(f1_float, 4), "macro_f1_int8": round(f1_int8, 4),
               "loss_pp": round(loss_pp, 2), "agreement": round(agreement, 4),
               "scale": scale, "input_scale": in_scale, "input_zero_point": in_zero}]).to_csv(REPORT_PATH, index=False)

# --- 6. C header for the firmware: model bytes + the same preprocessing constants ---
os.makedirs(os.path.dirname(HEADER_PATH), exist_ok=True)
hex_rows = []
for start in range(0, len(tflite_model), 12):
    hex_rows.append("  " + ", ".join(f"0x{b:02x}" for b in tflite_model[start:start + 12]) + ",")
labels_c = ", ".join(f'"{label}"' for label in LABELS)
with open(HEADER_PATH, "w") as f:
    f.write(f"""// Generated by src/training/convert_int8.py - do not edit by hand.
// Model: {KERAS_PATH} -> INT8, {len(tflite_model)} bytes.
#pragma once
#include <stdint.h>

#define MODEL_WINDOW_LENGTH     {Xn_test.shape[1]}
#define MODEL_POINTS_BEFORE     {POINTS_BEFORE}
#define MODEL_NUM_CLASSES       {len(LABELS)}
#define MODEL_LOG_SCALE_W       {LOG_SCALE_W:.1f}f     // E27: sign(x) * ln(1 + |x| / 10 W)
#define MODEL_SCALE             {scale:.6f}f    // 99.9 % value from the training houses (E27)
#define MODEL_INPUT_SCALE       {in_scale:.8f}f
#define MODEL_INPUT_ZERO_POINT  {in_zero}

static const char *const MODEL_LABELS[MODEL_NUM_CLASSES] = {{{labels_c}}};

alignas(16) static const unsigned char g_model[] = {{
{chr(10).join(hex_rows)}
}};
static const unsigned int g_model_len = {len(tflite_model)};
""")
print(f"saved {HEADER_PATH}")

# --- 7. fixed test windows for the device check (protocol section 4: same predictions on PC and ESP32) ---
vec_index = np.sort(np.random.default_rng(SEED).choice(len(X_test), N_VECTORS, replace=False))
raw_rows = ",\n".join("  {" + ", ".join(f"{v:.1f}f" for v in X_test[i]) + "}" for i in vec_index)
q_rows = ",\n".join("  {" + ", ".join(str(int(v)) for v in Xq_test[i, :, 0]) + "}" for i in vec_index)
pred_row = ", ".join(str(int(pred_int8[i])) for i in vec_index)
with open(VECTORS_PATH, "w") as f:
    f.write(f"""// Generated by src/training/convert_int8.py - do not edit by hand.
// {N_VECTORS} fixed test windows (seed {SEED}): raw watts, expected INT8 input, class predicted by the INT8 model on the PC.
#pragma once
#include <stdint.h>
#include "model_data.h"

#define TEST_VECTOR_COUNT {N_VECTORS}

static const float TEST_RAW_W[TEST_VECTOR_COUNT][MODEL_WINDOW_LENGTH] = {{
{raw_rows}
}};

static const int8_t TEST_INPUT_Q[TEST_VECTOR_COUNT][MODEL_WINDOW_LENGTH] = {{
{q_rows}
}};

static const uint8_t TEST_PRED_PC[TEST_VECTOR_COUNT] = {{{pred_row}}};
""")
print(f"saved {VECTORS_PATH}")
