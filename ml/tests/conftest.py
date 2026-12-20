"""Synthetic in-memory frames for ML tests (no database needed)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


@pytest.fixture(scope="session")
def frames():
    rng = np.random.default_rng(7)
    n = 120
    players = pd.DataFrame({
        "player_id": range(1, n + 1),
        "dob": pd.to_datetime("1990-01-01") + pd.to_timedelta(rng.integers(0, 3650, n), unit="D"),
        "position_group": rng.choice(["GK", "DEF", "MID", "FWD"], n),
        "sub_position": "x",
        "current_club_id": rng.integers(1, 5, n),
        "data_label": "DEMO",
    })
    clubs = pd.DataFrame({"club_id": [1, 2, 3, 4], "league": ["A", "A", "B", "B"]})
    rows = []
    for pid in players.player_id:
        for d in pd.date_range("2019-01-01", "2024-12-01", freq="170D"):
            rows.append((pid, d, int(np.exp(rng.normal(15, 1))), int(rng.integers(1, 5))))
    valuations = pd.DataFrame(rows, columns=["player_id", "valuation_date", "value_eur", "club_id"])
    srows = []
    for pid in players.player_id:
        for y in range(2017, 2025):
            m = int(rng.integers(0, 3400))
            srows.append((pid, y, m, m // 80, int(rng.integers(0, 20)), int(rng.integers(0, 12)),
                          np.nan if rng.random() < 0.3 else float(rng.random() * 10), np.nan, np.nan, np.nan, np.nan, np.nan))
    stats = pd.DataFrame(srows, columns=["player_id", "season_start_year", "minutes", "appearances", "goals", "assists",
                                         "xg", "xa", "key_passes", "pass_pct", "tackles", "interceptions"])
    return {"players": players, "clubs": clubs, "valuations": valuations, "stats": stats}
