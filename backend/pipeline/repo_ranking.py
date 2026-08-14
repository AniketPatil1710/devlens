"""Per-repo ranking with a transparent, stated formula (Design.md: "Strongest
repositories" — repo name, language, a one-line reason, and a score).

Neither Phases.md's Phase 2 build list nor Architecture.md's folder structure
names a dedicated module for repo ranking, so — same call as Phase 3's
collaboration/project-impact (see docs/Memory.md) — it lives in its own
pipeline file rather than bolted onto scoring.py, since a ranked list of repos
is a distinct output from a single aggregate score. The quality weights below
intentionally mirror scoring.py's code-quality dimension (test/CI/lint/
docstring/README) applied per-repo instead of averaged, so a repo's rank and
the developer's codeQuality score are reasoning about quality the same way.
"""

import math
from typing import Any

_QUALITY_WEIGHTS = {"test": 0.3, "ci": 0.25, "lint": 0.2, "docstring": 0.15, "readme": 0.1}
_README_MIN_LENGTH = 200
_README_MIN_HEADERS = 1
_DOCSTRING_REASON_THRESHOLD = 0.3
_STARS_REASON_THRESHOLD = 10

_IMPACT_FORK_MULTIPLIER = 2
_IMPACT_LOG_SCALE = 20

_RANK_WEIGHTS = {"quality": 0.6, "impact": 0.4}


def _repo_quality_score(repo_quality: dict[str, Any]) -> tuple[float, list[str]]:
    reasons = []

    has_tests = bool(repo_quality.get("hasTests"))
    if has_tests:
        reasons.append("tests")
    has_ci = bool(repo_quality.get("hasCI"))
    if has_ci:
        reasons.append("CI")
    has_lint = bool(repo_quality.get("hasLintConfig"))
    if has_lint:
        reasons.append("lint config")
    docstring_density = repo_quality.get("docstringDensity") or 0.0
    if docstring_density >= _DOCSTRING_REASON_THRESHOLD:
        reasons.append("documented functions")
    readme_ok = (
        repo_quality.get("readmeLength", 0) >= _README_MIN_LENGTH
        and repo_quality.get("readmeHeaderCount", 0) >= _README_MIN_HEADERS
    )
    if readme_ok:
        reasons.append("structured README")

    score = (
        (100.0 if has_tests else 0.0) * _QUALITY_WEIGHTS["test"]
        + (100.0 if has_ci else 0.0) * _QUALITY_WEIGHTS["ci"]
        + (100.0 if has_lint else 0.0) * _QUALITY_WEIGHTS["lint"]
        + docstring_density * 100 * _QUALITY_WEIGHTS["docstring"]
        + (100.0 if readme_ok else 0.0) * _QUALITY_WEIGHTS["readme"]
    )
    return score, reasons


def _repo_impact_score(repo: dict[str, Any]) -> float:
    stars = repo.get("stargazerCount") or 0
    forks = repo.get("forkCount") or 0
    raw = stars + _IMPACT_FORK_MULTIPLIER * forks
    return min(100.0, _IMPACT_LOG_SCALE * math.log1p(raw))


def rank_repositories(
    repos: list[dict[str, Any]], quality_per_repo: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    quality_by_name = {q["name"]: q for q in quality_per_repo}
    ranked = []
    for repo in repos:
        name = repo.get("name")
        quality_entry = quality_by_name.get(name)
        if quality_entry is None:
            continue

        quality_score, reasons = _repo_quality_score(quality_entry)
        impact_score = _repo_impact_score(repo)
        overall = quality_score * _RANK_WEIGHTS["quality"] + impact_score * _RANK_WEIGHTS["impact"]

        stars = repo.get("stargazerCount") or 0
        if stars >= _STARS_REASON_THRESHOLD:
            reasons.append(f"{stars} stars")
        if not reasons:
            reasons.append("no strong quality/impact signals found")

        ranked.append(
            {
                "name": name,
                "primaryLanguage": (repo.get("primaryLanguage") or {}).get("name"),
                "score": round(overall, 1),
                "reason": ", ".join(reasons),
                "formula": f"quality*{_RANK_WEIGHTS['quality']} + impact*{_RANK_WEIGHTS['impact']}",
                "breakdown": {"quality": round(quality_score, 1), "impact": round(impact_score, 1)},
            }
        )

    ranked.sort(key=lambda r: -r["score"])
    return ranked
