import pandas as pd
import matplotlib.pyplot as plt

house = 10
grid_s = 8
max_fill_s = 120

channel_map = pd.read_csv("data/processed/channel_map.csv")
channels= channel_map[( channel_map["house_number"] == house) & (channel_map["load_type"] != "excluded")]

df = pd.read_csv(f"data/raw/CLEAN_REFIT_081116/CLEAN_House{house}.csv", parse_dates=["Time"])
df = df.set_index("Time")

fig, axes = plt.subplots(3, 3, figsize=(15, 12))
axes = axes.flatten()

for i, (_, row) in enumerate(channels.iterrows()):
    ax = axes[i]

    channel = row["channel_num"]
    column = f"Appliance{channel}"

    grid = df[column].resample(f"{grid_s}s").last()
    filled = grid.ffill(limit=max_fill_s // grid_s)
    values = filled.dropna()

    if row["load_type"] == "continuous_load":
        ax.hist(values, bins=100, range=(0, 300))
    else:
        ax.hist(values, bins=100)
    ax.set_title(f"{row['name']} ({row['load_type']})")
    ax.set_xlabel("power [W]")
    ax.set_yscale("log")
    ax.set_ylabel("count (log)")

plt.tight_layout()

plt.savefig(f"reports/figures/histogram_house{house}.png", dpi=150)
plt.show()

