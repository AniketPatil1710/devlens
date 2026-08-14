"""Orchestrates the full pipeline: raw evidence -> inference -> explanation.

Rules.md §1: evidence, inference, and explanation must be distinguishable in
the API response schema — this returns exactly those three top-level
sections, never merged into one blob.
"""

from typing import Any

from backend.llm import narrative as nar
from backend.pipeline import activity
from backend.pipeline import code_quality as cq
from backend.pipeline import explainability
from backend.pipeline import repo_ranking as rr
from backend.pipeline import role_matching as rm
from backend.pipeline import scoring
from backend.pipeline import skill_extraction as se
from backend.pipeline import timeline as tl

_REPO_SUMMARY_FIELDS = (
    "name",
    "description",
    "url",
    "stargazerCount",
    "forkCount",
    "createdAt",
    "pushedAt",
    "primaryLanguage",
)


def _summarize_repo(repo: dict[str, Any]) -> dict[str, Any]:
    """Evidence section keeps repo identity + stats (independently verifiable
    on GitHub); the heavy raw pulls (commitHistory, manifests, sampled source)
    already fed the inference layer and don't need to round-trip to clients."""
    return {field: repo.get(field) for field in _REPO_SUMMARY_FIELDS}


def compute_full_report(raw: dict[str, Any], *, openai_api_key: str) -> dict[str, Any]:
    profile = raw["profile"]
    repos = raw["repositories"]

    skills = se.extract_developer_skills(repos)
    activity_result = activity.compute_activity_consistency(repos)
    quality_result = cq.compute_developer_code_quality(repos)

    dimension_scores = scoring.compute_dimension_scores(repos, profile, skills, activity_result, quality_result)
    role_matches = rm.compute_role_matches(skills)
    ranked_repos = rr.rank_repositories(repos, quality_result["perRepo"])
    time_series = tl.compute_timeline(repos)
    attributions = explainability.attribute_all_dimensions(dimension_scores)

    inference = {
        "skills": skills,
        "activityConsistency": activity_result,
        "codeQuality": {k: v for k, v in quality_result.items() if k != "perRepo"},
        "dimensionScores": dimension_scores,
        "dimensionAttributions": attributions,
        "roleMatches": role_matches,
        "repoRanking": ranked_repos,
        "timeline": time_series,
    }

    # Only what the narrative should reason over — Rules.md §3: no open-ended
    # "analyze this profile" prompting, and whatever we hand the LLM here is
    # exactly what validate_narrative checks its numeric claims against.
    narrative_input = {
        "profile": {"login": profile.get("login"), "publicRepoCount": profile.get("publicRepoCount")},
        "dimensionScores": dimension_scores,
        "roleMatches": role_matches,
        "topRepos": ranked_repos[:5],
    }
    explanation = nar.generate_narrative(narrative_input, openai_api_key)

    return {
        "evidence": {
            "profile": profile,
            "repositories": [_summarize_repo(r) for r in repos],
        },
        "inference": inference,
        "explanation": explanation,
    }
