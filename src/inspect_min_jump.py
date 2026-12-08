import pandas as pd

meta = pd.read_csv("data/processed/events_metadata.csv")
abs_jump = meta["jump_w"].abs()

min_jumps = [5, 10, 15, 20, 30]
kept = pd.DataFrame({
    m: (abs_jump >= m).groupby(meta["label"]).mean() * 100
    for m in min_jumps
}).round(1)

print("Share of windows kept per minimum jump (%):")
print(kept)