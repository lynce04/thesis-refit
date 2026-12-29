"""
Task 2, step 2: supervised TCN (fallback fixed in protocol section 6, because the autoencoder failed).
Learns from the annotated anomalies of the training houses; everything is chosen on validation.
Usage: python -m src.anomaly.train_classifier
"""
import keras
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from src.anomaly.models import build_classifier
from src.anomaly.profile_data import STEP_MIN, load_profiles, fit_scale, normalize, report, strips, choose_threshold, hints

SEEDS = [0, 1, 2]
# at most this many windows per anomaly: one anomaly in house 10 lasts 96 days and would dominate the training
CAPS = {"all": None, "max 1 day": 48}             # training windows are 30 min apart -> 48 per day


class BestPrAuc(keras.callbacks.Callback):
    """early stopping on the PR-AUC of a validation subset"""
    def __init__(self, X, y, patience=4):
        super().__init__()
        self.X, self.y, self.patience, self.best, self.wait, self.weights = X, y, patience, -1.0, 0, None

    def on_epoch_end(self, epoch, logs=None):
        ap = average_precision_score(self.y, self.model.predict(self.X, batch_size=4096, verbose=0)[:, 0])
        if ap > self.best:
            self.best, self.wait, self.weights = ap, 0, self.model.get_weights()
        else:
            self.wait += 1
            self.model.stop_training = self.wait >= self.patience

    def on_train_end(self, logs=None):
        self.model.set_weights(self.weights)


def positives(d, cap):
    """anomalous windows, optionally only the first `cap` windows of every anomaly"""
    keep = []
    for _, _, i in strips(d):
        p = i[d["y"][i] == 1]
        if len(p) == 0:
            continue
        new = np.concatenate([[True], np.diff(d["end"][p]) > np.timedelta64(180, "m")])
        episode = np.cumsum(new)
        for e in np.unique(episode):
            keep.append(p[episode == e][:cap])
    return np.concatenate(keep)


if __name__ == "__main__":
    train, val = load_profiles("train"), load_profiles("val")
    normal = np.flatnonzero(train["y"] == 0)[::3]
    scale = fit_scale(train["X"][normal])
    Xv = normalize(val["X"], scale)
    sub = np.arange(len(Xv))[::5]                          # every 5th window for early stopping

    rows, scores = [], {}
    for name, score in (("z-score", val["z"]), ("runtime limit", val["runtime"].astype(float))):
        rows.append(report(name, val, score))
        scores[name] = score

    best_cap, first = None, {}
    for seed in SEEDS:
        for cap_name in (CAPS if seed == 0 else [max(first, key=first.get)]):
            pos = positives(train, CAPS[cap_name])
            index = np.concatenate([normal, pos])
            X, y = normalize(train["X"][index], scale), train["y"][index].astype(np.float32)
            keras.utils.set_random_seed(seed)
            model = build_classifier()
            model.compile(optimizer=keras.optimizers.Adam(0.001), loss="binary_crossentropy")
            weight = {0: 1.0, 1: len(normal) / len(pos)}   # both groups count the same
            h = model.fit(X, y, epochs=30, batch_size=512, class_weight=weight, verbose=0,
                          callbacks=[BestPrAuc(Xv[sub], val["y"][sub])])
            p = model.predict(Xv, batch_size=4096, verbose=0)[:, 0]
            key = f"TCN {cap_name} seed {seed}"
            rows.append({**report(key, val, p), "positives": len(pos), "epochs": len(h.history["loss"])})
            scores[key] = p
            if seed == 0:
                first[cap_name] = rows[-1]["pr_auc"]
            model.save(f"models/anomaly_tcn_{cap_name.replace(' ', '')}_seed{seed}.keras")
            print(pd.DataFrame(rows[-1:]).round(3).to_string(index=False), flush=True)

    for row in rows:                                       # hints per day for the threshold of N6b
        t = choose_threshold(val, scores[row["method"]])
        mean, worst, found, total = hints(val, scores[row["method"]], t)
        row.update({"threshold": t, "false_per_day": mean, "false_per_day_worst": worst, "found": found, "anomalies": total})
    table = pd.DataFrame(rows).round(4)
    table.to_csv("reports/anomaly_val_classifier.csv", index=False)
    print("\n" + table.to_string(index=False))
    print(f"scale: {scale:.6f}")
