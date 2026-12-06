GRID_S = 8
MAX_FILL_S = 120
ON_THRESHOLD_W = {
    "high_load": 500,
    "motor_load": 30,
    "continuous_load": 15,
}


def to_grid(series):
    grid = series.resample(f"{GRID_S}s").last()
    return grid.ffill(limit=MAX_FILL_S // GRID_S)


def detect_events(filled, threshold):
    is_on = (filled >= threshold).astype(int)
    state_change = is_on.diff()
    valid = filled.notna() & filled.shift(1).notna()
    on_times = state_change.index[(state_change == 1) & valid]
    off_times = state_change.index[(state_change == -1) & valid]
    return on_times, off_times