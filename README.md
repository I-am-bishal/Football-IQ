# Football IQ

AI-powered football player valuation, performance analytics and talent scouting platform.

**Status: Phase 5 of 6 complete (valuation gaps, what-if scenarios, assistant, PDF reports).** Testing hardening,
deployment and final docs arrive in Phase 6. The shipped demo dataset is synthetic; a real Transfermarkt-style export (players + transfer-date market values, no match stats) can be imported with `scripts.ingest tm-export` (see `docs/DATA_FORMAT.md`).

## What works today

**Frontend** (React, TypeScript, Vite, Tailwind): dashboard, player search (table or photo cards), player profile (photo hero, career timeline, performance dashboard, trophy cabinet), comparison center with career comparison.

**Backend** (FastAPI, SQLAlchemy 2, PostgreSQL, Alembic): 47 endpoints, interactive docs at `/docs`.

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register` `login` `refresh` `logout` `change-password`, `GET/PATCH /auth/me` |
| Catalogue | `GET /players` `/players/{id}` `/players/{id}/stats` `/players/{id}/valuations` `/filters/options` `/dashboard/summary` `/compare` `/meta` `/models` `/players/{id}/prediction` |
| Insights | `GET /discovery/valuation-gaps`, `GET /players/{id}/scenarios`, `POST /predict/custom`, `POST /assistant/query`, `GET /players/{id}/report.pdf` |
| My workspace | favourites, watchlists (+ items), saved comparisons, all private per user |
| Admin | `GET /admin/users`, `PATCH /admin/users/{id}` (role, active) |
| Data import (admin) | `POST /admin/ingest` (dry-run by default), `GET /admin/ingest/runs[/{id}[/rejects.csv]]`; see `docs/DATA_FORMAT.md` |

Roles: `admin`, `analyst`, `user`. Self-registration always creates `user`; admins are created with
`scripts/create_admin.py` or promoted by an admin. Analyst-only features (scouting reports) land in Phase 5.

## Data honesty (the rules the code enforces)

- Every row carries a provenance label (`DEMO`, `HISTORICAL_DATASET`, `VERIFIED_API`, `AI_ESTIMATE`).
- The UI's demo banner follows the **data** (`GET /meta`), not a config flag: demo rows anywhere on screen force it.
- The shipped dataset is **synthetic**: 720 fictional players, 30 fictional clubs. Nothing describes a real person.
- Unknown statistics are `null` / `N/A`, never zero. A season total is only reported if every contributing row has it.
- Valuations here are *recorded* values. Model estimates will be stored separately and always labelled `AI_ESTIMATE`.
- Percentiles use the player's own position group and 900+ minute peers (min. 10 peers), per-90 rates, one shared season.

## Run it locally

Requirements: Node 20.19+, Python 3.12+, PostgreSQL 16 (or `docker compose up -d db`).

```bash
# 1. Backend
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env              # set SECRET_KEY; DATABASE_URL defaults to the local dev database
alembic upgrade head              # create the schema
python -m scripts.seed_demo       # load the synthetic DEMO dataset
uvicorn app.main:app --reload     # http://localhost:8000/docs

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev                       # demo mode, no backend needed: http://localhost:5173
# against the real API instead:
VITE_API_MODE=live VITE_API_URL=http://localhost:8000 npm run dev

# 3. Optional: an admin account
ADMIN_PASSWORD='choose-a-password' python -m scripts.create_admin --email you@example.com --name "You"
```

Tests (use a separate `footballiq_test` database; the harness refuses to run against any database not named `*_test`):

```bash
createdb footballiq_test          # first time only; owner must be the app role
cd backend && pytest              # 160 backend tests + 21 ML tests
cd frontend && npm run build      # typecheck + production build
```

## Data import and ML (Phase 4)

```bash
# Import your own CSVs (see docs/DATA_FORMAT.md). Dry-run first.
cd backend && python -m scripts.ingest canonical --dir ../my_csvs --source "My dataset" --label HISTORICAL_DATASET --dry-run

# Train, register and predict (from the repo root; installs pandas, scikit-learn, xgboost, shap)
pip install -r ml/requirements.txt
export PYTHONPATH=backend DATABASE_URL=... SECRET_KEY=...
python -m ml.eda                       # data profile + figures -> ml/eda_report/EDA.md
python -m ml.train --variants H S      # compares LR / RF / XGBoost chronologically, writes ml/artifacts/<version>/, registers active models
python -m ml.batch_predict             # writes AI_ESTIMATE rows for every listed player
python -m pytest ml/tests              # leakage + model tests (no database needed)
```
Methodology, results and caveats: `docs/ML_METHODOLOGY.md`. Training refuses to run on fewer than 300 snapshot rows.
Model files are pickles: load only ones you trained yourself.

## Valuation gaps, scenarios, assistant, reports (Phase 5)

* **Valuation gaps** (`/discover`): ranks players by ln(stats-only estimate / recorded value). Uses model S on purpose: model H leans on
  the player's own earlier valuations, so it agrees with the market by construction. Rows are flagged only when the recorded value is
  outside the model's 80% range. Caveats are generated from the model's own test breakdown (e.g. where it over-estimates cheap players).
* **What-if scenarios** (player page): a 4x3 sensitivity grid (age +0..3 years x per-90 output -20% / unchanged / +20%). Not a forecast.
* **What-if lab** (`/lab`, `POST /predict/custom`): a hypothetical player; blank fields mean unknown, never zero.
* **Assistant** (`/assistant`): rule-based, no language model. Understands undervalued/overvalued, most valuable, player lookup and
  compare, with position, age, value and league filters. Anything else gets a list of what it can do, never a guess.
* **PDF report** (button on the player page, `GET /players/{id}/report.pdf`): recorded history, estimates with factors, scenarios,
  seasons, limitations and sources; DEMO data is stamped prominently.
* Model serving inside the API needs `pip install -r ml/requirements.txt`, the `ml/` folder beside `backend/` and a trained model
  (`ML_REPO_ROOT`, `ML_ARTIFACTS_DIR` to override). Without them these endpoints answer 503 or "unavailable", and the rest of the API is unaffected.
  These endpoints are rate limited per IP (report 10/min, custom 30/min, assistant 60/min).

## Security notes

- Passwords: argon2id. Login timing doesn't reveal whether an email exists. Auth routes are rate limited (in-memory, per process).
- JWT access tokens (15 min) + rotating refresh tokens (7 days) tracked server-side per login "family":
  replaying a rotated or logged-out token ends that login's chain only. Role/deactivation changes apply immediately.
- Tokens travel in the `Authorization` header; CORS is restricted to `CORS_ORIGINS`. Production refuses to start without
  a strong `SECRET_KEY` and explicit origins.
- **Trade-off to know about:** the SPA stores tokens in JavaScript-accessible storage (there is no httpOnly-cookie flow),
  which is exposed to XSS. Keep dependencies tight; a cookie-based refresh flow is an option for a later hardening pass.
- Set `REQUIRE_AUTH_FOR_DATA=true` if your data licence forbids anonymous access to catalogue data.

## Layout

```
backend/app/{routers,services,models,schemas,core}   API, business logic, ORM, wire models, security
backend/alembic/versions                             0001 schema, 0002 token families, 0003 one active model per variant
backend/app/ingestion                                CSV validation + import pipeline, Transfermarkt converter (unverified)
ml/                                                  features, splits, train, evaluate, conformal intervals, SHAP, batch predict, tests
docs/                                                DATA_FORMAT.md, ML_METHODOLOGY.md
backend/scripts                                      seed_demo.py, create_admin.py, ingest.py
backend/tests                                        unit + API tests on a hand-built dataset
frontend/src/{api,components,design-system,features} UI; api/ has demo and live adapters
data/sample/demo_dataset.json                        generated: `cd frontend && npm run export:demo`
```

## Known limits / not built yet

- **Real data:** a user-supplied Transfermarkt-style export (players + transfer-date values, no match stats) was imported and model H trained on it; model S needs statistics (see `docs/ML_METHODOLOGY.md`). Provenance of that file's licence is not recorded.
- League/club pages, saved scouting notes (the table exists, no UI), a full API reference (the interactive one is at `/docs`).
- Deployment files (`render.yaml`, `backend/Dockerfile`, `frontend/vercel.json`) are written to `docs/DEPLOYMENT.md` but have **not been run**: the build sandbox could not pull Docker images or reach Render/Vercel.
- The rate limiter is in-memory (single instance). Refresh tokens are kept in localStorage (see `frontend/src/api/session.ts`).
- Dashboard summary is cached 2 min per filter set; the first uncached load on ~46k players takes ~2 s.
- Admin-triggered retraining (retraining is CLI-only).
- The assistant is keyword/rule based: it will misread unusual phrasing (and says so when it cannot parse a request).
- The browser-only demo mode has no model: model pages show "unavailable" instead of faking numbers, and the PDF button is hidden.
- PDFs use built-in fonts (Latin-1): other alphabets are transliterated or shown as `?`.
- Players without a recorded valuation are not listed. The rate limiter is per process (use Redis for several workers).
- `docker-compose.yml` has not been run in the build environment (no Docker daemon there).


## Phase 6
Sign-in/registration and watchlist screens (live mode; the browser-only demo has no accounts), "Add to watchlist" on player profiles, a dashboard cache, and deployment files and guide: `docs/DEPLOYMENT.md`.

## UI redesign (Phase 6b)
Frontend-only visual and interaction overhaul; no backend, API, route or data-logic changes.
* **Themes:** dark (default) and light, switched from the header; colours are CSS variables in `src/index.css` (`--ink-*`, `--mist-*`, `--accent-*`, `--chart-*`), remembered per browser.
* **Motion:** Framer Motion only (no GSAP/three.js): page transitions, scroll reveals, sliding nav indicator, magnetic primary buttons, pointer-tilt stat cards, animated counters, a CSS-3D floating hero fed by real API data, animated gradient borders, and a light particle canvas.
  All of it is turned off or reduced under `prefers-reduced-motion`; pointer effects are off on touch devices; the canvas pauses in background tabs and uses fewer particles on small screens.
* **Components:** `components/fx/*` (effects), `Menu` (accessible dropdown), `ConfirmDialog` (replaces `window.confirm`), `layout/HeaderMenu` (appearance + account), footer, skip-to-content link.
* Keyboard: menu arrows/Home/End/Esc, dialog focus trap and Esc, visible focus rings. Charts follow the active theme.
* Known limits: the hero's 3D scene is hidden below the `sm` breakpoint; fonts load from Google Fonts (falls back to system fonts if blocked).


## Player profile, career, achievements

`GET /players/{id}/career`, `/performance` and `/achievements` return only what is loaded. Anything missing is `null` or `available: false`, and the UI says "Data unavailable". Nothing is estimated.

- **Career** comes from `transfers.csv` (real moves, as written in the source).
- **Performance** totals cover only the seasons and competitions loaded, not necessarily the whole career, and say so.
- **Achievements** need a sourced file with an `as_of` date per row. A category with no rows is shown as "nothing recorded", not zero.
- **Photos** are hotlinked from `image_url` and are only imported with `--images-licensed`. Whether you may use those images is your decision.

See `docs/DATA_FORMAT.md` for the file formats.

Also: `GET /players/{id}/valuation-analysis` (peak, largest fall, growth, fee vs recorded value; recorded valuations only), a data-coverage block on `/meta`, and the `PLAYER_IMAGES_ENABLED` switch (default off).

Motion: Framer Motion only (no GSAP, Three.js or Lenis). Word-by-word headlines (`SplitText`), a scroll-progress bar and scroll-aware header, a once-per-session intro, and a pointer-following glow on every card. All of it is skipped under `prefers-reduced-motion`; pointer effects need a mouse-like device.
