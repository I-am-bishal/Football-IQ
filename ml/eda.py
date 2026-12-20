"""Exploratory data analysis: a markdown report plus figures, computed from the database. Nothing here is hard-coded.

    PYTHONPATH=backend python -m ml.eda [--out ml/eda_report]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ml.db import load_frames  # noqa: E402
from ml.features import training_rows  # noqa: E402

INK, ACCENT = "#1f2937", "#0f766e"


def _save(fig, out: Path, name: str) -> str:
    fig.tight_layout()
    fig.savefig(out / name, dpi=130)
    plt.close(fig)
    return name


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "eda_report")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    fr = load_frames()
    pl, v, st = fr["players"], fr["valuations"], fr["stats"]
    rows = training_rows(fr, "S")
    L: list[str] = ["# Exploratory data analysis", ""]

    labels = pl["data_label"].value_counts().to_dict()
    L += ["## Provenance", "", f"Players by data label: `{labels}`.", ""]
    if "DEMO" in labels:
        L += ["> **This database contains synthetic DEMO data.** Everything below describes the generator, not football.", ""]

    L += ["## Size and coverage", "",
          f"* {len(pl):,} players, {len(v):,} valuations ({v['valuation_date'].min().date()} to {v['valuation_date'].max().date()}), {len(st):,} player-season-competition rows.",
          f"* Valuations per player: median {v.groupby('player_id').size().median():.0f}, min {v.groupby('player_id').size().min()}, max {v.groupby('player_id').size().max()}.",
          f"* Players with no valuation: {len(set(pl.player_id) - set(v.player_id))}. Players with no statistics: {len(set(pl.player_id) - set(st.player_id))}.",
          f"* Valuation dates: {v['valuation_date'].nunique()} distinct. Gaps between consecutive valuations of a player (days): median {v.sort_values('valuation_date').groupby('player_id')['valuation_date'].diff().dt.days.median():.0f}.", ""]

    miss = st.drop(columns=["player_id", "season_start_year"]).isna().mean().sort_values(ascending=False)
    L += ["## Missing statistics (share unknown)", "", "| column | unknown |", "|---|---|"] + [f"| {c} | {x:.1%} |" for c, x in miss.items()] + [""]

    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
    ax[0].hist(v["value_eur"] / 1e6, bins=60, color=ACCENT); ax[0].set_xlabel("Valuation (€m)"); ax[0].set_title("Raw: heavily right-skewed", fontsize=10)
    ax[1].hist(np.log1p(v["value_eur"]), bins=60, color=ACCENT); ax[1].set_xlabel("log(1 + €)"); ax[1].set_title("Log scale: the modelling target", fontsize=10)
    L += ["## Value distribution", "", f"![]({_save(fig, a.out, 'value_distribution.png')})", "",
          f"Median {v['value_eur'].median()/1e6:.2f}m, mean {v['value_eur'].mean()/1e6:.2f}m, 99th percentile {v['value_eur'].quantile(.99)/1e6:.1f}m. The mean far above the median is why the model works on the log scale and why EUR-scale R² is dominated by a few stars.", ""]

    j = v.merge(pl[["player_id", "dob", "position_group"]], on="player_id")
    j["age"] = (j["valuation_date"] - j["dob"]).dt.days / 365.25
    j["age_band"] = pd.cut(j["age"], [14, 20, 23, 26, 29, 32, 50])
    byage = j.groupby("age_band", observed=True)["value_eur"].agg(["count", "median"])
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    ax.bar([str(i) for i in byage.index], byage["median"] / 1e6, color=ACCENT); ax.set_ylabel("Median value (€m)"); ax.set_xlabel("Age at valuation")
    L += ["## Value by age and position", "", f"![]({_save(fig, a.out, 'value_by_age.png')})", "", "| position | n | median €m |", "|---|---|---|"]
    L += [f"| {g} | {len(d):,} | {d['value_eur'].median()/1e6:.2f} |" for g, d in j.groupby("position_group")] + [""]

    lg = rows.groupby("league")["target_value_eur"].agg(["count", "median"]).sort_values("median", ascending=False)
    L += ["## Value by league (at valuation)", "", "| league | n | median €m |", "|---|---|---|"] + [f"| {i} | {r['count']:,} | {r['median']/1e6:.2f} |" for i, r in lg.iterrows()] + [""]

    num = [c for c in ["age", "minutes_l1", "goals_p90_l1", "assists_p90_l1", "xg_p90_l1", "key_passes_p90_l1", "pass_pct_l1"] if c in rows]
    corr = rows[num + ["target_log"]].corr(numeric_only=True)["target_log"].drop("target_log").sort_values(key=abs, ascending=False)
    L += ["## Correlation with log value (Pearson, pairwise complete)", "", "| feature | r |", "|---|---|"] + [f"| {k} | {x:.2f} |" for k, x in corr.items()] + ["",
          "Correlation is descriptive only; it is not causal and is confounded by position, age and league.", ""]

    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    first = j.sort_values("valuation_date").groupby("player_id").first()
    ax.hist((first["valuation_date"].dt.year), bins=range(int(first["valuation_date"].dt.year.min()), int(first["valuation_date"].dt.year.max()) + 2), color=ACCENT)
    ax.set_xlabel("Year of first recorded valuation"); ax.set_ylabel("Players")
    L += ["## Temporal coverage", "", f"![]({_save(fig, a.out, 'first_valuation_year.png')})", "",
          "Rows early in the history have no 180-day-old valuation, so variant H cannot use them; sparse early stats leave variant S features unknown.", ""]

    rep = a.out / "EDA.md"
    rep.write_text("\n".join(L))
    print(f"wrote {rep}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
