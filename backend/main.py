"""FastAPI entrypoint.

/analyze runs the full pipeline (Phase 1 evidence pull -> Phase 2-4 feature
extraction/scoring/ranking -> Phase 5 explainability/narrative) and returns
one response with evidence, inference, and explanation kept separate
(Rules.md §1). The cache stores the full computed report, not just the raw
pull — a repeat lookup within the freshness window skips the GitHub pull
*and* the LLM call, not just the former (see docs/Memory.md, Phase 6 entry).

/analyze and /ask are rate-limited per IP (see docs/Memory.md): both can
trigger a paid OpenAI call on a cache miss and draw on the shared GitHub
PAT's rate-limit budget, so an unthrottled public deployment could be run up
by a single caller.
"""

import asyncio
import re
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from backend.cache import ReportCache
from backend.config import get_settings
from backend.github_client import GitHubClient, GitHubRateLimitError, GitHubUserNotFoundError
from backend.llm import qa
from backend.models.schemas import AskRequest
from backend.pipeline.report import compute_full_report

app = FastAPI(title="DevLens API", version="0.1.0")

settings = get_settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


@app.exception_handler(RateLimitExceeded)
async def _rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    # Matches the {"detail": ...} shape every other error on this API uses,
    # instead of slowapi's default {"error": ...} shape.
    return JSONResponse(status_code=429, content={"detail": f"Rate limit exceeded ({exc.detail}). Try again shortly."})


cache = ReportCache(settings.cache_db_path, settings.cache_freshness_hours)

# GitHub username rules: alphanumeric or hyphens, no leading/trailing/double
# hyphens, 1-39 chars. Rejecting obviously malformed input here means a typo
# or a copy-pasted URL fragment gets a clear 400 instead of a wasted GitHub
# API round trip that would 404 anyway.
_USERNAME_RE = re.compile(r"^(?=.{1,39}$)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/analyze/{username}")
@limiter.limit(lambda: get_settings().rate_limit)
async def analyze(request: Request, username: str) -> dict:
    if not _USERNAME_RE.match(username):
        raise HTTPException(status_code=400, detail=f"'{username}' is not a valid GitHub username")

    cached_report = cache.get(username)
    if cached_report is not None:
        return {"username": username, "source": "cache", **cached_report}

    if not settings.github_pat:
        raise HTTPException(status_code=500, detail="GITHUB_PAT is not configured on the server")

    client = GitHubClient(
        pat=settings.github_pat,
        max_repos=settings.max_repos,
        max_commits_per_repo=settings.max_commits_per_repo,
    )
    try:
        raw = await client.pull_raw_data(username)
    except GitHubUserNotFoundError:
        raise HTTPException(status_code=404, detail=f"GitHub user '{username}' not found")
    except GitHubRateLimitError:
        raise HTTPException(status_code=429, detail="GitHub API rate limit exceeded, try again shortly")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"GitHub API error: {exc}")
    finally:
        await client.aclose()

    try:
        report = await asyncio.to_thread(compute_full_report, raw, openai_api_key=settings.openai_api_key)
    except Exception as exc:
        # The pipeline is designed to degrade gracefully on missing/malformed
        # per-repo data (Rules.md §6) — an exception escaping it is a real
        # bug, not expected user-facing behavior, so surface it clearly
        # rather than crash the request.
        raise HTTPException(status_code=500, detail=f"Pipeline error while analyzing '{username}': {exc}")

    report["pulledAt"] = datetime.now(timezone.utc).isoformat()
    cache.set(username, report)
    return {"username": username, "source": "github", **report}


@app.post("/analyze/{username}/ask")
@limiter.limit(lambda: get_settings().rate_limit)
async def ask(request: Request, username: str, body: AskRequest) -> dict:
    """Scoped RAG assistant (PRD.md stretch goal): a follow-up question about
    a single already-analyzed developer's report. Reads the cache only —
    it never triggers a fresh GitHub pull, so a question about a developer
    who hasn't been analyzed (or whose cache entry expired) gets a clear
    "analyze them first" error instead of silently kicking off a slow,
    costly pipeline run as a side effect of asking a question."""
    if not _USERNAME_RE.match(username):
        raise HTTPException(status_code=400, detail=f"'{username}' is not a valid GitHub username")

    cached_report = cache.get(username)
    if cached_report is None:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis on file for '{username}' — call /analyze/{username} first",
        )

    # Ground on evidence + inference, not the LLM-generated explanation —
    # answers should trace back to pipeline output, not to prior LLM prose.
    report_json = {"profile": cached_report["evidence"]["profile"], "inference": cached_report["inference"]}

    result = await asyncio.to_thread(qa.answer_question, report_json, body.question, settings.openai_api_key)
    return {"username": username, "question": body.question, **result}
