# Football IQ

AI-powered football player valuation, performance analytics and talent scouting platform.

**Status: Phase 2 of 6 (frontend).** The backend, database, ML engine and scouting tools are built in later phases.

## What works today

| Screen | Route | Notes |
|---|---|---|
| Executive dashboard | `/` | KPIs, 5 charts, 5 ranked lists, 8 filters (URL-synced) |
| Player search | `/players` | Search, filters, sorting, pagination, tick 2-4 players to compare |
| Player profile | `/players/:id` | Info, value history, percentile radar, season table, rule-based analysis |
| Comparison center | `/compare` | 2-4 players, same season, per-90 normalised, radar, table, summary |

## Data honesty

The frontend talks to an API contract (`src/types.ts` → `FootballApi`). Two adapters implement it:

- **demo** (default): a seeded, **synthetic** dataset of fictional players and clubs. Every row is labelled `DEMO`, and a banner is always visible. No number describes a real person.
- **live**: a REST client for the FastAPI backend (Phase 3). Set `VITE_API_MODE=live`.

Missing statistics (e.g. xG for some players) are shown as `N/A`, never as zero.
The AI valuation panel on the profile page is intentionally an empty state until the prediction engine exists.

## Run it

```bash
cd frontend
npm install
cp .env.example .env     # optional; demo mode is the default
npm run dev              # http://localhost:5173
npm run build            # typecheck + production build
```

Requires Node 20.19+ (tested on Node 22).

## Structure

```
frontend/src/
├── api/            contract adapters (demo/, live.ts, client.ts)
├── components/     layout shell, charts, filter bar, player widgets
├── design-system/  Button, Card, Badge, Fields, Feedback (skeleton/empty/error), Stat
├── features/       dashboard, players, compare
├── hooks/          URL-synced filters
└── lib/            formatting, class names
```

## Not built yet

Backend/API, PostgreSQL, auth and roles, data ingestion, ML valuation + SHAP, undervalued discovery,
future-value scenarios, league/club pages, AI assistant, PDF reports, automated tests, deployment.
