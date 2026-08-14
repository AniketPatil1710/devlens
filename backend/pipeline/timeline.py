"""Developer activity timeline: commit frequency over time + language-activity
shifts (Design.md's "Timeline" dashboard section).

Reuses activity.py's parse_commit_dates (Phase 2) rather than re-parsing
commitHistory a second time — same evidence, different aggregation.
"""

from collections import defaultdict
from typing import Any

from backend.pipeline.activity import parse_commit_dates


def commit_frequency_by_month(repos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dates = parse_commit_dates(repos)
    if not dates:
        return []
    counts: dict[str, int] = defaultdict(int)
    for d in dates:
        counts[f"{d.year:04d}-{d.month:02d}"] += 1
    return [{"month": month, "commits": count} for month, count in sorted(counts.items())]


def language_activity_by_year(repos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Attributes each repo's primary language to the year of that repo's most
    recent commit — a simple, stated proxy for "what were they writing when,"
    not a line-by-line diff of language usage over time."""
    yearly: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for repo in repos:
        language = (repo.get("primaryLanguage") or {}).get("name")
        if not language:
            continue
        commit_dates = parse_commit_dates([repo])
        if not commit_dates:
            continue
        year = max(commit_dates).year
        yearly[year][language] += 1

    return [{"year": year, "languages": dict(yearly[year])} for year in sorted(yearly)]


def compute_timeline(repos: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "commitFrequencyByMonth": commit_frequency_by_month(repos),
        "languageActivityByYear": language_activity_by_year(repos),
    }
