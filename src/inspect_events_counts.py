import pandas as pd

counts = pd.read_csv("data/processed/event_counts.csv")
top = counts.sort_values("on_events", ascending=False)
print(top.head(20).to_string())