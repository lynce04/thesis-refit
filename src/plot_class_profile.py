import numpy as np
import matplotlib.pyplot as plt

data = np.load("data/processed/events_dataset.npz")
X = data["X"]
y = data["y"]

print(X.shape)
print(X[0])
print(y[0])

baseline = X[:, :6].mean(axis=1, keepdims=True)
X_norm = X - baseline

print(X[0])
print(X_norm[0])

label = "high_load_on"
class_windows = X_norm[y == label]
median = np.median(class_windows, axis=0)

print(len(class_windows))
print(median)
print(f"{label:22s} median at 0/+8/+16 s: {median[6]:8.0f} {median[7]:8.0f} {median[8]:8.0f}")

seconds = np.arange(-6, 3) * 8
class_names = [
    "high_load_on", "continuous_load_on", "motor_load_on",
    "high_load_off", "continuous_load_off", "motor_load_off",
]

fig, axes = plt.subplots(2, 3, figsize=(15, 8))
axes = axes.flatten()

for i, label in enumerate(class_names):
    ax = axes[i]
    class_windows = X_norm[y == label]
    median = np.median(class_windows, axis=0)
    q25, q75 = np.percentile(class_windows, [25, 75], axis=0)

    ax.plot(seconds, median, marker="o")
    ax.fill_between(seconds, q25, q75, alpha=0.3)
    ax.axvline(0, color="gray", linestyle="--")
    ax.set_title(f"{label} (n={len(class_windows):,})")
    ax.set_xlabel("time relative to event [s]")
    ax.set_ylabel("power change [W]")

plt.tight_layout()
plt.savefig("reports/figures/class_profiles.png", dpi=150)
plt.show()