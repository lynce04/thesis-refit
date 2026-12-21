"""
Evaluation (E24): baseline + all models x seeds on one split.
First run on "val" (must reproduce final_val_*.csv), then ONCE on "test".
Usage: python -m src.training.evaluate_test <val|test>
"""
import os
import sys

import keras
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, confusion_matrix
from sklearn.tree import DecisionTreeClassifier

from src.training.data import LABELS, load_split, load_test, encode_labels, fit_scale, normalize
import src.training.models  # noqa: F401  registers PositionEmbedding, needed to load the transformer

MODELS = ["tcn", "lstm", "transformer"]
SEEDS = [0, 1, 2]

split = sys.argv[1]
if split not in ("val", "test"):
    sys.exit("usage: python -m src.training.evaluate_test <val|test>")


def scores(y_true, pred):
    macro_f1 = float(f1_score(y_true, pred, average="macro"))
    f1_class = np.asarray(f1_score(y_true, pred, average=None))
    return {"macro_f1": macro_f1, **{label: float(f) for label, f in zip(LABELS, f1_class)}}


def jump(X):
    return (X[:, 6] - X[:, 5]).reshape(-1, 1)   # anchor minus point before (same as baseline.py)


# --- data: scale always from train only (E24) ---
(X_train, y_train), (X_val, y_val) = load_split()
if split == "val":
    X_eval, y_eval = X_val, y_val
else:
    X_eval, y_eval = load_test()
scale = fit_scale(X_train)
Xn_eval = normalize(X_eval, scale)
yi_eval = encode_labels(y_eval)
print(f"split: {split}, windows: {len(X_eval)}, scale: {scale:.4f}", flush=True)

os.makedirs("reports", exist_ok=True)
rows = []

# --- baseline (E26): decision tree on the jump, trained on train ---
tree = DecisionTreeClassifier(max_depth=3, class_weight="balanced", random_state=0)
tree.fit(jump(X_train), y_train)
pred = encode_labels(tree.predict(jump(X_eval)))   # tree returns text labels -> numbers
rows.append({"model": "baseline", "seed": 0, **scores(yi_eval, pred)})
print(f"[baseline] Macro-F1 ({split}) = {rows[-1]['macro_f1']:.4f}", flush=True)
cm = confusion_matrix(yi_eval, pred, labels=range(len(LABELS)))
pd.DataFrame(cm, index=LABELS, columns=LABELS).to_csv(f"reports/{split}_confusion_baseline.csv")

# --- models: 3 types x 3 seeds (E31) ---
for name in MODELS:
    for seed in SEEDS:
        model = keras.models.load_model(f"models/{name}_seed{seed}.keras")
        model = keras.models.load_model(f"models/{name}_seed{seed}.keras")
        assert isinstance(model, keras.Model)
        pred = model.predict(Xn_eval, batch_size=2048, verbose=0).argmax(axis=1)
        pred = model.predict(Xn_eval, batch_size=2048, verbose=0).argmax(axis=1)
        rows.append({"model": name, "seed": seed, **scores(yi_eval, pred)})
        print(f"[{name} seed {seed}] Macro-F1 ({split}) = {rows[-1]['macro_f1']:.4f}", flush=True)
        if seed == 0:   # one confusion matrix per model is enough for the thesis
            cm = confusion_matrix(yi_eval, pred, labels=range(len(LABELS)))
            pd.DataFrame(cm, index=LABELS, columns=LABELS).to_csv(f"reports/{split}_confusion_{name}.csv")

# --- save + summary ---
table = pd.DataFrame(rows).round(4)
table.to_csv(f"reports/{split}_results.csv", index=False)
print()
print(table.to_string(index=False))
print()
summary = table.groupby("model")["macro_f1"].agg(["mean", "std"]).round(3)
print(summary)