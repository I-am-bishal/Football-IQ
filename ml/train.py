"""Train, compare and register the market-value models.

    cd football-iq && PYTHONPATH=backend backend/.venv/bin/python -m ml.train --variants H S

Protocol (everything is chronological, nothing is shuffled):
  1. Snapshot rows split by valuation date into train < validation < test.
  2. Linear regression, random forest and XGBoost are tuned INSIDE the training period (TimeSeriesSplit).
  3. The winner is chosen on validation RMSE (log scale). The three candidates are never ranked on the test set.
  4. Conformal intervals are calibrated on validation residuals.
  5. The test set is scored ONCE for the chosen model and for a naive baseline. Coverage of the intervals is checked on it.
The final model is fitted on the training period only, so calibration residuals are honest.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
import xgboost
import yaml
from sklearn.base import BaseEstimator, OneToOneFeatureMixin, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.validation import validate_data
from xgboost import XGBRegressor

from ml import evaluate, intervals
from ml.explain import Explainer
from ml.features import feature_columns, training_rows
from ml.splits import chronological_split

ROOT = Path(__file__).resolve().parent
ALGOS = ("lr", "rf", "xgb")


def load_config(path: Path | None = None) -> dict:
    return yaml.safe_load((path or ROOT / "config.yaml").read_text())


# ------------------------------------------------------------------------------------------------ models
class ClipToTrainRange(OneToOneFeatureMixin, TransformerMixin, BaseEstimator):
    """Winsorise each numeric input to its 1st-99th percentile in the TRAINING data (NaN stays NaN).

    A linear model extrapolates without limit: a feature that barely varies in training (e.g. 'days since the earlier
    valuation' when valuations arrive in fixed half-year snapshots) turns a modest out-of-range value into an absurd
    prediction. Clipping bounds that damage. Tree models do not need it.
    """

    def fit(self, X, y=None):
        X = validate_data(self, X, ensure_all_finite="allow-nan", reset=True)
        self.lo_ = np.nanpercentile(X, 1, axis=0)
        self.hi_ = np.nanpercentile(X, 99, axis=0)
        return self

    def transform(self, X):
        X = validate_data(self, X, ensure_all_finite="allow-nan", reset=False)
        return np.clip(X, self.lo_, self.hi_)


def make_pipeline(algo: str, numeric: list[str], categorical: list[str], seed: int) -> Pipeline:
    onehot = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    if algo == "xgb":
        # XGBoost handles missing numeric values natively, so no imputation and no indicators.
        pre = ColumnTransformer([("num", "passthrough", numeric), ("cat", onehot, categorical)])
        model = XGBRegressor(tree_method="hist", random_state=seed, n_jobs=4, objective="reg:squarederror")
    else:
        impute = SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)
        num = Pipeline([("clip", ClipToTrainRange()), ("impute", impute), ("scale", StandardScaler())]) if algo == "lr" else impute
        pre = ColumnTransformer([("num", num, numeric), ("cat", onehot, categorical)])
        model = LinearRegression() if algo == "lr" else RandomForestRegressor(random_state=seed, n_jobs=4)
    pre.set_output(transform="pandas")
    return Pipeline([("pre", pre), ("model", model)])


def search_space(algo: str) -> dict:
    if algo == "rf":
        return {"model__n_estimators": [200, 400], "model__max_depth": [8, 12, 16, None], "model__min_samples_leaf": [2, 5, 10, 20], "model__max_features": [0.3, 0.5, 0.8, 1.0]}
    return {
        "model__n_estimators": [200, 400, 700], "model__learning_rate": [0.02, 0.05, 0.1], "model__max_depth": [3, 4, 5, 6],
        "model__min_child_weight": [1, 5, 10], "model__subsample": [0.7, 0.9, 1.0], "model__colsample_bytree": [0.6, 0.8, 1.0], "model__reg_lambda": [1, 5, 20],
    }


def fit_candidate(algo: str, X: pd.DataFrame, y: np.ndarray, numeric, categorical, cfg: dict) -> tuple[Pipeline, dict]:
    pipe = make_pipeline(algo, numeric, categorical, cfg["seed"])
    if algo == "lr":
        return pipe.fit(X, y), {}
    n_iter = cfg["search"]["rf_iter" if algo == "rf" else "xgb_iter"]
    cv = TimeSeriesSplit(n_splits=cfg["search"]["cv_splits"])  # X is sorted by date: each fold validates on a later period
    search = RandomizedSearchCV(pipe, search_space(algo), n_iter=n_iter, cv=cv, scoring="neg_root_mean_squared_error", random_state=cfg["seed"], n_jobs=1, refit=True)
    search.fit(X, y)
    return search.best_estimator_, {k.replace("model__", ""): (v.item() if hasattr(v, "item") else v) for k, v in search.best_params_.items()}


# ------------------------------------------------------------------------------------------------ baselines
def baseline_predict(variant: str, train: pd.DataFrame, target: pd.DataFrame) -> np.ndarray:
    """H: persistence (the last recorded valuation). S: median of training valuations for the same position group and age band."""
    if variant == "H":
        return target["log_lag1"].to_numpy(float)
    band = lambda d: pd.cut(d["age"], [0, 21, 25, 29, 33, 99], labels=False)  # noqa: E731
    keyed = train.assign(_b=band(train)).groupby(["position_group", "_b"])["target_log"].median()
    fallback = train["target_log"].median()
    keys = list(zip(target["position_group"], band(target)))
    return np.array([keyed.get(k, fallback) for k in keys], float)


# ------------------------------------------------------------------------------------------------ one variant
def run_variant(variant: str, frames: dict, cfg: dict, art_root: Path) -> dict:
    numeric, categorical = feature_columns(variant)
    rows = training_rows(frames, variant, tuple(cfg["features"]["lag_days"]), cfg["features"]["min_minutes_for_rate"])
    if variant == "S":
        # Variant S is a performance model. Without match statistics it would only learn age and position: refuse rather than mislead.
        covered = float(rows["minutes_l1"].notna().mean()) if len(rows) and "minutes_l1" in rows else 0.0
        min_cov = cfg.get("min_stats_coverage", 0.25)
        if covered < min_cov:
            print(f"[S] skipped: only {covered:.1%} of snapshot rows have last-season statistics (needs {min_cov:.0%}). Import match statistics to train the stats-only model.")
            return {}
    if len(rows) < cfg["min_rows"]:
        raise SystemExit(f"[{variant}] only {len(rows)} usable snapshot rows (< {cfg['min_rows']}). Import more data before training.")
    sp = chronological_split(rows["asof_date"], cfg["split"]["train_frac"], cfg["split"]["val_frac"])
    tr, va, te = rows[sp.train], rows[sp.val], rows[sp.test]
    cols = numeric + categorical
    print(f"[{variant}] rows train/val/test = {len(tr)}/{len(va)}/{len(te)}  ({tr.asof_date.min().date()}..{tr.asof_date.max().date()} | "
          f"{va.asof_date.min().date()}..{va.asof_date.max().date()} | {te.asof_date.min().date()}..{te.asof_date.max().date()})")

    candidates, val_table = {}, {}
    for algo in ALGOS:
        pipe, params = fit_candidate(algo, tr[cols], tr["target_log"].to_numpy(float), numeric, categorical, cfg)
        pv = pipe.predict(va[cols])
        m = evaluate.reg_metrics(va["target_log"], pv)
        candidates[algo] = (pipe, params, pv)
        val_table[algo] = {**m, "params": params}
        print(f"[{variant}] {algo:>4}: val log-RMSE {m['log_rmse']:.4f}  MdAPE {m['median_abs_pct_error']:.1%}  R2(log) {m['log_r2']:.3f}")
    best = min(ALGOS, key=lambda a: val_table[a]["log_rmse"])
    pipe, params, pv = candidates[best]
    val_base = evaluate.reg_metrics(va["target_log"], baseline_predict(variant, tr, va))

    cal = intervals.calibrate(pv, va["target_log"].to_numpy(float), cfg["interval"]["alpha"], cfg["interval"]["mondrian_bins"], cfg["interval"]["min_bin_size"])

    # ---- test: scored once
    pt = pipe.predict(te[cols])
    test = evaluate.reg_metrics(te["target_log"], pt)
    base_test = evaluate.reg_metrics(te["target_log"], baseline_predict(variant, tr, te))
    seen = set(tr["player_id"]) | set(va["player_id"])
    unseen = ~te["player_id"].isin(seen).to_numpy()
    test_unseen = evaluate.reg_metrics(te["target_log"][unseen], pt[unseen]) if unseen.sum() >= 25 else None
    cov = intervals.coverage(te["target_log"].to_numpy(float), pt, cal)
    lo, hi = intervals.interval_eur(pt, cal)
    brackets = evaluate.bracket_labels(te["target_value_eur"])
    cov_by_bracket = {
        str(b): float(np.mean((te["target_value_eur"].to_numpy()[brackets == b] >= lo[brackets == b]) & (te["target_value_eur"].to_numpy()[brackets == b] <= hi[brackets == b])))
        for b in brackets.unique() if (brackets == b).sum() >= 25
    }

    # ---- explanation (global importance on a test sample)
    explainer = Explainer(pipe, best, numeric, categorical, background=tr[cols].sample(min(200, len(tr)), random_state=cfg["seed"]))
    sample = te[cols].sample(min(cfg["shap"]["global_sample"], len(te)), random_state=cfg["seed"])
    contrib, _ = explainer.contributions(sample)
    importance = contrib.abs().mean().sort_values(ascending=False)
    importance = {k: float(v) for k, v in importance.head(15).items()}

    labels = sorted(set(frames["players"].loc[frames["players"]["player_id"].isin(rows["player_id"]), "data_label"]))
    version = f"{variant}-{best}-{datetime.now(UTC):%Y%m%d-%H%M%S}"
    out_dir = art_root / version
    out_dir.mkdir(parents=True, exist_ok=True)
    plot_files = evaluate.plots(te["target_log"], pt, f"Model {variant} ({best})", out_dir, "test")

    metrics = {
        "version": version, "variant": variant, "algo": best, "trained_at": datetime.now(UTC).isoformat(),
        "trained_on_labels": labels, "trained_on_demo_data": "DEMO" in labels,
        "data_cutoff": str(rows["asof_date"].max().date()),
        "rows": {"train": len(tr), "validation": len(va), "test": len(te), "test_unseen_players": int(unseen.sum())},
        "periods": {
            "train": [str(tr.asof_date.min().date()), str(sp.train_end.date())],
            "validation": [str(va.asof_date.min().date()), str(sp.val_end.date())],
            "test": [str(te.asof_date.min().date()), str(te.asof_date.max().date())],
        },
        "candidates_validation": val_table, "selected_on": "validation log-RMSE",
        "validation_baseline": val_base, "test": test, "test_baseline": base_test,
        "baseline_description": "last recorded valuation at least 180 days earlier (persistence)" if variant == "H" else "median valuation of the same position group and age band in the training period",
        "test_unseen_players": test_unseen,
        "interval": {"level": 1 - cfg["interval"]["alpha"], "method": "split conformal on validation residuals (log scale)", "mode": cal["mode"], "calibration_n": cal["n"],
                     "test_coverage": cov, "test_coverage_by_value_bracket": cov_by_bracket,
                     "median_relative_width": float(np.median((hi - lo) / np.maximum(np.expm1(pt), 1)))},
        "breakdown_test": {
            "by_value_bracket": evaluate.breakdown(te["target_log"], pt, brackets),
            "by_position_group": evaluate.breakdown(te["target_log"], pt, te["position_group"]),
            "by_league": evaluate.breakdown(te["target_log"], pt, te["league"]),
        },
        "shap_global_importance": importance,
        "league_fallback_rate": float(rows["meta_league_fallback"].mean()),
        "features": {"numeric": numeric, "categorical": categorical},
        "plots": plot_files,
        "libraries": {"python": sys.version.split()[0], "scikit-learn": sklearn.__version__, "xgboost": xgboost.__version__, "pandas": pd.__version__, "numpy": np.__version__},
        "limitations": [
            "Estimates reproduce patterns in the training data; they are not verified market values.",
            "Contract length, injuries, transfer-market context and wages are not model inputs.",
            "The model is fitted on valuations up to the end of the training period only.",
        ],
    }
    if metrics["trained_on_demo_data"]:
        metrics["limitations"].insert(0, "TRAINED ON SYNTHETIC DEMO DATA: these metrics say nothing about accuracy on real players.")
    joblib.dump({"pipeline": pipe, "variant": variant, "algo": best, "version": version, "numeric": numeric, "categorical": categorical, "calibration": cal, "lag_days": cfg["features"]["lag_days"], "min_minutes": cfg["features"]["min_minutes_for_rate"], "top_k": cfg["shap"]["top_k"], "background": tr[cols].sample(min(200, len(tr)), random_state=cfg["seed"])}, out_dir / "model.joblib", compress=3)
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str))
    (out_dir / "feature_schema.json").write_text(json.dumps(metrics["features"], indent=2))
    print(f"[{variant}] selected {best}. TEST: MdAPE {test['median_abs_pct_error']:.1%} (baseline {base_test['median_abs_pct_error']:.1%}), "
          f"log-RMSE {test['log_rmse']:.3f} (baseline {base_test['log_rmse']:.3f}), 80% interval coverage {cov:.1%}")
    return metrics


def register(metrics: dict) -> None:
    """Record the model and make it the single active model of its variant (a partial unique index enforces 'one active')."""
    from sqlalchemy import update

    from app.database import SessionLocal
    from app.models.ml import ModelRegistry

    with SessionLocal() as db, db.begin():
        db.execute(update(ModelRegistry).where(ModelRegistry.variant == metrics["variant"], ModelRegistry.is_active.is_(True)).values(is_active=False))
        db.add(ModelRegistry(
            version=metrics["version"], algo=metrics["algo"], variant=metrics["variant"], metrics=json.loads(json.dumps(metrics, default=str)),
            feature_list=metrics["features"]["numeric"] + metrics["features"]["categorical"],
            data_cutoff=datetime.fromisoformat(metrics["data_cutoff"]).date(), is_active=True,
        ))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", nargs="+", default=["H", "S"], choices=["H", "S"])
    ap.add_argument("--config", type=Path)
    ap.add_argument("--artifacts", type=Path, default=ROOT / "artifacts")
    ap.add_argument("--no-register", action="store_true", help="train and save artifacts without touching the database registry")
    a = ap.parse_args(argv)
    from ml.db import load_frames

    cfg = load_config(a.config)
    frames = load_frames()
    for v in a.variants:
        m = run_variant(v, frames, cfg, a.artifacts)
        if not m:
            continue
        if not a.no_register:
            register(m)
            print(f"[{v}] registered {m['version']} as active")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
