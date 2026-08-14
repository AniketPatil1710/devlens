# Architecture — DevLens

## 1. High-level flow
```
Username input (React)
        │
        ▼
FastAPI /analyze endpoint
        │
        ▼
GitHub GraphQL client (PAT-authenticated)
        │  profile, repos, languages, commit history, README text
        ▼
Cache layer (SQLite/Postgres) ── skip pull if cached & fresh
        │
        ▼
Feature extraction pipeline
   ├─ Skill/tech extraction (manifests, imports, extensions → taxonomy)
   ├─ Activity consistency (commit timestamp distribution)
   ├─ Code quality proxies (tests, CI, lint config, docstrings, README)
   └─ Per-repo signal (stars/forks as external signal, clearly labeled)
        │
        ▼
Scoring layer
   ├─ 5 unaggregated dimension scores (technical depth, engineering activity,
   │  code quality, collaboration, project impact)
   ├─ Repo ranking (transparent formula, not opaque)
   └─ Role-match similarity (cosine, developer skill vector vs curated role vectors)
        │
        ▼
Explainability layer (feature attributions per dimension score)
        │
        ▼
LLM explanation layer (OpenAI API)
   — takes ONLY pipeline outputs as input
   — produces narrative text
   — output numbers are validated against pipeline numbers before display
        │
        ▼
FastAPI response → React dashboard
   (radar/bar dimension cards, role-match bars, repo ranking, timeline, summary)
```

## 2. Tech stack
- **Backend**: FastAPI (Python), `uvicorn` for serving — no Docker; runs directly on a host (e.g., Railway/Render) or locally.
- **Data source**: GitHub GraphQL API (preferred over REST for batching) + REST for endpoints GraphQL doesn't cover.
- **Storage/cache**: SQLite for local dev, swappable to Postgres for deployment. Caches raw GitHub pulls to avoid re-hitting rate limits on repeat lookups.
- **ML/data pipeline**: Python — `pandas`/`numpy` for feature computation, `scikit-learn` for cosine similarity and any lightweight modeling, SHAP for explainability (stretch).
- **Experiment tracking**: MLflow, used lightly (logging role-matching thresholds / any tuning), not a full model registry.
- **LLM**: OpenAI API (`gpt-4o-mini`), used exclusively for the explanation layer — never for scoring.
- **Frontend**: React + a charting library (e.g., Recharts) for radar/bar visualizations, Tailwind for styling.
- **Auth to GitHub**: server-side personal access token (PAT); no user OAuth in MVP.

## 3. Folder structure
```
devlens/
├── backend/
│   ├── main.py                 # FastAPI app entrypoint
│   ├── github_client.py        # GraphQL/REST client, rate-limit handling
│   ├── cache.py                # SQLite/Postgres cache layer
│   ├── pipeline/
│   │   ├── skill_extraction.py
│   │   ├── activity.py
│   │   ├── code_quality.py
│   │   ├── scoring.py
│   │   ├── role_matching.py
│   │   └── explainability.py
│   ├── llm/
│   │   └── narrative.py        # LLM prompt + output validation against pipeline numbers
│   ├── models/                 # Pydantic schemas
│   └── taxonomy/
│       ├── skills.json         # normalized skill taxonomy
│       └── role_vectors.json   # curated per-role skill vectors
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ScoreCards.jsx
│   │   │   ├── RoleMatch.jsx
│   │   │   ├── RepoRanking.jsx
│   │   │   ├── Timeline.jsx
│   │   │   └── Summary.jsx
│   │   ├── pages/Dashboard.jsx
│   │   └── App.jsx
│   └── package.json
├── docs/
│   ├── PRD.md
│   ├── Architecture.md
│   ├── Rules.md
│   ├── Phases.md
│   ├── Design.md
│   └── Memory.md
└── README.md
```

## 4. Data flow notes
- All GitHub pulls go through the cache layer first; a fresh pull only happens if the cached entry is stale (e.g., older than 1 hour) or missing.
- The pipeline never calls the LLM — the pipeline's output (JSON of scores + evidence) is the only input to the LLM layer.
- The LLM's output is passed through a validation step that checks any numeric claim against the pipeline's actual numbers before being shown to the user; mismatches are stripped or flagged, not shown.

## 5. Deployment
- No containers. Backend deployed as a plain Python process (Railway/Render/Fly without Docker, or a VM with `systemd` + `uvicorn`). Frontend deployed as a static build (Vercel/Netlify).
- Environment variables for the GitHub PAT and the OpenAI API key — never committed.
