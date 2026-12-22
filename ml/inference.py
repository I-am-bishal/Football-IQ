"""Serve predictions from a saved model bundle. No database access: the caller supplies feature rows.

Only load bundles YOU trained: joblib files are pickles and can execute code when loaded.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml import intervals
from ml.explain import Explainer


class Predictor:
    def __init__(self, bundle: dict[str, Any]) -> None:
        self.bundle = bundle
        self.variant: str = bundle["variant"]
        self.version: str = bundle["version"]
        self.numeric: list[str] = bundle["numeric"]
        self.categorical: list[str] = bundle["categorical"]
        self.cols = self.numeric + self.categorical
        self.pipeline = bundle["pipeline"]
        self.calibration = bundle["calibration"]
        self.top_k: int = bundle["top_k"]
        self.explainer = Explainer(self.pipeline, bundle["algo"], self.numeric, self.categorical, background=bundle["background"])

    @classmethod
    def load(cls, version: str, artifacts_dir: Path) -> "Predictor":
        path = (artifacts_dir / version / "model.joblib").resolve()
        if artifacts_dir.resolve() not in path.parents:  # version comes from the registry, but never trust a path
            raise ValueError("model path escapes the artifacts directory")
        return cls(joblib.load(path))

    def frame(self, rows: list[dict[str, Any]]) -> pd.DataFrame:
        df = pd.DataFrame(rows)
        for c in self.numeric:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype(float) if c in df else np.nan
        for c in self.categorical:
            df[c] = df[c].where(df[c].notna(), "unknown").astype(str) if c in df else "unknown"
        return df[self.cols]

    def predict(self, rows: list[dict[str, Any]], explain: bool = True) -> list[dict[str, Any]]:
        X = self.frame(rows)
        pred = self.pipeline.predict(X)
        lo, hi = intervals.interval_eur(pred, self.calibration)
        est = np.expm1(pred)
        factors: list[list[dict]] = [[] for _ in rows]
        if explain:
            contrib, _ = self.explainer.contributions(X)
            factors = [self.explainer.top_factors(contrib.iloc[i], X.iloc[i], self.top_k) for i in range(len(rows))]
        out = []
        for i in range(len(rows)):
            e = int(round(est[i]))
            out.append({"estimate_eur": e, "low_eur": int(min(round(lo[i]), e)), "high_eur": int(max(round(hi[i]), e)), "factors": factors[i]})
        return out


def is_missing(v: Any) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))
