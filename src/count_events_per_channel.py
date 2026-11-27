import pandas as pd
house = 2
grid_s = 8
max_fill_s = 120
event_threshold = 30

table = pd.read_csv("data/processed/channel_map.csv")
channels= table[(table["house_number"] == house) & (table["load_type"] != "excluded")]

df = pd.read_csv(f"data/raw/CLEAN_REFIT_081116/CLEAN_House{house}.csv", parse_dates=["Time"])
df= df.set_index("Time")

rows = []
for _ , row in channels.iterrows():
    channel = row["channel_num"]
    column = f"Appliance{channel}"

    grid = df[column].resample(f"{grid_s}s").last()
    grid= grid.ffill(limit=max_fill_s // grid_s)

    delta_p = grid.diff()
    count_on_events = (delta_p >= event_threshold).sum()
    count_off_events = (delta_p <= -event_threshold).sum()

    load_type = row["load_type"]
    name = row["name"]
    rows.append({"channel": channel,
                 "name": name,
                 "load_type": load_type,
                 "count_on_events": count_on_events,
                 "count_off_events": count_off_events})

table_new = pd.DataFrame(rows)

print(table_new)
print(table_new.groupby("load_type")[["count_on_events" , "count_off_events"]].sum())



  


