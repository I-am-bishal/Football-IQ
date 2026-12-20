"""Point-in-time feature engineering.

One row = one (player, as-of date D). Every feature may use only information that existed on or before D:

* age at D from date of birth;
* statistics of the last two COMPLETED seasons (season end date strictly before D);
* model H only: recorded valuations dated at least `lag_days` before D (never the valuation being predicted).

The same function builds training rows (D = each recorded valuation date, with a target) and prediction rows (D = the
as-of date, no target), so training and serving cannot drift apart. Contract expiry is deliberately NOT a feature:
only the current expiry is stored, so using it for past dates would leak the future.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

RATE_STATS = ["goals", "assists", "xg", "xa", "key_passes", "tackles", "interceptions"]
CATEGORICAL = ["position_group", "sub_position", "league"]
NUMERIC_S = (
    ["age", "age_sq", "minutes_l1", "minutes_l2", "apps_l1", "pass_pct_l1", "ga_p90_improvement", "has_advanced_l1"]
    + [f"{s}_p90_l1" for s in RATE_STATS]
    + [f"{s}_p90_l12" for s in RATE_STATS]
)
NUMERIC_H_EXTRA = ["log_lag1", "lag1_age_days", "log_lag2", "lag_log_change"]
META = ["player_id", "asof_date", "meta_season_l1", "meta_lag1_date", "meta_lag2_date", "meta_league_fallback"]


def feature_columns(variant: str) -> tuple[list[str], list[str]]:
    """(numeric, categorical) model inputs for a variant. S = stats only; H = stats plus lagged valuations."""
    if variant not in ("S", "H"):
        raise ValueError("variant must be 'S' or 'H'")
    return (NUMERIC_S + (NUMERIC_H_EXTRA if variant == "H" else []), list(CATEGORICAL))


def season_totals(stats: pd.DataFrame) -> pd.DataFrame:
    """Collapse club/competition rows to one row per player-season. A total is unknown (NaN) if any part is unknown."""
    s = stats.copy()
    keys = ["player_id", "season_start_year"]
    g = s.groupby(keys, sort=False)
    out = g[["minutes", "appearances", "goals", "assists"]].sum()
    for col in ["xg", "xa", "key_passes", "tackles", "interceptions"]:
        total = g[col].sum(min_count=1)
        any_null = s[col].isna().groupby([s[k] for k in keys], sort=False).any()
        out[col] = total.where(~any_null.reindex(total.index).fillna(False).astype(bool))
    w = s["pass_pct"] * s["minutes"]
    num = w.groupby([s[k] for k in keys], sort=False).sum(min_count=1)
    any_null = s["pass_pct"].isna().groupby([s[k] for k in keys], sort=False).any()
    mins = out["minutes"].replace(0, np.nan)
    out["pass_pct"] = (num / mins).where(~any_null.reindex(num.index).fillna(False).astype(bool))
    return out.reset_index()


def last_completed_season_start(d: pd.Series) -> pd.Series:
    """Start year of the most recent season whose end (30 June of the next year) is strictly before d."""
    after_june = (d.dt.month > 6) | ((d.dt.month == 6) & (d.dt.day > 30))
    return np.where(after_june, d.dt.year - 1, d.dt.year - 2)


def _per90(total: pd.Series, minutes: pd.Series, min_minutes: int) -> pd.Series:
    rate = total / minutes * 90.0
    return rate.where(minutes >= min_minutes).round(9)


def build_features(
    frames: dict[str, pd.DataFrame],
    asof: pd.DataFrame,
    variant: str,
    *,
    lag_days: tuple[int, int] = (180, 360),
    min_minutes: int = 270,
) -> pd.DataFrame:
    """asof: DataFrame[player_id, asof_date, (optional) club_id, (optional) target_value_eur]. Returns one feature row per input row."""
    numeric, categorical = feature_columns(variant)
    base = asof.copy().reset_index(drop=True)
    base["asof_date"] = pd.to_datetime(base["asof_date"]).astype("datetime64[ns]")
    players = frames["players"].assign(dob=lambda x: pd.to_datetime(x["dob"]).astype("datetime64[ns]"))
    df = base.merge(players[["player_id", "dob", "position_group", "sub_position", "current_club_id"]], on="player_id", how="left", validate="m:1")
    if df["dob"].isna().any():
        raise ValueError("as-of rows reference unknown players")

    # ---- age (known at D)
    df["age"] = (df["asof_date"] - df["dob"]).dt.days / 365.25
    df["age_sq"] = df["age"] ** 2

    # ---- league at D: the club recorded on the valuation, else the player's current club (counted, see metrics)
    club_col = df["club_id"] if "club_id" in df else pd.Series(np.nan, index=df.index)
    df["meta_league_fallback"] = club_col.isna()
    df["_club"] = club_col.fillna(df["current_club_id"])
    df = df.merge(frames["clubs"].rename(columns={"club_id": "_club"}), on="_club", how="left", validate="m:1")

    # ---- last two completed seasons
    totals = season_totals(frames["stats"])
    y1 = last_completed_season_start(df["asof_date"])
    df["meta_season_l1"] = y1
    for tag, year in (("l1", y1), ("l2", y1 - 1)):
        key = df[["player_id"]].assign(season_start_year=year)
        t = key.merge(totals, on=["player_id", "season_start_year"], how="left")
        for c in ["minutes", "appearances", "goals", "assists", "xg", "xa", "key_passes", "tackles", "interceptions", "pass_pct"]:
            df[f"{c}_{tag}"] = t[c].to_numpy()

    for s in RATE_STATS:
        df[f"{s}_p90_l1"] = _per90(df[f"{s}_l1"], df["minutes_l1"], min_minutes)
        # two-season rate: only seasons where this stat is known contribute to both numerator and denominator
        known1, known2 = df[f"{s}_l1"].notna(), df[f"{s}_l2"].notna()
        num = df[f"{s}_l1"].where(known1, 0) + df[f"{s}_l2"].where(known2, 0)
        den = df["minutes_l1"].where(known1, 0).fillna(0) + df["minutes_l2"].where(known2, 0).fillna(0)
        df[f"{s}_p90_l12"] = (num / den.replace(0, np.nan) * 90.0).where(den >= min_minutes).round(9)
    ga1 = _per90(df["goals_l1"] + df["assists_l1"], df["minutes_l1"], min_minutes)
    ga2 = _per90(df["goals_l2"] + df["assists_l2"], df["minutes_l2"], min_minutes)
    df["ga_p90_improvement"] = ga1 - ga2
    df["has_advanced_l1"] = df["xg_l1"].notna().astype(float)
    df["apps_l1"] = df["appearances_l1"]
    df["pass_pct_l1"] = df["pass_pct_l1"]

    # ---- model H: lagged recorded valuations, strictly older than D - lag_days
    df["meta_lag1_date"] = pd.NaT
    df["meta_lag2_date"] = pd.NaT
    if variant == "H":
        vals = frames["valuations"][["player_id", "valuation_date", "value_eur"]].assign(
            valuation_date=lambda x: pd.to_datetime(x["valuation_date"]).astype("datetime64[ns]")
        ).sort_values("valuation_date")
        for n, days in enumerate(lag_days, start=1):
            left = df[["player_id", "asof_date"]].assign(_cut=df["asof_date"] - pd.Timedelta(days=days)).reset_index().sort_values("_cut")
            m = pd.merge_asof(left, vals, left_on="_cut", right_on="valuation_date", by="player_id", direction="backward").set_index("index").sort_index()
            df[f"meta_lag{n}_date"] = m["valuation_date"].to_numpy()
            df[f"log_lag{n}"] = np.log1p(m["value_eur"].astype(float)).to_numpy()
        same = df["meta_lag1_date"] == df["meta_lag2_date"]  # no older point: a zero "change" would be a fabricated signal
        df.loc[same, ["log_lag2", "meta_lag2_date"]] = np.nan
        df["lag1_age_days"] = (df["asof_date"] - df["meta_lag1_date"]).dt.days
        df["lag_log_change"] = df["log_lag1"] - df["log_lag2"]

    out = df[META + numeric + categorical].copy()
    out[numeric] = out[numeric].astype(float)  # stable dtypes: an all-present column must not turn into int64 at serving time
    if "target_value_eur" in df:
        out["target_value_eur"] = df["target_value_eur"].to_numpy()
        out["target_log"] = np.log1p(out["target_value_eur"].astype(float))
    for c in categorical:
        out[c] = out[c].astype("object").where(out[c].notna(), "unknown")
    return out


def training_rows(frames: dict[str, pd.DataFrame], variant: str, lag_days=(180, 360), min_minutes: int = 270) -> pd.DataFrame:
    """Snapshot rows: one per recorded valuation. Variant H keeps only rows that have a valuation at least `lag_days[0]` older."""
    v = frames["valuations"].rename(columns={"valuation_date": "asof_date", "value_eur": "target_value_eur"})
    asof = v[["player_id", "asof_date", "club_id", "target_value_eur"]]
    out = build_features(frames, asof, variant, lag_days=lag_days, min_minutes=min_minutes)
    if variant == "H":
        out = out[out["log_lag1"].notna()]
    return out.sort_values(["asof_date", "player_id"]).reset_index(drop=True)
