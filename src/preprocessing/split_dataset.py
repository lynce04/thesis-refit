"""
Split the event dataset into train / val / test by house (E24).
Usage: python -m src.preprocessing.split_dataset
"""
import numpy as np
import pandas as pd
import sys
VAL_HOUSES = [3, 4, 13]
TEST_HOUSES = [7, 8, 19, 21]

points_after = int(sys.argv[1]) if len(sys.argv) > 1 else 2
suffix = "" if points_after == 2 else f"_after{points_after}"

data = np.load(f"data/processed/events_dataset{suffix}.npz")
X = data["X"] 
y = data["y"]
meta = pd.read_csv(f"data/processed/events_metadata{suffix}.csv")
assert len(X) == len(meta)

is_val = meta["house"].isin(VAL_HOUSES).to_numpy()
is_test = meta["house"].isin(TEST_HOUSES).to_numpy() 
is_train = ~is_val & ~is_test
  
meta["split"] = "train"                      # first: every window is "train"
meta.loc[is_val, "split"] = "val"            # overwrite: windows of houses 3, 4, 13
meta.loc[is_test, "split"] = "test"          # overwrite: windows of houses 7, 8, 19, 21

table = pd.crosstab(meta["split"], meta["label"], margins=True)
print(table)  


share = pd.crosstab(meta["split"], meta["label"], normalize = "columns")
print ((share*100).round(1))

np.savez(
    f"data/processed/split{suffix}.npz",
    X_train=X[is_train], y_train=y[is_train],
    X_val=X[is_val],     y_val=y[is_val],
    X_test=X[is_test],   y_test=y[is_test],
)
meta.to_csv(f"data/processed/events_metadata_split{suffix}.csv", index=False)
print("Saved split.npz and events_metadata_split.csv")

print(len(X[is_train]) + len(X[is_val]) + len(X[is_test]) == len(X))