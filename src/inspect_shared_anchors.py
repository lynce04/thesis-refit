import numpy as np
import pandas as pd

meta = pd.read_csv("data/processed/events_metadata.csv")
meta["label"] = np.load("data/processed/events_dataset.npz")["y"]

shared = meta[meta.duplicated(subset=["house", "anchor_time"], keep=False)]
info = shared.groupby(["house", "anchor_time"]).agg(
    labels=("label", lambda s: " + ".join(sorted(s))),
    n_channels=("channel", "nunique"),
)
info["same_channel"] = info["n_channels"] == 1

print(f"Anchors claimed by more than one event: {len(info)}")
print(pd.crosstab(info["labels"], info["same_channel"], margins=True)
      .sort_values("All", ascending=False).head(16))