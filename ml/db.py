"""Load training/prediction frames from PostgreSQL. Reads only; uses the backend's DATABASE_URL."""

from __future__ import annotations

import pandas as pd
from sqlalchemy import text

from app.database import engine


def _q(sql: str, **params) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def load_frames() -> dict[str, pd.DataFrame]:
    players = _q("SELECT id AS player_id, dob, position_group, position AS sub_position, current_club_id, data_label FROM players")
    clubs = _q("SELECT c.id AS club_id, l.name AS league FROM clubs c JOIN leagues l ON l.id = c.league_id")
    valuations = _q("SELECT player_id, valuation_date, value_eur, club_id, data_label FROM market_valuations")
    stats = _q(
        """SELECT ps.player_id, EXTRACT(YEAR FROM s.start_date)::int AS season_start_year, ps.minutes, ps.appearances, ps.goals, ps.assists,
                  ps.xg, ps.xa, ps.key_passes, ps.pass_pct, ps.tackles, ps.interceptions
           FROM player_statistics ps JOIN seasons s ON s.id = ps.season_id"""
    )
    players["dob"] = pd.to_datetime(players["dob"])
    valuations["valuation_date"] = pd.to_datetime(valuations["valuation_date"])
    return {"players": players, "clubs": clubs, "valuations": valuations, "stats": stats}
