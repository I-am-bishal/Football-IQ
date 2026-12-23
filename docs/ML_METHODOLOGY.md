# Market-value model: methodology and evidence

> **Status: the models in this repository were trained on the synthetic DEMO dataset.** The numbers below prove the pipeline works and is leak-free; they say nothing about accuracy on real players. Retrain on real data with one command (see README) and these tables are regenerated in `ml/artifacts/<version>/metrics.json`.

## What is predicted
`log(1 + value_eur)` of a **recorded valuation** on a date D. Estimates are shown as `AI_ESTIMATE`, always apart from recorded valuations. The median estimate is `exp(prediction) − 1` (a median, not a mean).

## Two variants
* **H (with history):** may use a recorded valuation of the same player that is **at least 180 days older than D** (and one ≥ 360 days older). It can never see the value it predicts. Players without such history get no H estimate.
* **S (stats only):** age, position, league and performance only. Used where no history exists (and for discovery in Phase 5).

## Features (all point-in-time)
Age and age² at D · position group and sub-position · league (from the valuation's club, else the current club; the fallback share is recorded in metrics) · per-90 goals, assists, xG, xA, key passes, tackles, interceptions for the **last completed season** and a minutes-weighted two-season rate (a season is "completed" only if it ended strictly before D) · minutes, appearances, pass %, change in goals+assists per 90, an "advanced stats available" flag · H only: log of the lagged valuations, the lag's age, and the change between them. Rates need ≥ 270 minutes, otherwise they are unknown. Unknown values are never turned into zero.
**Deliberately excluded:** contract expiry (only the current date is stored, so using it for past rows would leak the future), wages, injuries, nationality.

## Protocol
1. One row per recorded valuation. Split **chronologically** by valuation date: 60% train < 20% validation < 20% test. No shuffling.
2. Linear regression, random forest and XGBoost; the latter two tuned with randomized search using `TimeSeriesSplit` **inside the training period**. Linear inputs are clipped to their training 1–99th percentile (see "Bug found").
3. The winner is chosen on **validation** log-RMSE. Candidates are never ranked on test.
4. 80% prediction intervals: split conformal on validation residuals (finite-sample corrected, one quantile per predicted-value tercile when each has ≥ 100 rows).
5. The test period is scored **once** for the chosen model and a naive baseline (H: the last recorded valuation; S: median of the same position group and age band).
6. The final model is fitted on the training period only so that calibration residuals are honest. A production refit on all data would need re-calibration.

## Automated leakage tests (`ml/tests/test_leakage.py`)
Season used ended before D · lag ≥ 180 / 360 days · target is not (and does not equal) a feature · variant S is identical with valuation history deleted · **future invariance**: deleting every record after a date leaves all earlier feature rows unchanged · serving features equal training features for the same player/date · splits are disjoint and ordered.

## Results on DEMO data (test period 2026-10-01 to 2026-12-14)
| | H (XGBoost) | H baseline: last value | S (XGBoost) | S baseline: position × age median |
|---|---|---|---|---|
| Test rows | 704 | 704 | 720 | 720 |
| Median absolute % error | 12.6% | 18.7% | 32.3% | 71.7% |
| log-RMSE | 0.200 | 0.283 | 0.548 | 1.321 |
| R² (log) | 0.976 | 0.952 | 0.818 | −0.054 |
| MAE (EUR) | €0.98m | €1.25m | €2.24m | €4.61m |
| 80% interval: share of recorded values inside | **65.2%** | | 78.5% | |

Validation log-RMSE: H lr 0.159 / rf 0.158 / **xgb 0.146**; S lr 0.734 / rf 0.627 / **xgb 0.554**.

## Honest reading of these numbers
* H beats "just repeat the last value" but its signal is mostly that last value (SHAP: the earlier valuation dominates). It refines persistence; it is not an independent valuation.
* H's 80% interval covered only 65% on the later test period: residuals drifted between validation and test. Conformal guarantees assume exchangeability; time series break it. The UI shows the measured coverage next to each interval.
* The demo test period is ~2.5 months, and nearly every test player also appears in training, so the "unseen players" evaluation is not meaningful here (H: 3 rows, S: 0). Real data should provide it.
* The most important S feature on demo data is pass completion, an artefact of how the synthetic data was generated. Do not read feature importances from demo data as football knowledge.
* EUR-scale R² is dominated by a few expensive players; the median % error and per-bracket tables in `metrics.json` are the more honest summaries.

## Bug found by this protocol
The first H linear regression scored 0.14 log-RMSE on validation but exploded on test (median error > 100,000%). Cause: "days since the earlier valuation" was almost constant in training (snapshots arrive every half-year), so a test row with 361 days had a z-score of 364 and the linear model extrapolated. Fix: clip linear inputs to the training range. Trees were unaffected. This is why test results are reported even when validation looks fine.

## Valuation gaps and scenarios (Phase 5)
* **Score** = ln(S-model estimate / recorded value). A row is flagged "outside" only if the recorded value lies beyond the model's 80% interval.
* **Known bias, visible in the product:** on DEMO data model S over-estimates low-value players (test median ratio 1.40 for < EUR 1m), so the
  raw ranking favours cheap players. The UI shows this caveat, generated from `metrics.json`; use the value and minutes filters. This is regression
  to the mean, not evidence of bargains.
* **Scenarios** re-run model S on the player's stored feature row with age +0..3 years and per-90 rates scaled by -20% / 0 / +20%. Ageing effects
  are learned across different players, not from individual careers, and age > 35 is extrapolation.

## Limits
Estimates are not verified values and not advice. No contract, injury, wage, transfer-market or tactical context. Explanations (SHAP) describe the model, not causes. Artifacts are Python pickles (`joblib`): load only files you trained yourself.

## Real-data run (Transfermarkt-style export, 2026-12-22)
Data: 46,320 players, 136,301 valuations (97k from transfer rows, 39k current values), no match statistics.
* Variant S was **not trained**: `min_stats_coverage` (25%) guard, 0% of rows had last-season stats. Valuation gaps, scenarios and the custom lab are therefore unavailable and say so.
* Variant H, chronological split with the final snapshot date (2026-12-22, ~40% of rows on one day) as the test set (`splits.py` mass-point rule): XGBoost selected on validation.
  Test (17,618 rows): log-RMSE 0.773 vs 0.932 for persistence; median abs % error 39.1% vs 33.3% for persistence (the model is worse on the median error, better on log-RMSE and large errors); 80% interval coverage 76.1% (target 80%).
* About 81% of snapshot rows use the club's *current* league as a fallback (transfer-date valuations carry no club). Treat league effects as approximate.
* Transfer-date values are sparse in time, so "12-month change" and lags are coarser than with a full valuation history.
