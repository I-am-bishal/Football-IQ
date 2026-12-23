# Deployment: Render (API + PostgreSQL) and Vercel (frontend)

## 1. Backend on Render
1. Push the repo to GitHub. In Render choose **New > Blueprint** and select the repo; `render.yaml` creates the web service (Docker, `backend/Dockerfile`) and a PostgreSQL database.
2. When prompted set `CORS_ORIGINS` to your Vercel URL (no trailing slash; comma-separate several). `SECRET_KEY` is generated for you (min 32 chars is enforced) and `DATABASE_URL` is wired from the database.
3. The container runs `alembic upgrade head` on every start, then uvicorn. `/health` checks the database.
4. Create the first admin (Render shell): `python -m scripts.create_admin --email you@example.com --name "Your Name"` (it prompts for the password, or reads `ADMIN_PASSWORD`).
5. Load data with `scripts.ingest` (see `docs/DATA_FORMAT.md`) from your machine against the Render database's *external* connection string, or from the Render shell. Real data must carry its own licence/provenance: the importer records the source and label.

**Free-tier notes:** the free web service sleeps when idle (the first request takes ~30-60 s) and has 512 MB RAM; the free database may expire after a period, so keep backups (`pg_dump`).

## 2. Models in production
The Docker image installs only the API dependencies (no XGBoost/SHAP/scikit-learn, no model files). That is deliberate: stored predictions, intervals and SHAP factors are produced offline by `python -m ml.batch_predict` and live in the `predictions` table, so `GET /players/{id}/prediction` works without the ML stack. Live scenarios and the custom lab load model files and answer "unavailable" unless you add `ml/requirements.txt` to the image and ship trained `ml/artifacts/` (joblib files are pickles: only ship ones you trained). Train locally against the production data, run `ml.batch_predict` with `DATABASE_URL` pointing at it, and the registry row and predictions are in place.

## 3. Frontend on Vercel
1. Import the repo, set **Root Directory** to `frontend`.
2. Environment variables: `VITE_API_MODE=live`, `VITE_API_URL=https://<your-render-service>.onrender.com`.
3. Deploy. `vercel.json` rewrites all paths to `index.html` for client-side routing. Without these variables the build is the browser-only DEMO.

## 4. Production checklist
- `APP_ENV=production` (rejects short keys, a wildcard CORS and a missing DATABASE_URL).
- Optionally `REQUIRE_AUTH_FOR_DATA=true` so the catalogue needs login.
- The rate limiter is in-memory per process: run one instance, or move it to Redis before scaling out.
- Rotate `SECRET_KEY` to log everyone out. Back up the database.
