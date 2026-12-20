"""Write AI_ESTIMATE predictions for every listed player as of a date, using the ACTIVE registered models.

    PYTHONPATH=backend python -m ml.batch_predict [--as-of 2026-12-14]

Model H needs a recorded valuation at least 180 days before the as-of date, so the player's current valuation is never
an input to its own estimate; players without such a history get only the stats-only model S. Existing predictions of
the same model version are replaced, so re-running is safe.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sqlalchemy import delete, func, select

from app.database import SessionLocal
from app.models import MarketValuation, Player
from app.models.ml import ModelRegistry, Prediction
from ml import intervals
from ml.db import load_frames
from ml.explain import Explainer
from ml.features import build_features

ART = Path(__file__).resolve().parent / "artifacts"


def predict_variant(bundle: dict, frames: dict, asof: pd.DataFrame) -> pd.DataFrame:
    feats = build_features(frames, asof, bundle["variant"], lag_days=tuple(bundle["lag_days"]), min_minutes=bundle["min_minutes"])
    if bundle["variant"] == "H":
        feats = feats[feats["log_lag1"].notna()]
    cols = bundle["numeric"] + bundle["categorical"]
    return feats.reset_index(drop=True), cols


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--as-of", type=pd.Timestamp)
    a = ap.parse_args(argv)
    frames = load_frames()
    as_of = a.as_of or frames["valuations"]["valuation_date"].max()
    listed = frames["valuations"]["player_id"].unique()
    asof = pd.DataFrame({"player_id": listed, "asof_date": as_of})
    total = 0
    with SessionLocal() as db:
        models = db.scalars(select(ModelRegistry).where(ModelRegistry.is_active.is_(True))).all()
        if not models:
            raise SystemExit("No active model. Run `python -m ml.train` first.")
        for m in models:
            bundle = joblib.load(ART / m.version / "model.joblib")  # local, self-produced artifact only: never load untrusted joblib files
            feats, cols = predict_variant(bundle, frames, asof)
            if feats.empty:
                print(f"{m.version}: no eligible players"); continue
            pred = bundle["pipeline"].predict(feats[cols])
            lo, hi = intervals.interval_eur(pred, bundle["calibration"])
            est = np.expm1(pred)
            ex = Explainer(bundle["pipeline"], bundle["algo"], bundle["numeric"], bundle["categorical"], background=bundle["background"])
            contrib, _ = ex.contributions(feats[cols])
            db.execute(delete(Prediction).where(Prediction.model_version == m.version))
            rows = []
            for i, row in feats.iterrows():
                snap = {c: (None if (isinstance(row[c], float) and np.isnan(row[c])) else (row[c] if isinstance(row[c], str) else float(row[c]))) for c in cols}
                snap["as_of"] = str(as_of.date())
                rows.append(Prediction(
                    player_id=int(row["player_id"]), model_version=m.version, predicted_value_eur=int(round(est[i])),
                    interval_low=int(min(round(lo[i]), round(est[i]))), interval_high=int(max(round(hi[i]), round(est[i]))),
                    top_factors=ex.top_factors(contrib.iloc[i], row[cols], bundle["top_k"]), feature_snapshot=json.loads(json.dumps(snap)),
                ))
            db.add_all(rows)
            db.commit()
            total += len(rows)
            print(f"{m.version}: {len(rows)} predictions as of {as_of.date()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
