from backend.pipeline import timeline


def _commit(date):
    return {"committedDate": date}


def test_commit_frequency_by_month_buckets_and_sorts():
    repos = [
        {
            "commitHistory": [
                _commit("2026-01-05T10:00:00Z"),
                _commit("2026-01-20T10:00:00Z"),
                _commit("2026-02-01T10:00:00Z"),
            ]
        }
    ]
    result = timeline.commit_frequency_by_month(repos)
    assert result == [
        {"month": "2026-01", "commits": 2},
        {"month": "2026-02", "commits": 1},
    ]


def test_commit_frequency_by_month_empty_input_returns_empty_list():
    assert timeline.commit_frequency_by_month([]) == []
    assert timeline.commit_frequency_by_month([{"commitHistory": []}]) == []


def test_language_activity_by_year_attributes_by_most_recent_commit():
    repos = [
        {
            "primaryLanguage": {"name": "Python"},
            "commitHistory": [_commit("2025-06-01T00:00:00Z")],
        },
        {
            "primaryLanguage": {"name": "JavaScript"},
            "commitHistory": [_commit("2026-01-01T00:00:00Z")],
        },
    ]
    result = timeline.language_activity_by_year(repos)
    assert result == [
        {"year": 2025, "languages": {"Python": 1}},
        {"year": 2026, "languages": {"JavaScript": 1}},
    ]


def test_language_activity_by_year_skips_repos_without_language_or_commits():
    repos = [
        {"primaryLanguage": None, "commitHistory": [_commit("2026-01-01T00:00:00Z")]},
        {"primaryLanguage": {"name": "Python"}, "commitHistory": []},
    ]
    assert timeline.language_activity_by_year(repos) == []


def test_compute_timeline_returns_both_series():
    repos = [
        {
            "primaryLanguage": {"name": "Python"},
            "commitHistory": [_commit("2026-01-05T00:00:00Z")],
        }
    ]
    result = timeline.compute_timeline(repos)
    assert set(result.keys()) == {"commitFrequencyByMonth", "languageActivityByYear"}
    assert result["commitFrequencyByMonth"] == [{"month": "2026-01", "commits": 1}]
    assert result["languageActivityByYear"] == [{"year": 2026, "languages": {"Python": 1}}]
