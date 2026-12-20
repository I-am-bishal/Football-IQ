"""Split-conformal prediction intervals on the log scale.

Residuals come from a held-out calibration set (the validation period) the model was NOT fitted on. With n calibration
residuals, the ceil((n+1)(1-alpha))/n empirical quantile of |residual| gives intervals with >= 1-alpha coverage on
exchangeable data. Football valuations drift over time, so coverage on the later test period is checked, not assumed.
Optionally one quantile per predicted-value bin (Mondrian): errors in log space are not equally large for cheap and
expensive players.
"""

from __future__ import annotations

import math

import numpy as np


def _quantile(abs_res: np.ndarray, alpha: float) -> float:
    n = len(abs_res)
    k = math.ceil((n + 1) * (1 - alpha))
    s = np.sort(abs_res)
    return float(s[min(k, n) - 1])  # k > n means too few points for the nominal level: use the max (conservative as possible)


def calibrate(pred_log: np.ndarray, true_log: np.ndarray, alpha: float, bins: int = 3, min_bin: int = 100) -> dict:
    res = np.abs(np.asarray(true_log, float) - np.asarray(pred_log, float))
    cal = {"alpha": alpha, "n": int(len(res)), "global_q": _quantile(res, alpha), "edges": None, "bin_q": None, "mode": "global"}
    if bins > 1 and len(res) >= bins * min_bin:
        edges = np.quantile(pred_log, np.linspace(0, 1, bins + 1)[1:-1])
        idx = np.digitize(pred_log, edges)
        counts = [int((idx == b).sum()) for b in range(bins)]
        if min(counts) >= min_bin:
            cal.update(edges=[float(e) for e in edges], bin_q=[_quantile(res[idx == b], alpha) for b in range(bins)], bin_n=counts, mode="mondrian")
    return cal


def half_width(pred_log: np.ndarray, cal: dict) -> np.ndarray:
    pred_log = np.asarray(pred_log, float)
    if cal["mode"] == "mondrian":
        return np.asarray(cal["bin_q"])[np.digitize(pred_log, cal["edges"])]
    return np.full_like(pred_log, cal["global_q"])


def interval_eur(pred_log: np.ndarray, cal: dict) -> tuple[np.ndarray, np.ndarray]:
    hw = half_width(pred_log, cal)
    return np.maximum(np.expm1(pred_log - hw), 0.0), np.expm1(pred_log + hw)


def coverage(true_log: np.ndarray, pred_log: np.ndarray, cal: dict) -> float:
    hw = half_width(pred_log, cal)
    return float(np.mean(np.abs(np.asarray(true_log) - np.asarray(pred_log)) <= hw))
