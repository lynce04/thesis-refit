"""
Split the event dataset into train / val / test by house (E24).
Usage: python -m src.preprocessing.split_dataset
"""
import numpy as np
import pandas as pd

VAL_HOUSES = [3, 4, 13]
TEST_HOUSES = [7, 8, 19, 21]

data = np.load("data/processed/events_dataset.npz")
X = data["X"] 
y = data["y"]
meta = pd.read_csv("data/processed/events_metadata.csv")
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
    "data/processed/split.npz",
    X_train=X[is_train], y_train=y[is_train],
    X_val=X[is_val],     y_val=y[is_val],
    X_test=X[is_test],   y_test=y[is_test],
)
meta.to_csv("data/processed/events_metadata_split.csv", index=False)
print("Saved split.npz and events_metadata_split.csv")

print(len(X[is_train]) + len(X[is_val]) + len(X[is_test]) == len(X))