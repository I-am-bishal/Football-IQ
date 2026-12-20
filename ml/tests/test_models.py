"""Conformal coverage, SHAP aggregation, clipping and an end-to-end training smoke test on synthetic frames."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from ml import intervals
from ml.explain import original_feature
from ml.train import ClipToTrainRange, load_config, run_variant


def test_conformal_coverage_on_exchangeable_data():
    rng = np.random.default_rng(0)
    pred_cal, pred_test = rng.normal(15, 1, 2000), rng.normal(15, 1, 5000)
    cal = intervals.calibrate(pred_cal, pred_cal + rng.normal(0, 0.3, 2000), 0.2, bins=3, min_bin=100)
    assert cal["mode"] == "mondrian"
    cov = intervals.coverage(pred_test + rng.normal(0, 0.3, 5000), pred_test, cal)
    assert 0.77 <= cov <= 0.84


def test_conformal_small_sample_falls_back_to_global_and_is_conservative():
    cal = intervals.calibrate(np.zeros(20), np.linspace(-1, 1, 20), 0.2, bins=3, min_bin=100)
    assert cal["mode"] == "global"
    lo, hi = intervals.interval_eur(np.array([15.0]), cal)
    assert 0 <= lo[0] < np.expm1(15.0) < hi[0]


def test_interval_never_negative():
    cal = {"alpha": 0.2, "n": 10, "global_q": 50.0, "edges": None, "bin_q": None, "mode": "global"}
    lo, hi = intervals.interval_eur(np.array([10.0]), cal)
    assert lo[0] == 0.0 and hi[0] > 0


def test_shap_feature_mapping():
    num, cat = ["age", "xg_p90_l1"], ["position_group", "sub_position", "league"]
    assert original_feature("cat__position_group_FWD", num, cat) == "position_group"
    assert original_feature("cat__sub_position_Centre-Back", num, cat) == "sub_position"
    assert original_feature("num__missingindicator_xg_p90_l1", num, cat) == "xg_p90_l1"
    assert original_feature("num__age", num, cat) == "age"


def test_clip_to_train_range_bounds_extrapolation_and_keeps_nan():
    train = pd.DataFrame({"a": np.r_[np.full(200, 182.0), [183.0] * 5]})
    c = ClipToTrainRange().fit(train)
    out = c.transform(pd.DataFrame({"a": [361.0, np.nan, 100.0]}))
    assert out[0, 0] <= 183.0 and np.isnan(out[1, 0]) and out[2, 0] >= 182.0


def test_end_to_end_training_smoke(frames, tmp_path):
    cfg = load_config()
    cfg["search"].update(cv_splits=2, rf_iter=1, xgb_iter=1)
    for v in ("S", "H"):
        m = run_variant(v, frames, cfg, tmp_path)
        d = tmp_path / m["version"]
        assert (d / "model.joblib").exists() and (d / "metrics.json").exists()
        saved = json.loads((d / "metrics.json").read_text())
        assert saved["trained_on_demo_data"] is True and "TRAINED ON SYNTHETIC DEMO DATA" in saved["limitations"][0]
        assert saved["periods"]["train"][1] < saved["periods"]["validation"][0] <= saved["periods"]["validation"][1] < saved["periods"]["test"][0]
        assert 0 <= saved["interval"]["test_coverage"] <= 1 and saved["test_baseline"]["n"] == saved["test"]["n"]
        assert set(saved["candidates_validation"]) == {"lr", "rf", "xgb"}
