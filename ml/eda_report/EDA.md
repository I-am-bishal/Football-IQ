# Exploratory data analysis

## Provenance

Players by data label: `{'DEMO': 720}`.

> **This database contains synthetic DEMO data.** Everything below describes the generator, not football.

## Size and coverage

* 720 players, 6,157 valuations (2022-12-01 to 2026-12-14), 3,480 player-season-competition rows.
* Valuations per player: median 9, min 2, max 9.
* Players with no valuation: 0. Players with no statistics: 0.
* Valuation dates: 83 distinct. Gaps between consecutive valuations of a player (days): median 183.

## Missing statistics (share unknown)

| column | unknown |
|---|---|
| xg | 20.5% |
| xa | 20.5% |
| interceptions | 20.5% |
| key_passes | 20.5% |
| tackles | 20.5% |
| pass_pct | 13.1% |
| appearances | 0.0% |
| minutes | 0.0% |
| goals | 0.0% |
| assists | 0.0% |

## Value distribution

![](value_distribution.png)

Median 2.30m, mean 5.36m, 99th percentile 42.2m. The mean far above the median is why the model works on the log scale and why EUR-scale R² is dominated by a few stars.

## Value by age and position

![](value_by_age.png)

| position | n | median €m |
|---|---|---|
| DEF | 2,060 | 2.00 |
| FWD | 1,811 | 3.10 |
| GK | 517 | 1.10 |
| MID | 1,769 | 2.40 |

## Value by league (at valuation)

| league | n | median €m |
|---|---|---|
| Premier League | 1,225.0 | 3.10 |
| La Liga | 1,210.0 | 2.90 |
| Serie A | 1,235.0 | 2.50 |
| Bundesliga | 1,244.0 | 1.70 |
| Ligue 1 | 1,243.0 | 1.70 |

## Correlation with log value (Pearson, pairwise complete)

| feature | r |
|---|---|
| key_passes_p90_l1 | 0.48 |
| xg_p90_l1 | 0.45 |
| pass_pct_l1 | 0.43 |
| minutes_l1 | 0.41 |
| goals_p90_l1 | 0.37 |
| assists_p90_l1 | 0.33 |
| age | 0.03 |

Correlation is descriptive only; it is not causal and is confounded by position, age and league.

## Temporal coverage

![](first_valuation_year.png)

Rows early in the history have no 180-day-old valuation, so variant H cannot use them; sparse early stats leave variant S features unknown.
