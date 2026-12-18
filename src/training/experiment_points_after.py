"""
E12: does a longer window after the jump help? TCN with n = 1, 2, 3, 4 points after.
Same windows for all n (dataset with 4 points after, cut to 6 + 1 + n). Validation only.
Usage: python -m src.training.experiment_points_after
"""
import keras
import pandas as pd
from sklearn.metrics import f1_score
import numpy as np

from src.training.data import LABELS, POINTS_BEFORE, load_split, encode_labels, fit_scale, normalize, class_weights
from src.training.models import build_tcn

SEED = 0

(X_train_all, y_train), (X_val_all, y_val) = load_split("data/processed/split_after4.npz")
yi_train = encode_labels(y_train)
yi_val = encode_labels(y_val)
weights = class_weights(yi_train)

results = []
for n in [1, 2, 3, 4]:
    print(f"\n===== n = {n} points after the jump ({POINTS_BEFORE + 1 + n} values) =====")
    length = POINTS_BEFORE + 1 + n               # n=1 -> 8 values, n=4 -> 11 values
    X_train = X_train_all[:, :length]            # cut every window after n points
    X_val = X_val_all[:, :length]
    scale = fit_scale(X_train)
    Xn_train = normalize(X_train, scale)
    Xn_val = normalize(X_val, scale)

    keras.utils.set_random_seed(SEED)            # same start for every n -> fair
    model = build_tcn(window_length= length)
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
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
        verbose=2,                               # no line per epoch
    )

    pred = model.predict(Xn_val, batch_size=2048, verbose=0).argmax(axis=1)
    f1_macro = f1_score(yi_val, pred, average="macro")
    f1_class = np.asarray(f1_score(yi_val, pred, average=None))   # one F1 per class
    epochs = len(history.history["loss"])
    print(f"n = {n}: Macro-F1 (val) = {f1_macro:.3f}  ({epochs} epochs)")

    results.append({"n_after": n, "macro_f1": f1_macro, "epochs": epochs,
                    **{label: f1 for label, f1 in zip(LABELS, f1_class)}})

table = pd.DataFrame(results).round(3)
print(table.to_string(index=False))
table.to_csv("reports/e12_points_after.csv", index=False)