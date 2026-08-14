# Deployment

Backend on [Render](https://render.com) (free tier, no Docker), frontend on [Vercel](https://vercel.com) (static build). Both have permanent free tiers suited to a portfolio deployment.

## Backend (Render)

1. In Render: **New > Blueprint**, point it at this repo — `render.yaml` at the repo root defines the service (build command `pip install -r requirements.txt`, start command `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`). Alternatively, **New > Web Service** and enter those two commands manually.
2. Set the env vars marked `sync: false` in `render.yaml`, in the Render dashboard: `GITHUB_PAT`, `OPENAI_API_KEY`. Leave `CORS_ORIGINS` for after the frontend is deployed (next section).
3. Deploy. Note the resulting URL, e.g. `https://devlens-api.onrender.com`.

Free-tier notes: the service spins down after ~15 min idle (first request after that takes 30-50s to cold-start), and disk is ephemeral — the SQLite report cache resets on every deploy/restart. Neither affects correctness, only latency and cache-hit-rate.

## Frontend (Vercel)

1. In Vercel: **New Project**, import this repo, set the project's root directory to `frontend/`. Vercel auto-detects the Vite build (`npm run build`, output `dist`) — no extra config needed.
2. Add an environment variable `VITE_API_BASE_URL` set to the Render URL from above (e.g. `https://devlens-api.onrender.com`, no trailing slash) — see `frontend/.env.example`. Without this, the production build falls back to relative `/api/*` paths that only work via Vite's dev-server proxy, not against a separately-hosted backend.
3. Deploy. Note the resulting URL, e.g. `https://devlens.vercel.app`.

## Wire them together

Back in Render, set `CORS_ORIGINS` on the backend to the Vercel URL from above, then redeploy the backend so the change takes effect. Without this the browser will block the frontend's requests as cross-origin.
