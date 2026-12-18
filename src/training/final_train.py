"""
Final training (E24): the best configuration of each model type (search, E30) with 3 seeds.
Scored on validation only; the models are saved for the test (once, at the end) and INT8 conversion.
Usage: python -m src.training.final_train <tcn|lstm|transformer>
"""
import os
import sys

import keras
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from src.training.data import LABELS, load_split, encode_labels, fit_scale, normalize, class_weights
from src.training.models import BUILDERS

SEEDS = [0, 1, 2]
BEST_CONFIG = {   # best trial per model type in reports/search_<model>.csv (E30)
    "tcn": {"filters": 32, "kernel_size": 2, "learning_rate": 0.003},
    "lstm": {"units": 8, "num_layers": 2, "learning_rate": 0.001},
    "transformer": {"d_model": 32, "num_heads": 1, "learning_rate": 0.003},
}

model_name = sys.argv[1]
config = dict(BEST_CONFIG[model_name])
learning_rate = config.pop("learning_rate")

(X_train, y_train), (X_val, y_val) = load_split()
scale = fit_scale(X_train)
Xn_train = normalize(X_train, scale)
Xn_val = normalize(X_val, scale)
yi_train = encode_labels(y_train)
yi_val = encode_labels(y_val)
weights = class_weights(yi_train)

os.makedirs("models", exist_ok=True)
out_path = f"reports/final_val_{model_name}.csv"
rows = []
for seed in SEEDS:
    print(f"[{model_name} seed {seed}] training {config}, lr={learning_rate}", flush=True)
    keras.utils.set_random_seed(seed)
    model = BUILDERS[model_name](**config)
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    early_stop = keras.callbacks.EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)
    history = model.fit(
        Xn_train, yi_train,
        validation_data=(Xn_val, yi_val),
        epochs=200, batch_size=512,
        class_weight=weights,
        callbacks=[early_stop],
        verbose=0,
    )
    model.save(f"models/{model_name}_seed{seed}.keras")

    pred = model.predict(Xn_val, batch_size=2048, verbose=0).argmax(axis=1)
    macro_f1 = float(f1_score(yi_val, pred, average="macro"))
    f1_class = np.asarray(f1_score(yi_val, pred, average=None))
    rows.append({"seed": seed, "epochs": len(history.history["loss"]), "macro_f1": macro_f1,
                 **{label: f1 for label, f1 in zip(LABELS, f1_class)}})
    print(f"[{model_name} seed {seed}] Macro-F1 (val) = {macro_f1:.3f}", flush=True)

table = pd.DataFrame(rows).round(4)
table.to_csv(out_path, index=False)
print(table.to_string(index=False))
print(f"\n{model_name}: Macro-F1 (val) = {table['macro_f1'].mean():.3f} ± {table['macro_f1'].std():.3f}")
print(f"scale (for the ESP32): {scale:.4f}")