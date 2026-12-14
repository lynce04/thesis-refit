import numpy as np

GRID_S = 8
MAX_FILL_S = 120
ON_THRESHOLD_W = {
    "high_load": 500,
    "motor_load": 30,
    "continuous_load": 15,
}
ANCHOR_TOLERANCE = 2  # grid points searched around the appliance event (E18)
MIN_JUMP_W = 15  # smallest aggregate jump accepted as an anchor (E20)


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


def find_anchor(delta_p, position, direction, tolerance=ANCHOR_TOLERANCE):
    """
    Return the position of the largest aggregate jump in the matching direction
    within +/- tolerance grid points around position, or None if that jump is
    smaller than MIN_JUMP_W.
    """
    start = position - tolerance
    end = position + tolerance + 1
    if start < 0:
        return None

    around = delta_p.iloc[start:end]
    if len(around) != 2 * tolerance + 1 or around.isna().any():
        return None

    values = around.to_numpy()
    if direction == "on":
        best = np.argmax(values)
        if values[best] < MIN_JUMP_W:
            return None
    else:
        best = np.argmin(values)
        if values[best] > -MIN_JUMP_W:
            return None

    return int(start + best)
