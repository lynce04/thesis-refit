"""
Task 2, step 3: compare z-score, runtime limit and TCN (float and INT8) on one split.
Thresholds are always chosen on validation, never on the evaluated split (protocol section 6).
Usage: python -m src.anomaly.evaluate_anomaly <val|test>       (test: only once, at the very end)
"""
import os
import sys

import keras
import numpy as np
import pandas as pd
import tensorflow as tf

from src.anomaly.models import build_classifier
from src.anomaly.profile_data import load_profiles, fit_scale, normalize, report, choose_threshold, hints

SEEDS = [0, 1, 2]
CALIBRATION = 1000             # random training windows that show the converter the value ranges


def to_int8(model, X_cal):
    fixed = build_classifier(batch_size=1)                    # TFLite Micro needs a fixed batch size
    fixed.set_weights(model.get_weights())
    converter = tf.lite.TFLiteConverter.from_keras_model(fixed)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    converter.representative_dataset = lambda: ([X_cal[k:k + 1]] for k in range(len(X_cal)))
    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    converter.inference_input_type = converter.inference_output_type = tf.int8
    return converter.convert()


def predict_int8(model_bytes, X):
    net = tf.lite.Interpreter(model_content=model_bytes)
    net.allocate_tensors()
    inp, out = net.get_input_details()[0], net.get_output_details()[0]
    (s_in, z_in), (s_out, z_out) = inp["quantization"], out["quantization"]
    q = np.clip(np.rint(X / s_in + z_in), -128, 127).astype(np.int8)
    result = np.empty(len(q), np.float32)
    for k in range(len(q)):
        net.set_tensor(inp["index"], q[k:k + 1])
        net.invoke()
        result[k] = (float(net.get_tensor(out["index"])[0, 0]) - z_out) * s_out
    return result


if __name__ == "__main__":
    split = sys.argv[1]
    target = f"reports/anomaly_{split}_results.csv"
    if split == "test" and os.path.exists(target):
        sys.exit(f"{target} already exists: the test set is used only once.")

    train, val = load_profiles("train"), load_profiles("val")
    normal = np.flatnonzero(train["y"] == 0)[::3]              # same windows and scale as in the training
    scale = fit_scale(train["X"][normal])
    cal = np.random.default_rng(0).choice(len(train["X"]), CALIBRATION, replace=False)
    X_cal = normalize(train["X"][cal], scale)

    data = {"val": val} if split == "val" else {"val": val, split: load_profiles(split)}
    X = {name: normalize(d["X"], scale) for name, d in data.items()}

    # scores[method][split]
    scores = {"z-score": {n: d["z"] for n, d in data.items()},
              "runtime limit": {n: d["runtime"].astype(float) for n, d in data.items()}}
    for seed in SEEDS:
        model = keras.models.load_model(f"models/anomaly_tcn_max1day_seed{seed}.keras")
        scores[f"TCN float seed {seed}"] = {n: model.predict(x, batch_size=4096, verbose=0)[:, 0] for n, x in X.items()}
        small = to_int8(model, X_cal)
        with open(f"models/anomaly_tcn_int8_seed{seed}.tflite", "wb") as f:
            f.write(small)
        scores[f"TCN INT8 seed {seed}"] = {n: predict_int8(small, x) for n, x in X.items()}
        print(f"seed {seed} done, INT8 size {len(small):,} bytes", flush=True)

    rows = []
    for method, s in scores.items():
        t = choose_threshold(val, s["val"])                    # threshold comes from validation
        mean, worst, found, total = hints(data[split], s[split], t)
        rows.append({**report(method, data[split], s[split]), "threshold": t, "false_per_day": mean,
                     "false_per_day_worst": worst, "found": found, "anomalies": total})
    table = pd.DataFrame(rows).round(4)
    table.to_csv(target, index=False)

    print(f"\n{split}: {len(data[split]['y']):,} windows, chance PR-AUC {data[split]['y'].mean():.4f}")
    print(table.to_string(index=False))
    for kind in ("float", "INT8"):
        ap = table[table["method"].str.contains(kind)]["pr_auc"]
        print(f"TCN {kind}: PR-AUC {ap.mean():.3f} +- {ap.std():.3f}")
