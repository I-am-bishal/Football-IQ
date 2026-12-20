"""Regression metrics (log and EUR scale), breakdowns and plots."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BRACKETS = [(0, 1e6, "< €1m"), (1e6, 5e6, "€1–5m"), (5e6, 20e6, "€5–20m"), (20e6, 50e6, "€20–50m"), (50e6, float("inf"), "€50m+")]


def reg_metrics(true_log, pred_log) -> dict:
    t, p = np.asarray(true_log, float), np.asarray(pred_log, float)
    te, pe = np.expm1(t), np.expm1(p)
    err = p - t

    def r2(y, yhat):
        d = np.sum((y - y.mean()) ** 2)
        return float(1 - np.sum((y - yhat) ** 2) / d) if d > 0 else float("nan")

    return {
        "n": int(len(t)),
        "log_mae": float(np.mean(np.abs(err))), "log_rmse": float(np.sqrt(np.mean(err**2))), "log_r2": r2(t, p),
        "eur_mae": float(np.mean(np.abs(te - pe))), "eur_rmse": float(np.sqrt(np.mean((te - pe) ** 2))), "eur_r2": r2(te, pe),
        "median_abs_pct_error": float(np.median(np.abs(pe - te) / te)),   # robust headline: "typically off by X%"
        "median_ratio_pred_to_actual": float(np.median(pe / te)),          # <1 means systematic under-estimation
    }


def breakdown(true_log, pred_log, groups: pd.Series, min_n: int = 25) -> list[dict]:
    out = []
    t, p = np.asarray(true_log, float), np.asarray(pred_log, float)
    g = np.asarray(groups)
    for name in pd.unique(g):
        m = g == name
        if m.sum() >= min_n:
            r = reg_metrics(t[m], p[m])
            out.append({"group": str(name), "n": r["n"], "eur_mae": r["eur_mae"], "median_abs_pct_error": r["median_abs_pct_error"], "median_ratio_pred_to_actual": r["median_ratio_pred_to_actual"], "log_rmse": r["log_rmse"]})
    return sorted(out, key=lambda x: -x["n"])


def bracket_labels(true_eur) -> pd.Series:
    v = np.asarray(true_eur, float)
    lab = np.empty(len(v), dtype=object)
    for lo, hi, name in BRACKETS:
        lab[(v >= lo) & (v < hi)] = name
    return pd.Series(lab)


def plots(true_log, pred_log, title: str, out_dir: Path, tag: str) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    t, p = np.asarray(true_log, float), np.asarray(pred_log, float)
    files = []
    ink, accent = "#1f2937", "#0f766e"

    fig, ax = plt.subplots(figsize=(5.6, 5.2), dpi=130)
    ax.scatter(np.expm1(t) / 1e6, np.expm1(p) / 1e6, s=6, alpha=0.35, color=accent, linewidths=0)
    lim = [max(0.05, min(np.expm1(t).min(), np.expm1(p).min()) / 1e6), max(np.expm1(t).max(), np.expm1(p).max()) / 1e6 * 1.1]
    ax.plot(lim, lim, color=ink, lw=1, ls="--", label="perfect")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("Recorded valuation (€m, log scale)"); ax.set_ylabel("Model estimate (€m, log scale)")
    ax.set_title(f"{title}: actual vs predicted ({tag})", fontsize=10); ax.legend(frameon=False)
    fig.tight_layout(); f = out_dir / f"actual_vs_predicted_{tag}.png"; fig.savefig(f); plt.close(fig); files.append(f.name)

    fig, ax = plt.subplots(figsize=(5.6, 3.6), dpi=130)
    ax.hist(p - t, bins=50, color=accent, alpha=0.85)
    ax.axvline(0, color=ink, lw=1)
    ax.set_xlabel("log(estimate) − log(recorded)  (0.1 ≈ 10% too high)"); ax.set_ylabel("Rows")
    ax.set_title(f"{title}: residuals ({tag})", fontsize=10)
    fig.tight_layout(); f = out_dir / f"residuals_{tag}.png"; fig.savefig(f); plt.close(fig); files.append(f.name)
    return files
