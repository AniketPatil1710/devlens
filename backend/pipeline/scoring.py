"""Five unaggregated dimension scores (Rules.md §2: no composite overall score,
every formula below is stated and logged, not hidden).

Technical depth and engineering activity/code quality are computed from Phase 2
pipeline outputs. Collaboration and project impact are computed here directly
from raw Phase 1 evidence (commit author diversity, stars/forks) — Phases.md's
Phase 2 build list only scoped skill/activity/code-quality extraction, so
there's no separate feature-extraction step for these two; Architecture.md's
"per-repo signal (stars/forks), clearly labeled" lives here instead, and
collaboration reuses commitHistory's author data that Phase 1 already pulls.

Known limitation (see docs/Memory.md): repos are pulled with
ownerAffiliations=[OWNER], so collaboration can only see contributors to the
developer's own repos, not their contributions (PRs, etc.) to other people's
repos. Disclosed via the "limitation" field on the collaboration score.
"""

import math
from typing import Any

_DEPTH_CATEGORY_WEIGHT = {
    "language": 1.0,
    "framework": 1.3,
    "library": 1.2,
    "ml": 1.5,
    "database": 1.3,
    "devops": 1.4,
    "tool": 1.1,
    "cloud": 1.3,
}
_DEPTH_REPO_CAP = 5
_DEPTH_SCALE = 2.2  # stated scale factor: weighted-skill-occurrence units -> 0-100
# A handful of repos sharing one common toolchain (e.g. a few ML notebooks all
# importing numpy/pandas/matplotlib/pytorch) can rack up 8-10 "skills" at once
# without reflecting genuine breadth. Full scale requires evidence spread
# across this many repos; fewer repos scales the score down proportionally
# (same min(ratio, 1.0) pattern as the followers cap in score_collaboration).
# Calibrated against real accounts, not just the case that surfaced the bug:
# a 10-repo/20-skill student account (weighted_total ~52) needs a baseline
# clearly above its own repo count to actually move off 100, while a 30-repo
# account with real breadth (e.g. a well-known OSS maintainer, weighted_total
# ~57) still reaches full scale at max_repos — a baseline of 10 didn't move
# the first case at all since it exactly matched that account's repo count.
_DEPTH_MIN_REPOS_FOR_FULL_SCORE = 20

_ACTIVITY_WEIGHTS = {"consistency": 0.4, "evenness": 0.3, "volume": 0.3}
_ACTIVITY_VOLUME_DIVISOR = 5  # commits per point, before the 100 cap

_QUALITY_WEIGHTS = {"test": 0.3, "ci": 0.25, "lint": 0.2, "docstring": 0.15, "readme": 0.1}
_README_MIN_LENGTH = 200
_README_MIN_HEADERS = 1

_COLLAB_WEIGHTS = {"multiContributor": 0.7, "followers": 0.3}
_COLLAB_FOLLOWERS_CAP = 50

_IMPACT_FORK_MULTIPLIER = 2
_IMPACT_LOG_SCALE = 20  # stated scale factor: 20 * ln(1 + stars + 2*forks), capped at 100


def score_technical_depth(skills: list[dict[str, Any]], total_repos: int) -> dict[str, Any]:
    contributions = []
    weighted_total = 0.0
    for s in skills:
        weight = _DEPTH_CATEGORY_WEIGHT.get(s["category"], 1.0)
        occurrence = min(s["repoCount"], _DEPTH_REPO_CAP)
        contribution = occurrence * weight
        weighted_total += contribution
        contributions.append(
            {
                "skill": s["skill"],
                "category": s["category"],
                "contribution": round(contribution, 2),
                # exact points this skill contributes to the 0-100 score below
                "pointContribution": round(contribution * _DEPTH_SCALE, 2),
            }
        )

    repo_count_factor = min(total_repos / _DEPTH_MIN_REPOS_FOR_FULL_SCORE, 1.0)
    uncapped = weighted_total * _DEPTH_SCALE * repo_count_factor
    score = min(100.0, uncapped)
    capped = uncapped > 100.0
    contributions.sort(key=lambda c: -c["contribution"])
    result = {
        "score": round(score, 1),
        "formula": (
            f"min(100, sum(min(repoCount,{_DEPTH_REPO_CAP}) * categoryWeight) * {_DEPTH_SCALE} "
            f"* min(totalRepos/{_DEPTH_MIN_REPOS_FOR_FULL_SCORE}, 1))"
        ),
        "topContributingSkills": contributions[:10],
        "repoCountFactor": round(repo_count_factor, 3),
        "capped": capped,
    }
    if capped:
        result["note"] = "score capped at 100 — skill contributions below reflect relative ranking, not exact shares of the capped score"
    return result


def score_engineering_activity(activity_result: dict[str, Any]) -> dict[str, Any]:
    if activity_result.get("totalCommits", 0) == 0:
        return {
            "score": 0.0,
            "formula": f"weighted average of consistency/evenness/volume, weights={_ACTIVITY_WEIGHTS}",
            "breakdown": {"consistency": 0.0, "evenness": 0.0, "volume": 0.0},
            "note": activity_result.get("note", "no commit history available"),
        }

    consistency = activity_result["activeWeekRatio"] * 100
    evenness = (1 - activity_result["giniWeeklyCommits"]) * 100
    volume = min(100.0, activity_result["totalCommits"] / _ACTIVITY_VOLUME_DIVISOR)

    score = (
        consistency * _ACTIVITY_WEIGHTS["consistency"]
        + evenness * _ACTIVITY_WEIGHTS["evenness"]
        + volume * _ACTIVITY_WEIGHTS["volume"]
    )
    result = {
        "score": round(score, 1),
        "formula": f"weighted average of consistency/evenness/volume, weights={_ACTIVITY_WEIGHTS}",
        "breakdown": {
            "consistency": round(consistency, 1),
            "evenness": round(evenness, 1),
            "volume": round(volume, 1),
        },
        "weightedContributions": {
            "consistency": round(consistency * _ACTIVITY_WEIGHTS["consistency"], 2),
            "evenness": round(evenness * _ACTIVITY_WEIGHTS["evenness"], 2),
            "volume": round(volume * _ACTIVITY_WEIGHTS["volume"], 2),
        },
    }
    if "note" in activity_result:
        result["note"] = activity_result["note"]
    return result


def score_code_quality(quality_result: dict[str, Any]) -> dict[str, Any]:
    if quality_result.get("repoCount", 0) == 0:
        return {
            "score": 0.0,
            "formula": f"weighted average of test/CI/lint/docstring/README signals, weights={_QUALITY_WEIGHTS}",
            "breakdown": {},
            "note": "no repositories available",
        }

    per_repo = quality_result.get("perRepo", [])
    n = len(per_repo) or 1
    readme_quality_ratio = sum(
        1 for r in per_repo if r["readmeLength"] >= _README_MIN_LENGTH and r["readmeHeaderCount"] >= _README_MIN_HEADERS
    ) / n
    docstring_component = quality_result["avgDocstringDensity"] or 0.0

    breakdown = {
        "test": round(quality_result["testCoverageRatio"] * 100, 1),
        "ci": round(quality_result["ciCoverageRatio"] * 100, 1),
        "lint": round(quality_result["lintCoverageRatio"] * 100, 1),
        "docstring": round(docstring_component * 100, 1),
        "readme": round(readme_quality_ratio * 100, 1),
    }
    score = sum(breakdown[k] * w for k, w in _QUALITY_WEIGHTS.items())
    result = {
        "score": round(score, 1),
        "formula": f"weighted average of test/CI/lint/docstring/README signals, weights={_QUALITY_WEIGHTS}",
        "breakdown": breakdown,
        "weightedContributions": {k: round(breakdown[k] * w, 2) for k, w in _QUALITY_WEIGHTS.items()},
    }
    if quality_result.get("docstringSampledRepoCount", 0) == 0:
        result["note"] = "no source files were sampled for docstring density — that component defaulted to 0"
    return result


def _repo_contributor_count(repo: dict[str, Any]) -> int:
    logins = set()
    for commit in repo.get("commitHistory") or []:
        author = (commit.get("author") or {}).get("user")
        login = author.get("login") if author else None
        if login:
            logins.add(login)
    return len(logins)


def score_collaboration(repos: list[dict[str, Any]], profile: dict[str, Any]) -> dict[str, Any]:
    if not repos:
        return {
            "score": 0.0,
            "formula": f"weighted average of multiContributor ratio and followers signal, weights={_COLLAB_WEIGHTS}",
            "breakdown": {},
            "note": "no repositories available",
            "limitation": "only sees contributors to the developer's own repos, not their contributions to others'",
        }

    multi_contrib_repos = [r for r in repos if _repo_contributor_count(r) >= 2]
    multi_contrib_ratio = len(multi_contrib_repos) / len(repos)
    followers_component = min((profile.get("followers") or 0) / _COLLAB_FOLLOWERS_CAP, 1.0)

    score = (
        multi_contrib_ratio * 100 * _COLLAB_WEIGHTS["multiContributor"]
        + followers_component * 100 * _COLLAB_WEIGHTS["followers"]
    )
    return {
        "score": round(score, 1),
        "formula": f"weighted average of multiContributor ratio and followers signal, weights={_COLLAB_WEIGHTS}",
        "breakdown": {
            "multiContributorRepoRatio": round(multi_contrib_ratio, 4),
            "multiContributorRepos": [r["name"] for r in multi_contrib_repos],
            "followers": profile.get("followers") or 0,
        },
        "weightedContributions": {
            "multiContributor": round(multi_contrib_ratio * 100 * _COLLAB_WEIGHTS["multiContributor"], 2),
            "followers": round(followers_component * 100 * _COLLAB_WEIGHTS["followers"], 2),
        },
        "limitation": (
            "Repos are pulled for repos this developer owns only (ownerAffiliations=OWNER). "
            "This score can see who contributes to the developer's own repos, but not the "
            "developer's own contributions (PRs, etc.) to other people's repos."
        ),
    }


def score_project_impact(repos: list[dict[str, Any]]) -> dict[str, Any]:
    if not repos:
        return {
            "score": 0.0,
            "formula": f"min(100, {_IMPACT_LOG_SCALE} * ln(1 + totalStars + {_IMPACT_FORK_MULTIPLIER}*totalForks))",
            "breakdown": {"totalStars": 0, "totalForks": 0},
            "note": "no repositories available",
        }

    total_stars = sum(r.get("stargazerCount") or 0 for r in repos)
    total_forks = sum(r.get("forkCount") or 0 for r in repos)
    raw = total_stars + _IMPACT_FORK_MULTIPLIER * total_forks
    score = min(100.0, _IMPACT_LOG_SCALE * math.log1p(raw))

    top_repos = sorted(repos, key=lambda r: (r.get("stargazerCount") or 0) + (r.get("forkCount") or 0), reverse=True)[:5]
    return {
        "score": round(score, 1),
        "formula": f"min(100, {_IMPACT_LOG_SCALE} * ln(1 + totalStars + {_IMPACT_FORK_MULTIPLIER}*totalForks))",
        "breakdown": {
            "totalStars": total_stars,
            "totalForks": total_forks,
            "topRepos": [
                {"name": r["name"], "stars": r.get("stargazerCount") or 0, "forks": r.get("forkCount") or 0}
                for r in top_repos
            ],
        },
        # Single-factor score — kept for a uniform shape across all 5 dimensions.
        "weightedContributions": {"starsAndForks": round(score, 2)},
        "label": "External validation signal (GitHub stars/forks) — not a measure of code quality on its own.",
    }


def compute_dimension_scores(
    repos: list[dict[str, Any]],
    profile: dict[str, Any],
    skills: list[dict[str, Any]],
    activity_result: dict[str, Any],
    quality_result: dict[str, Any],
) -> dict[str, Any]:
    """Rules.md §2: unaggregated — callers must show these 5 separately, never merge into one score."""
    return {
        "technicalDepth": score_technical_depth(skills, total_repos=len(repos)),
        "engineeringActivity": score_engineering_activity(activity_result),
        "codeQuality": score_code_quality(quality_result),
        "collaboration": score_collaboration(repos, profile),
        "projectImpact": score_project_impact(repos),
    }
