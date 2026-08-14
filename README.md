# DevLens

AI developer intelligence platform — see [docs/PRD.md](docs/PRD.md) for the full product spec and [docs/Phases.md](docs/Phases.md) for the build plan.

## Status

All 8 build phases complete. See [docs/Memory.md](docs/Memory.md) for the running log of decisions, bugs found, and why things ended up the way they did.

## Backend setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env: set GITHUB_PAT (public_repo / read:user scope) and OPENAI_API_KEY
```

## Run the backend

```bash
source .venv/bin/activate
uvicorn backend.main:app --reload
```

Then:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/analyze/<a-real-github-username>
```

A repeat call for the same username within `CACHE_FRESHNESS_HOURS` (default 1 hour) is served from the local SQLite cache — including the computed scores, role matches, and narrative — instead of re-hitting GitHub or the OpenAI API.

## Run the frontend

```bash
cd frontend
npm install
npm run dev
```

Opens on `http://localhost:5173` — enter a GitHub username and click Analyze. The dev server proxies `/api/*` to the backend at `http://localhost:8000` (see `frontend/vite.config.js`), so run the backend first.

## Deployment

Backend on [Render](https://render.com) (free tier, no Docker), frontend on [Vercel](https://vercel.com) (static build). Both have permanent free tiers suited to a portfolio deployment.

### Backend (Render)

1. In Render: **New > Blueprint**, point it at this repo — `render.yaml` at the repo root defines the service (build command `pip install -r requirements.txt`, start command `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`). Alternatively, **New > Web Service** and enter those two commands manually.
2. Set the env vars marked `sync: false` in `render.yaml`, in the Render dashboard: `GITHUB_PAT`, `OPENAI_API_KEY`. Leave `CORS_ORIGINS` for after the frontend is deployed (next section).
3. Deploy. Note the resulting URL, e.g. `https://devlens-api.onrender.com`.

Free-tier notes: the service spins down after ~15 min idle (first request after that takes 30-50s to cold-start), and disk is ephemeral — the SQLite report cache resets on every deploy/restart. Neither affects correctness, only latency and cache-hit-rate.

### Frontend (Vercel)

1. In Vercel: **New Project**, import this repo, set the project's root directory to `frontend/`. Vercel auto-detects the Vite build (`npm run build`, output `dist`) — no extra config needed.
2. Add an environment variable `VITE_API_BASE_URL` set to the Render URL from above (e.g. `https://devlens-api.onrender.com`, no trailing slash) — see `frontend/.env.example`. Without this, the production build falls back to relative `/api/*` paths that only work via Vite's dev-server proxy, not against a separately-hosted backend.
3. Deploy. Note the resulting URL, e.g. `https://devlens.vercel.app`.

### Wire them together

Back in Render, set `CORS_ORIGINS` on the backend to the Vercel URL from above, then redeploy the backend so the change takes effect. Without this the browser will block the frontend's requests as cross-origin.

## Tests

```bash
source .venv/bin/activate
pytest
```

Covers every feature-extraction, scoring, ranking, and narrative-validation function with fixed sample input/output, including graceful-degradation cases (missing commits, empty repos, malformed manifests) — see [docs/Rules.md](docs/Rules.md) §8.

## Methodology: evidence, inference, explanation

DevLens's central design constraint ([docs/Rules.md](docs/Rules.md) §1) is that every number on the dashboard falls into exactly one of three categories, and the API response keeps them in three separate top-level sections rather than one blob:

- **Evidence** (`evidence` in the API response) — raw data pulled from GitHub: a commit timestamp, a file's presence, a dependency listed in a manifest, a star count. Nothing here is computed; it's what GitHub actually returned. See `backend/github_client.py`.
- **Inference** (`inference`) — numbers the pipeline computed *from* that evidence: the five dimension scores, role-match percentages, repo ranking, the activity timeline. Every inference function lives in `backend/pipeline/` (`skill_extraction.py`, `activity.py`, `code_quality.py`, `scoring.py`, `role_matching.py`, `repo_ranking.py`, `timeline.py`), is a pure function of its inputs (same input → same output, no hidden state), and returns a `formula` string plus a breakdown of exactly which features contributed — see `backend/pipeline/explainability.py` for how those breakdowns are turned into ranked, per-factor attribution.
- **Explanation** (`explanation`) — LLM-generated prose (`backend/llm/narrative.py`) describing the evidence/inference in plain language. The model only ever sees pipeline-computed JSON, never raw GitHub data or open-ended "analyze this profile" prompting, and every numeric claim in its output is checked against that JSON before being shown — a claim that doesn't match is stripped, not silently corrected to the "right" number.

Two rules fall out of this that are worth calling out explicitly, because they're the main way this differs from a typical "wrap an LLM around some data" tool:

1. **The LLM layer never computes anything.** It cannot produce a score, a ranking, or a skill classification — those are 100% pipeline code, deterministic and unit-tested. The LLM's only job is turning already-computed numbers into readable sentences.
2. **No single "overall score."** The five dimension scores (technical depth, engineering activity, code quality, collaboration, project impact) are never merged into one composite number — that would reintroduce exactly the arbitrary-weighting problem this project is trying to avoid. Where weights *are* used (e.g. combining sub-signals into one dimension score), the weight source is stated in the code (see the module-level constants and `formula` fields in `backend/pipeline/scoring.py`) and logged via `python -m backend.log_tuning_run`, which records the current weights and the role-vector taxonomy as an MLflow run (`mlruns/`, local file store — `mlflow ui` to browse).
