"""
Data preparation for training (E24, E27): load split, encode labels, normalize, class weights.
Usage (self-test): python -m src.training.data
"""
import numpy as np

LABELS = [
    "continuous_load_off", "continuous_load_on",
    "high_load_off", "high_load_on",
    "motor_load_off", "motor_load_on",
]
POINTS_BEFORE = 6      # points before the jump (window: 6 + anchor + 2)
LOG_SCALE_W = 10.0     # E27: x' = sign(x) * ln(1 + |x| / 10 W)


def load_split(path="data/processed/split.npz"):
    data = np.load(path)
    train = (data["X_train"], data["y_train"])
    val = (data["X_val"], data["y_val"])
    return train, val               # test is NOT loaded here (E24: only once at the end)
  
def load_test(path="data/processed/split.npz"):
    data = np.load(path)
    return data["X_test"], data["y_test"]     # only for evaluate_test.py (E24: once, at the end)


def encode_labels(y):
    lookup = {name: i for i, name in enumerate(LABELS)}   # "continuous_load_off" -> 0, ...
    return np.array([lookup[label] for label in y])


def compress(X):
    x = X - X[:, :POINTS_BEFORE].mean(axis=1, keepdims=True)   # remove base load
    return np.sign(x) * np.log1p(np.abs(x) / LOG_SCALE_W)              # log compression (E27)


def fit_scale(X_train):
    return np.percentile(np.abs(compress(X_train)), 99.9)      # one number, from train only


def normalize(X, scale):
    x = compress(X) / scale
    x = np.clip(x, -1.0, 1.0)
    return x[..., np.newaxis]       # (n, 9) -> (n, 9, 1): Keras wants 1 value per time step


def class_weights(y_int, alpha=1.0):
    counts = np.bincount(y_int, minlength=len(LABELS))
    weights = (len(y_int) / (len(LABELS) * counts)) ** alpha
    return {i: float(w) for i, w in enumerate(weights)}

if __name__ == "__main__":
    (X_train, y_train), (X_val, y_val) = load_split()
    scale = fit_scale(X_train)
    Xn_train = normalize(X_train, scale)
    y_train_int = encode_labels(y_train)
    print(f"scale: {scale:.3f}")
    print(f"X_train: {Xn_train.shape}, min {Xn_train.min():.2f}, max {Xn_train.max():.2f}")
    print("class weights:", {LABELS[i]: round(w, 2) for i, w in class_weights(y_train_int).items()})