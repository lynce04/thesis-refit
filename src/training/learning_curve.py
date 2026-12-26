"""
Learning curve (E34): does more training data help?
Tiny Transformer (model chosen in E35, best config E30) trained on 3 / 6 / 10 / 13 training houses, scored on validation.
Test stays closed. Usage: python -m src.training.learning_curve
"""
import os

import keras
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from src.training.data import LABELS, load_split, encode_labels, fit_scale, normalize, class_weights
from src.training.models import BUILDERS

MODEL_NAME = "transformer"                    # model chosen for the ESP32 (E35)
CONFIG = {"d_model": 32, "num_heads": 1}      # best Transformer (E30)
LEARNING_RATE = 0.003
SEEDS = [0, 1, 2]
N_HOUSES = [3, 6, 10, 13]                     # of 13 training houses = approx. 25 / 50 / 75 / 100 %

(X_train, y_train), (X_val, y_val) = load_split()
meta = pd.read_csv("data/processed/events_metadata_split.csv")
house_train = meta.loc[meta["split"] == "train", "house"].to_numpy()   # house of every train window
assert len(house_train) == len(X_train)
yi_train = encode_labels(y_train)
yi_val = encode_labels(y_val)
train_houses = np.unique(house_train)


def house_order(seed):
    # shuffle the houses; draw again until the smallest subset contains all 6 classes
    rng = np.random.default_rng(seed)
    while True:
        order = rng.permutation(train_houses)
        first = np.isin(house_train, order[:N_HOUSES[0]])
        if len(np.unique(yi_train[first])) == len(LABELS):
            return order


os.makedirs("reports", exist_ok=True)
rows = []
for seed in SEEDS:
    order = house_order(seed)
    for n in N_HOUSES:
        houses = order[:n]                         # the first n houses (nested: 3 are inside 6, ...)
        keep = np.isin(house_train, houses)
        X_sub, yi_sub = X_train[keep], yi_train[keep]
        scale = fit_scale(X_sub)                   # only from the data this run may use
        Xn_sub = normalize(X_sub, scale)
        Xn_val = normalize(X_val, scale)

        keras.utils.set_random_seed(seed)
        model = BUILDERS[MODEL_NAME](**CONFIG)
        model.compile(optimizer=keras.optimizers.Adam(learning_rate=LEARNING_RATE),
                      loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        early_stop = keras.callbacks.EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)
        history = model.fit(Xn_sub, yi_sub, validation_data=(Xn_val, yi_val),
                            epochs=200, batch_size=512, class_weight=class_weights(yi_sub),
                            callbacks=[early_stop], verbose=0)

        pred = model.predict(Xn_val, batch_size=2048, verbose=0).argmax(axis=1)
        macro_f1 = float(f1_score(yi_val, pred, average="macro"))
        rows.append({"seed": seed, "n_houses": n, "houses": " ".join(str(h) for h in sorted(houses)),
                     "windows": int(keep.sum()), "epochs": len(history.history["loss"]), "macro_f1": macro_f1})
        print(f"[seed {seed}] {n:2d} houses, {keep.sum():7d} windows -> Macro-F1 (val) = {macro_f1:.4f}", flush=True)
        pd.DataFrame(rows).round(4).to_csv(f"reports/learning_curve_{MODEL_NAME}.csv", index=False)   # save after every run

table = pd.DataFrame(rows).round(4)
print(table.to_string(index=False))
print(table.groupby("n_houses")["macro_f1"].agg(["mean", "std"]).round(3))