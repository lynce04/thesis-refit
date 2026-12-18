"""
Random search (E24): the same number of trials per model type, drawn from a fixed search space.
Each trial is trained on the training houses and scored on the validation houses (Macro-F1).
Results are appended to reports/search_<model>.csv after every trial; a restart skips finished trials.
Usage: python -m src.training.search <tcn|lstm|transformer> [n_trials]
"""
import itertools
import os
import sys
import time

import keras
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from src.training.data import load_split, encode_labels, fit_scale, normalize, class_weights
from src.training.models import BUILDERS

SEED = 0
LEARNING_RATES = [0.003, 0.001, 0.0003]
SEARCH_SPACE = {
    "tcn": {"filters": [8, 16, 32, 64], "kernel_size": [2, 3, 5], "learning_rate": LEARNING_RATES},
    "lstm": {"units": [8, 16, 32, 64], "num_layers": [1, 2], "learning_rate": LEARNING_RATES},
    "transformer": {"d_model": [8, 16, 32], "num_heads": [1, 2, 4], "learning_rate": LEARNING_RATES},
}

model_name = sys.argv[1]
n_trials = int(sys.argv[2]) if len(sys.argv) > 2 else 20
space = SEARCH_SPACE[model_name]

# all combinations of the search space, shuffled with a fixed seed, first n_trials
combos = [dict(zip(space, values)) for values in itertools.product(*space.values())]
order = np.random.default_rng(SEED).permutation(len(combos))
trials = [combos[i] for i in order[:n_trials]]

(X_train, y_train), (X_val, y_val) = load_split()
scale = fit_scale(X_train)
Xn_train = normalize(X_train, scale)
Xn_val = normalize(X_val, scale)
yi_train = encode_labels(y_train)
yi_val = encode_labels(y_val)
weights = class_weights(yi_train)

out_path = f"reports/search_{model_name}.csv"
done = set(pd.read_csv(out_path)["trial"]) if os.path.exists(out_path) else set()

for trial, config in enumerate(trials):
    if trial in done:
        continue
    config = dict(config)
    learning_rate = config.pop("learning_rate")
    print(f"[{model_name} {trial + 1}/{n_trials}] start {config}, lr={learning_rate}", flush=True)

    keras.utils.set_random_seed(SEED)
    model = BUILDERS[model_name](**config)
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    early_stop = keras.callbacks.EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)
    start = time.time()
    history = model.fit(
        Xn_train, yi_train,
        validation_data=(Xn_val, yi_val),
        epochs=200, batch_size=512,
        class_weight=weights,
        callbacks=[early_stop],
        verbose=0,
    )
    minutes = (time.time() - start) / 60

    pred = model.predict(Xn_val, batch_size=2048, verbose=0).argmax(axis=1)
    macro_f1 = float(f1_score(yi_val, pred, average="macro"))
    row = {
        "trial": trial, **config, "learning_rate": learning_rate,
        "params": model.count_params(), "epochs": len(history.history["loss"]),
        "minutes": round(minutes, 1), "best_val_loss": round(min(history.history["val_loss"]), 4),
        "macro_f1": round(macro_f1, 4),
    }
    pd.DataFrame([row]).to_csv(out_path, mode="a", header=not os.path.exists(out_path), index=False)
    print(f"[{model_name} {trial + 1}/{n_trials}] Macro-F1 (val) = {macro_f1:.3f}  "
          f"({row['epochs']} epochs, {row['minutes']} min, {row['params']} params)", flush=True)

results = pd.read_csv(out_path).sort_values("macro_f1", ascending=False)
print("\nBest trials:")
print(results.head(5).to_string(index=False))