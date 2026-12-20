# Importing your own data

Football IQ imports four UTF-8 CSV files. Templates (headers only) are in `data/templates/`.
Nothing is invented or filled in: an unknown value stays **NULL**, never zero.

| File | Required columns | Optional columns |
|---|---|---|
| `clubs.csv` | `club_name, league_name, league_country` | `source_club_id` |
| `players.csv` | `source_player_id, name, date_of_birth, nationality, position, club_name, league_name, league_country` | `position_group, foot, height_cm, contract_expires, image_url` |
| `valuations.csv` | `source_player_id, valuation_date, value_eur` | `club_name` |
| `statistics.csv` | `source_player_id, season, club_name, competition, appearances, minutes, goals, assists` | `xg, xa, key_passes, pass_pct, tackles, interceptions` |

Formats: dates `YYYY-MM-DD` only (no `01/02/2000`); season `2024/25`; values in whole euros; blank, `NA`, `N/A`, `-`, `?`, `null`, `unknown` mean "unknown".
Positions are mapped to GK / DEF / MID / FWD (e.g. `Centre-Back`, `Central Midfield`, `Centre-Forward`); an unrecognised position rejects the row.

## What is rejected (with the reason recorded)
Missing required value · non-ISO or future dates · birth date implying age outside 15–50 · valuation dated before the player was 14 or in the future · value ≤ 0 or > €500m (almost always a unit error) · negative counts · minutes > 6000, appearances > 80, minutes/appearance > 120 · `pass_pct` outside 0–100 · duplicate `source_player_id` in a file (first kept) · same name + date of birth as another player (possible duplicate, also checked against other sources) · conflicting duplicate valuation/statistic rows (identical duplicates are collapsed).
Rows with an implausible height or invalid contract date are **kept** with that one field dropped, and counted as a warning.
`image_url` is ignored unless the source is explicitly marked as image-licensed.
Valuations and statistics must belong to a player of the same source (import `players.csv` first or together).

## Running an import
Always dry-run first: it validates everything and rolls back.

```bash
# CLI (from backend/, venv active)
python -m scripts.ingest canonical --dir ../my_csvs --source "My dataset" --label HISTORICAL_DATASET --license "CC0-1.0" --dry-run
python -m scripts.ingest canonical --dir ../my_csvs --source "My dataset" --label HISTORICAL_DATASET --license "CC0-1.0"
```
API (admin only): `POST /admin/ingest` (multipart: `source_name, label, dry_run, clubs, players, valuations, statistics`), `GET /admin/ingest/runs`, `GET /admin/ingest/runs/{id}`, `GET /admin/ingest/runs/{id}/rejects.csv`.
Labels allowed for imports: `HISTORICAL_DATASET`, `VERIFIED_API`. `DEMO` is created only by the seed script; `AI_ESTIMATE` only by models.
Re-importing the same files is idempotent (rows are upserted on source ids). Nothing is ever deleted by an import.

## Transfermarkt / Kaggle dataset
You must download it yourself and check its licence and Transfermarkt's terms. Then:
```bash
python -m scripts.ingest transfermarkt --raw ~/Downloads/transfermarkt --workdir /tmp/tm --source "Transfermarkt (Kaggle)" --label HISTORICAL_DATASET --dry-run
```
**The converter (`app/ingestion/transfermarkt.py`) was written from memory of the public schema and has NOT been run against the real files.** If a column differs it stops and names it; fix `COLUMN_MAP`. That dataset has no xG, so expect model variant S to use goals and assists only. It also reports valuations, not transfer fees.
