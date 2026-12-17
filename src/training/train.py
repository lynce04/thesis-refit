"""
Train one TCN on the event dataset and evaluate it on validation (E24).
Usage: python -m src.training.train
"""
import keras
from keras import layers
from sklearn.metrics import f1_score, classification_report, confusion_matrix

from src.training.data import LABELS, load_split, encode_labels, fit_scale, normalize, class_weights

SEED = 0


def build_tcn(filters=16, kernel_size=3):
    inputs = keras.Input(shape=(9, 1))
    x = layers.Conv1D(filters, kernel_size, padding="causal", activation="relu")(inputs)
    x = layers.Conv1D(filters, kernel_size, padding="causal", activation="relu", dilation_rate=2)(x)
    x = layers.Flatten()(x)
    outputs = layers.Dense(len(LABELS), activation="softmax")(x)
    return keras.Model(inputs, outputs)


# 1. data
keras.utils.set_random_seed(SEED)
(X_train, y_train), (X_val, y_val) = load_split()
scale = fit_scale(X_train)
Xn_train = normalize(X_train, scale)
Xn_val = normalize(X_val, scale)
yi_train = encode_labels(y_train)
yi_val = encode_labels(y_val)

# 2. model
model = build_tcn()
model.summary()

# 3. compile
model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.001),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"],
)

# 4. train
early_stop = keras.callbacks.EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)
model.fit(
    Xn_train, yi_train,
    validation_data=(Xn_val, yi_val),
    epochs=200,
    batch_size=512,
    class_weight=class_weights(yi_train, alpha=0.5),
    callbacks=[early_stop],
    verbose=2,
)

# 5. evaluate on validation
pred_val = model.predict(Xn_val, batch_size=2048).argmax(axis=1)
print(f"Macro-F1 (val): {f1_score(yi_val, pred_val, average='macro'):.3f}")
print(classification_report(yi_val, pred_val, target_names=LABELS, digits=3))
print(confusion_matrix(yi_val, pred_val))