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

## Transfermarkt-style export (`scripts.ingest tm-export`)
For a `players.csv` + `transfers.csv` pair (columns as in the dcaribou/Kaggle "transfers" layout) run:

    python -m scripts.ingest tm-export --players players.csv --transfers transfers.csv --workdir /tmp/tm \
        --source "Transfermarkt export" --label HISTORICAL_DATASET --current-value-date YYYY-MM-DD [--dry-run]

What it does, and what it assumes:
* Valuation history = the `market_value_in_eur` recorded on each transfer row (date = transfer date, no club), plus each player's current
  `market_value_in_eur` dated `--current-value-date` (use the date the file was exported). Future-dated transfer rows are dropped.
* Players without a birth date, a current club or a usable position are skipped and counted. Transfer fees are not imported. Images are never imported.
* The league code to name/country map (`tm_export.LEAGUES`) was written from memory and must be verified. Codes it does not know (C1, KR1, RSK1,
  SER1, TS1 in the sample) keep the raw code as the league name and country `Unmapped`.
* There are no match statistics in this layout: statistics-based features stay empty (NULL, never zero).


## Profile data files

Templates are in `data/templates/`.

- **players.csv** optional columns: `full_name`, `nickname`, `shirt_number` (1 to 99; an invalid one is dropped with a warning), `image_url` (only imported with `--images-licensed`).
- **statistics.csv** optional columns: `yellow_cards`, `red_cards`, `clean_sheets`, `rating` (0 to 10), `is_international`. Rows for clubs not in the clubs table are kept by club name.
- **transfers.csv**: `source_player_id`, `transfer_date`, `from_club_name`, `to_club_name`, `fee_eur` (blank when unknown; zero is not stored), `type`. Moves dated in the future are dropped.
- **achievements.csv**: `source_player_id`, `category`, `title`, `as_of`, `season`, `team`, `count`, `detail`, `reference_url`. `as_of` (the date you checked the source) is required; rows without it are rejected. Categories: `league_title`, `champions_league`, `domestic_cup`, `international_trophy`, `individual_award`, `golden_boot`, `ballon_dor`, `player_of_the_season`, `national_team`, `record`.

`tm-export` also accepts `--appearances` and `--valuations` (Transfermarkt-style appearances and player_valuations files). Its league and competition code names were written from memory and should be checked against your files.


## Player images (off by default)

Photos are controlled in two independent places, and both must agree before a photo is shown:

1. **Import**: `image_url` is only stored when the import is run with `--images-licensed` (or the admin upload's `images_licensed` box). Without it the column stays empty.
2. **Serving**: the API returns `imageUrl` only when the server setting `PLAYER_IMAGES_ENABLED=true`. By default it is `false`, so even URLs already in the database are never sent to the browser.

With either switch off, every screen shows the neutral silhouette placeholder (with initials). Nothing else changes.

To enable photos later: confirm you hold the licence or permission for the image source, import with `--images-licensed`, then set `PLAYER_IMAGES_ENABLED=true` and restart. Photos are hotlinked from the stored URL, not copied.

## League and competition code validation

Transfermarkt-style files name leagues by code (`GB1`, `TS1`, ...). The built-in code table was written from memory and is **unverified**.

```
python -m scripts.ingest validate-codes --players players.csv [--codes-file my_codes.csv] [--report report.json]
```

Each code is reported as:

- `confirmed`: listed in your own `--codes-file` (columns `code,name,country,kind,verified_by`; `verified_by` is required).
- `data_consistent`: the league's country is the most common nationality among its players. A sanity check, not proof.
- `conflict`: it is not. Check the code.
- `unmapped`: no name known. A hint shows the most common nationality; no name is guessed.
- `no_code`: the player row has no league code.

`tm-export --strict-codes` refuses to convert while any league code is unmapped. Without it, unmapped codes import as league "Unmapped" and are counted in the conversion summary. On the uploaded players file, five codes are unmapped (`SER1`, `TS1`, `RSK1`, `C1`, `KR1`; about 3,400 players), with most common nationalities Serbia, Czech Republic, South Korea, Switzerland and Croatia. Their league names still need your confirmation.
