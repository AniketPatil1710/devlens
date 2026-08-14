from datetime import datetime, timedelta, timezone

from backend.pipeline import activity


def _commits(dates):
    return [{"committedDate": d.isoformat().replace("+00:00", "Z")} for d in dates]


def test_gini_coefficient_even_distribution_is_zero():
    assert activity.gini_coefficient([5, 5, 5, 5]) == 0.0


def test_gini_coefficient_concentrated_distribution_is_high():
    assert activity.gini_coefficient([0, 0, 0, 20]) > 0.5


def test_gini_coefficient_empty_input_degrades_gracefully():
    assert activity.gini_coefficient([]) == 0.0


def test_compute_activity_consistency_no_commits_returns_defaults():
    result = activity.compute_activity_consistency([])
    assert result["totalCommits"] == 0
    assert result["giniWeeklyCommits"] is None
    assert result["note"] == "no commit history available"


def test_compute_activity_consistency_evenly_spread_commits_has_low_gini():
    base = datetime(2026, 1, 5, tzinfo=timezone.utc)
    dates = [base + timedelta(weeks=i) for i in range(10)]
    repos = [{"commitHistory": _commits(dates)}]
    result = activity.compute_activity_consistency(repos)
    assert result["totalCommits"] == 10
    assert result["spanWeeks"] == 10
    assert result["activeWeekRatio"] == 1.0
    assert result["giniWeeklyCommits"] < 0.2


def test_compute_activity_consistency_bursty_commits_has_high_gini():
    base = datetime(2026, 1, 5, tzinfo=timezone.utc)
    dates = [base + timedelta(days=i) for i in range(20)]  # 20 commits in one week
    dates += [base + timedelta(weeks=20)]  # one commit 20 weeks later
    repos = [{"commitHistory": _commits(dates)}]
    result = activity.compute_activity_consistency(repos)
    assert result["giniWeeklyCommits"] > 0.7
    assert result["activeWeekRatio"] < 0.2


def test_compute_activity_consistency_malformed_dates_are_skipped_not_crashed():
    repos = [{"commitHistory": [{"committedDate": "not-a-date"}, {"committedDate": None}, {}]}]
    result = activity.compute_activity_consistency(repos)
    assert result["totalCommits"] == 0


def test_compute_activity_consistency_flags_low_confidence_for_few_commits():
    base = datetime(2026, 1, 5, tzinfo=timezone.utc)
    repos = [{"commitHistory": _commits([base, base + timedelta(days=1)])}]
    result = activity.compute_activity_consistency(repos)
    assert "note" in result
