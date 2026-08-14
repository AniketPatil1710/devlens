"""Activity-consistency metric from commit timestamps (burstiness/Gini-style measure).

Reproducible and pipeline-only per Rules.md §2 — same commit history always
yields the same score, and every number here traces back to commitHistory
evidence pulled in Phase 1.
"""

from collections import defaultdict
from datetime import datetime
from typing import Any

_MIN_COMMITS_FOR_CONFIDENT_SIGNAL = 5


def parse_commit_dates(repos: list[dict[str, Any]]) -> list[datetime]:
    dates = []
    for repo in repos:
        for commit in repo.get("commitHistory") or []:
            raw = commit.get("committedDate")
            if not raw:
                continue
            try:
                dates.append(datetime.fromisoformat(raw.replace("Z", "+00:00")))
            except ValueError:
                continue
    return dates


def gini_coefficient(values: list[int]) -> float:
    """0 = evenly distributed across buckets, 1 = maximally concentrated in one bucket."""
    n = len(values)
    total = sum(values)
    if n == 0 or total == 0:
        return 0.0
    sorted_vals = sorted(values)
    weighted_sum = sum(i * v for i, v in enumerate(sorted_vals, start=1))
    gini = (2 * weighted_sum) / (n * total) - (n + 1) / n
    return max(0.0, min(1.0, gini))


def compute_activity_consistency(repos: list[dict[str, Any]]) -> dict[str, Any]:
    dates = parse_commit_dates(repos)
    if not dates:
        return {
            "totalCommits": 0,
            "activeWeeks": 0,
            "spanWeeks": 0,
            "activeWeekRatio": 0.0,
            "giniWeeklyCommits": None,
            "longestGapDays": None,
            "note": "no commit history available",
        }

    dates.sort()
    first, last = dates[0], dates[-1]
    span_days = max((last - first).days, 0)
    span_weeks = span_days // 7 + 1  # +1 so the bucket containing `last` is included

    weekly_counts: dict[int, int] = defaultdict(int)
    for d in dates:
        weekly_counts[(d - first).days // 7] += 1
    all_week_counts = [weekly_counts.get(i, 0) for i in range(span_weeks)]
    active_weeks = sum(1 for c in all_week_counts if c > 0)

    longest_gap = 0
    for prev, curr in zip(dates, dates[1:]):
        longest_gap = max(longest_gap, (curr - prev).days)

    result = {
        "totalCommits": len(dates),
        "firstCommit": first.isoformat(),
        "lastCommit": last.isoformat(),
        "activeWeeks": active_weeks,
        "spanWeeks": span_weeks,
        "activeWeekRatio": round(active_weeks / span_weeks, 4),
        "giniWeeklyCommits": round(gini_coefficient(all_week_counts), 4),
        "longestGapDays": longest_gap,
    }
    if len(dates) < _MIN_COMMITS_FOR_CONFIDENT_SIGNAL:
        result["note"] = "few commits available — consistency signal is low-confidence"
    return result
