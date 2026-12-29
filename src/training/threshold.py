"""
Confidence threshold for "unknown" (E21 B, F2) for the INT8 TCN that runs on the ESP32 (E37).
If the highest class probability is below t, the event is reported as "unknown".
Rule fixed before the run (E40): t = largest threshold with coverage >= 90 % on the validation houses.
The test houses are only used to report the result for the chosen t (no second choice).
Usage: python -m src.training.threshold
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import f1_score

from src.training.data import LABELS, load_split, load_test, encode_labels, fit_scale, normalize

TFLITE_PATH = "models/tcn_seed0_int8.tflite"   # exactly the model on the ESP32 (E37, E38)
MIN_COVERAGE = 0.90                            # rule E40: at most 10 % "unknown" on validation
THRESHOLDS = np.round(np.arange(0.30, 1.00, 0.01), 2)


def int8_probabilities(X):
    """Run the INT8 model window by window (like on the ESP32) and return dequantized probabilities."""
    interpreter = tf.lite.Interpreter(model_path=TFLITE_PATH)
    interpreter.allocate_tensors()
    inp = interpreter.get_input_details()[0]
    out = interpreter.get_output_details()[0]
    in_scale, in_zero = inp["quantization"]
    out_scale, out_zero = out["quantization"]
    Xq = np.clip(np.rint(X / in_scale + in_zero), -128, 127).astype(np.int8)
    probs = np.empty((len(Xq), len(LABELS)), dtype=np.float32)
    for i in range(len(Xq)):
        interpreter.set_tensor(inp["index"], Xq[i:i + 1])
        interpreter.invoke()
        probs[i] = (interpreter.get_tensor(out["index"])[0].astype(np.float32) - out_zero) * out_scale
    return probs


def scores_at(probs, y, t):
    pred = probs.argmax(axis=1)
    sure = probs.max(axis=1) >= t                 # windows reported with a class
    row = {"threshold": t, "coverage": float(sure.mean()),
           "macro_f1_sure": float(f1_score(y[sure], pred[sure], average="macro")) if sure.any() else np.nan}
    for c, label in enumerate(LABELS):            # share "unknown" per true class
        row[f"unknown_{label}"] = float((~sure[y == c]).mean())
    return row


(X_train, _), (X_val, y_val) = load_split()
scale = fit_scale(X_train)
yi_val = encode_labels(y_val)
print("INT8 model on validation ...", flush=True)
probs_val = int8_probabilities(normalize(X_val, scale).astype(np.float32))

table = pd.DataFrame([scores_at(probs_val, yi_val, t) for t in THRESHOLDS])
allowed = table[table["coverage"] >= MIN_COVERAGE]
t_chosen = float(allowed["threshold"].max())
print(table[["threshold", "coverage", "macro_f1_sure"]].iloc[::5].round(4).to_string(index=False))
print(f"\nchosen t = {t_chosen:.2f} (largest t with coverage >= {MIN_COVERAGE:.0%} on validation)")

os.makedirs("reports/figures", exist_ok=True)
table.round(4).to_csv("reports/threshold_val.csv", index=False)

# result for the chosen t on validation and once on test
X_test, y_test = load_test()
yi_test = encode_labels(y_test)
print("INT8 model on test ...", flush=True)
probs_test = int8_probabilities(normalize(X_test, scale).astype(np.float32))
result = pd.DataFrame([
    {"split": "val", **scores_at(probs_val, yi_val, 0.0)},
    {"split": "val", **scores_at(probs_val, yi_val, t_chosen)},
    {"split": "test", **scores_at(probs_test, yi_test, 0.0)},
    {"split": "test", **scores_at(probs_test, yi_test, t_chosen)},
]).round(4)
result.to_csv("reports/threshold_result.csv", index=False)
print("\n" + result.to_string(index=False))

# curve over t (validation)
fig, ax = plt.subplots(figsize=(6, 3.5))
ax.plot(table["threshold"], table["coverage"], label="Abdeckung (Anteil gemeldet)")
enough = table["coverage"] >= 0.01                      # below 1 % of the windows the F1 value is chance
ax.plot(table["threshold"][enough], table["macro_f1_sure"][enough], label="Macro-F1 der gemeldeten Fenster")
ax.axvline(t_chosen, color="grey", linestyle="--", label=f"gewählt t = {t_chosen:.2f}")
ax.set_xlabel("Schwelle t (höchste Klassenwahrscheinlichkeit)")
ax.set_ylim(0, 1)
ax.legend(loc="lower left", fontsize=8)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig("reports/figures/threshold_curve.png", dpi=150)
print("saved reports/threshold_val.csv, reports/threshold_result.csv, reports/figures/threshold_curve.png")
