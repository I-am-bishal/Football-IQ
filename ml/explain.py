"""SHAP explanations, aggregated back to the ORIGINAL features (one-hot columns and missing-indicators are summed in).

Contributions are in log-value units, so exp(contribution) is a multiplicative effect on the estimate:
+0.18 -> "raises the estimate by about 20%". SHAP describes what drives the MODEL, not what drives real-world
transfer value; it is an explanation of the model, not causal evidence.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
import shap

LABELS = {
    "age": "Age", "age_sq": "Age (curvature)", "position_group": "Position group", "sub_position": "Position", "league": "League",
    "minutes_l1": "Minutes last season", "minutes_l2": "Minutes two seasons ago", "apps_l1": "Appearances last season",
    "pass_pct_l1": "Pass completion last season", "ga_p90_improvement": "Change in goals+assists per 90",
    "has_advanced_l1": "Advanced stats available", "log_lag1": "Earlier recorded valuation", "lag1_age_days": "Age of that valuation",
    "log_lag2": "Valuation a year before that", "lag_log_change": "Recent valuation trend",
}
for _s, _n in [("goals", "Goals"), ("assists", "Assists"), ("xg", "xG"), ("xa", "xA"), ("key_passes", "Key passes"), ("tackles", "Tackles"), ("interceptions", "Interceptions")]:
    LABELS[f"{_s}_p90_l1"] = f"{_n} per 90, last season"
    LABELS[f"{_s}_p90_l12"] = f"{_n} per 90, last two seasons"


def original_feature(name: str, numeric: list[str], categorical: list[str]) -> str:
    n = name.split("__", 1)[1] if "__" in name else name
    if n.startswith("missingindicator_"):
        return n[len("missingindicator_"):]
    for c in sorted(categorical, key=len, reverse=True):
        if n.startswith(c + "_"):
            return c
    return n


class Explainer:
    def __init__(self, pipeline: Any, algo: str, numeric: list[str], categorical: list[str], background: pd.DataFrame | None = None) -> None:
        self.pre, self.model = pipeline.named_steps["pre"], pipeline.named_steps["model"]
        self.numeric, self.categorical = numeric, categorical
        self.columns = [numeric, categorical]
        names = list(self.pre.get_feature_names_out())
        self.groups = [original_feature(n, numeric, categorical) for n in names]
        if algo in ("rf", "xgb"):
            self.explainer = shap.TreeExplainer(self.model)
        else:
            if background is None:
                raise ValueError("linear explainer needs a background sample")
            self.explainer = shap.LinearExplainer(self.model, self.pre.transform(background[numeric + categorical]))

    def contributions(self, X: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
        Xt = self.pre.transform(X[self.numeric + self.categorical])
        sv = np.asarray(self.explainer.shap_values(Xt))
        base = float(np.ravel(self.explainer.expected_value)[0])
        df = pd.DataFrame(sv, columns=self.groups).T.groupby(level=0).sum().T
        return df, np.full(len(X), base)

    def top_factors(self, contrib_row: pd.Series, x_row: pd.Series, k: int) -> list[dict]:
        factors = []
        for feat in contrib_row.abs().sort_values(ascending=False).index[:k]:
            c = float(contrib_row[feat])
            raw = x_row.get(feat)
            known = not (isinstance(raw, float) and math.isnan(raw))
            value: Any = None if not known else (raw if isinstance(raw, str) else round(float(raw), 3))
            if known and feat in ("log_lag1", "log_lag2"):
                value = int(round(math.expm1(float(raw))))  # show euros, not the model's log scale
            factors.append({
                "feature": feat, "label": LABELS.get(feat, feat), "value": value, "known": known,
                "effect": round(math.exp(c), 4), "direction": "up" if c > 0 else "down" if c < 0 else "neutral",
            })
        return factors
