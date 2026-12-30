"""Automated leakage checks. These are the guarantees the methodology document makes."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ml.features import build_features, feature_columns, last_completed_season_start, training_rows
from ml.splits import chronological_split


def test_season_used_is_completed_before_asof(frames):
    df = training_rows(frames, "S")
    season_end = pd.to_datetime((df["meta_season_l1"] + 1).astype(int).astype(str) + "-06-30")
    assert (season_end < df["asof_date"]).all()
    assert ((season_end + pd.Timedelta(days=366)) >= df["asof_date"]).all()  # and it is the MOST RECENT completed one


@pytest.mark.parametrize("d,expected", [("2022-06-30", 2020), ("2022-07-01", 2021), ("2022-12-31", 2021), ("2023-01-01", 2021), ("2023-06-30", 2021)])
def test_season_boundary(d, expected):
    assert int(last_completed_season_start(pd.Series(pd.to_datetime([d])))[0]) == expected


def test_lagged_valuations_are_at_least_180_days_old(frames):
    df = training_rows(frames, "H")
    assert len(df) > 100
    assert ((df["asof_date"] - df["meta_lag1_date"]).dt.days >= 180).all()
    has2 = df["meta_lag2_date"].notna()
    assert ((df.loc[has2, "asof_date"] - df.loc[has2, "meta_lag2_date"]).dt.days >= 360).all()
    assert (df.loc[has2, "meta_lag2_date"] < df.loc[has2, "meta_lag1_date"]).all()


def test_target_is_not_a_feature(frames):
    for variant in "SH":
        num, cat = feature_columns(variant)
        assert not any(c.startswith("target") for c in num + cat)
        df = training_rows(frames, variant)
        for c in num:
            assert not np.allclose(df[c].fillna(-1).to_numpy(float), df["target_log"].to_numpy(float))
            assert not np.allclose(df[c].fillna(-1).to_numpy(float), df["target_value_eur"].to_numpy(float))


def test_variant_s_never_touches_valuations(frames):
    """Variant S must be computable (and identical) with the valuation history removed entirely."""
    df = training_rows(frames, "S")
    stripped = dict(frames, valuations=frames["valuations"].iloc[0:0])
    again = build_features(stripped, frames["valuations"].rename(columns={"valuation_date": "asof_date"})[["player_id", "asof_date", "club_id"]], "S")
    num, cat = feature_columns("S")
    pd.testing.assert_frame_equal(df[num + cat].reset_index(drop=True), again.sort_values(["asof_date", "player_id"]).reset_index(drop=True)[num + cat])


@pytest.mark.parametrize("variant", ["S", "H"])
def test_future_invariance(frames, variant):
    """Deleting every record dated after D0 must not change any feature row dated on or before D0."""
    d0 = pd.Timestamp("2022-03-15")
    full = training_rows(frames, variant)
    past = {
        **frames,
        "valuations": frames["valuations"][frames["valuations"]["valuation_date"] <= d0],
        "stats": frames["stats"][frames["stats"]["season_start_year"] + 1 <= d0.year - (0 if d0 > pd.Timestamp(d0.year, 6, 30) else 1)],
    }
    trunc = training_rows(past, variant)
    a = full[full["asof_date"] <= d0].reset_index(drop=True)
    b = trunc[trunc["asof_date"] <= d0].reset_index(drop=True)
    assert len(a) == len(b) > 50
    num, cat = feature_columns(variant)
    pd.testing.assert_frame_equal(a[["player_id", "asof_date"] + num + cat], b[["player_id", "asof_date"] + num + cat])


def test_prediction_features_equal_training_features(frames):
    """Serving path == training path: same function, same numbers for the same (player, date)."""
    train = training_rows(frames, "H")
    pick = train.sample(25, random_state=1)
    served = build_features(frames, pick[["player_id", "asof_date"]].assign(club_id=np.nan), "H")
    num, cat = feature_columns("H")
    t = pick.sort_values(["player_id", "asof_date"]).reset_index(drop=True)
    s = served.sort_values(["player_id", "asof_date"]).reset_index(drop=True)
    pd.testing.assert_frame_equal(t[num], s[num])


def test_splits_are_ordered_and_disjoint(frames):
    df = training_rows(frames, "S")
    sp = chronological_split(df["asof_date"], 0.6, 0.2)
    assert not (sp.train & sp.val).any() and not (sp.train & sp.test).any() and not (sp.val & sp.test).any()
    assert (sp.train | sp.val | sp.test).all()
    assert df.loc[sp.train, "asof_date"].max() < df.loc[sp.val, "asof_date"].min()
    assert df.loc[sp.val, "asof_date"].max() < df.loc[sp.test, "asof_date"].min()


def test_split_rejects_bad_fractions():
    with pytest.raises(ValueError):
        chronological_split(pd.Series(pd.date_range("2020-01-01", periods=50)), 0.7, 0.4)


def test_split_with_a_mass_point_final_date_makes_it_the_test_set():
    import pandas as pd

    from ml.splits import chronological_split

    early = pd.date_range("2015-01-01", periods=300, freq="7D").repeat(2)
    d = pd.Series(list(early) + [pd.Timestamp("2026-12-22")] * 700)  # 700 of 1300 rows share the last date
    sp = chronological_split(d, 0.6, 0.2)
    dd = pd.to_datetime(d)
    assert (dd[sp.test] == pd.Timestamp("2026-12-22")).all() and sp.test.sum() == 700
    assert dd[sp.train].max() < dd[sp.val].min() and dd[sp.val].max() < dd[sp.test].min()
    assert sp.train.sum() > sp.val.sum() > 0
