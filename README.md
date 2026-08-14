# DevLens

Evidence-based GitHub developer analysis. Every number in the report traces back to something the pipeline actually pulled from GitHub and computed — no black-box "overall score," no LLM-invented numbers.

![DevLens dashboard](docs/screenshot.png)

## What it does

- Pulls a developer's public GitHub activity — repos, commits, languages, manifests — via the GitHub GraphQL API
- Scores five dimensions **independently** (technical depth, engineering activity, code quality, collaboration, project impact) — never merged into one composite number
- Matches skills against curated role profiles (ML Engineer, Data Scientist, Applied ML Engineer, AI Engineer) by cosine similarity
- Ranks repositories and charts commit activity over time
- Generates a plain-language summary (GPT-4o-mini) — every numeric claim it makes is checked against the computed data before being shown, and stripped if it doesn't match
- Answers follow-up questions about a report, grounded only in that report's own evidence and scores

## Why evidence-based

Every API response keeps three things separate: **evidence** (raw GitHub data), **inference** (pipeline-computed scores — deterministic, unit-tested, each with a stated formula), and **explanation** (LLM prose). The LLM never computes a score; it only describes numbers the pipeline already produced. Full rationale in [docs/Rules.md](docs/Rules.md).

## Stack

**Backend** — FastAPI · GitHub GraphQL API · SQLite (report cache) · OpenAI (gpt-4o-mini) · MLflow (weight/taxonomy logging)
**Frontend** — React · Vite · Tailwind CSS · Recharts

## Quick start

```bash
# Backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # set GITHUB_PAT (public_repo/read:user) and OPENAI_API_KEY
uvicorn backend.main:app --reload

# Frontend (separate terminal)
cd frontend && npm install && npm run dev
```

Open `http://localhost:5173`, enter a public GitHub username, and click **Analyze**. A repeat lookup within `CACHE_FRESHNESS_HOURS` (default 1h) is served from cache — scores, role matches, and narrative included — instead of re-hitting GitHub or OpenAI.

## Tests

```bash
pytest
```

133 tests covering every feature-extraction, scoring, ranking, and narrative-validation function, including graceful-degradation cases (missing commits, empty repos, malformed manifests).

## Deployment

Backend on [Render](https://render.com) (free tier, `render.yaml` included, no Docker), frontend on [Vercel](https://vercel.com) (static build, `VITE_API_BASE_URL` env var). See the [full walkthrough](docs/DEPLOYMENT.md).

## Docs

[PRD](docs/PRD.md) · [Architecture](docs/Architecture.md) · [Design](docs/Design.md) · [Rules](docs/Rules.md) · [Build log](docs/Memory.md)
