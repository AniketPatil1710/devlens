import math

import pytest

from backend.pipeline import repo_ranking as rr


def test_rank_repositories_orders_by_score_descending():
    repos = [
        {"name": "a", "primaryLanguage": {"name": "Python"}, "stargazerCount": 20, "forkCount": 5},
        {"name": "b", "primaryLanguage": {"name": "Python"}, "stargazerCount": 0, "forkCount": 0},
    ]
    quality_per_repo = [
        {
            "name": "a",
            "hasTests": True,
            "hasCI": True,
            "hasLintConfig": False,
            "docstringDensity": 0.5,
            "readmeLength": 300,
            "readmeHeaderCount": 2,
        },
        {
            "name": "b",
            "hasTests": False,
            "hasCI": False,
            "hasLintConfig": False,
            "docstringDensity": None,
            "readmeLength": 0,
            "readmeHeaderCount": 0,
        },
    ]
    ranked = rr.rank_repositories(repos, quality_per_repo)
    assert [r["name"] for r in ranked] == ["a", "b"]
    assert ranked[1]["score"] == 0.0
    assert ranked[1]["reason"] == "no strong quality/impact signals found"


def test_rank_repositories_computes_stated_formula_values():
    repos = [{"name": "a", "primaryLanguage": {"name": "Python"}, "stargazerCount": 20, "forkCount": 5}]
    quality_per_repo = [
        {
            "name": "a",
            "hasTests": True,
            "hasCI": True,
            "hasLintConfig": False,
            "docstringDensity": 0.5,
            "readmeLength": 300,
            "readmeHeaderCount": 2,
        }
    ]
    ranked = rr.rank_repositories(repos, quality_per_repo)
    result = ranked[0]
    # quality: 100*0.3 + 100*0.25 + 0*0.2 + 50*0.15 + 100*0.1 = 72.5
    assert result["breakdown"]["quality"] == pytest.approx(72.5)
    # impact: min(100, 20*ln(1+20+2*5))
    expected_impact = round(min(100.0, 20 * math.log1p(30)), 1)
    assert result["breakdown"]["impact"] == pytest.approx(expected_impact)
    expected_score = round(72.5 * 0.6 + expected_impact * 0.4, 1)
    assert result["score"] == pytest.approx(expected_score)


def test_rank_repositories_reason_lists_quality_signals_present():
    repos = [{"name": "a", "primaryLanguage": {"name": "Python"}, "stargazerCount": 0, "forkCount": 0}]
    quality_per_repo = [
        {
            "name": "a",
            "hasTests": True,
            "hasCI": True,
            "hasLintConfig": True,
            "docstringDensity": 0.9,
            "readmeLength": 500,
            "readmeHeaderCount": 3,
        }
    ]
    ranked = rr.rank_repositories(repos, quality_per_repo)
    reason = ranked[0]["reason"]
    for token in ("tests", "CI", "lint config", "documented functions", "structured README"):
        assert token in reason


def test_rank_repositories_skips_repos_missing_quality_data():
    repos = [{"name": "a"}, {"name": "unmatched"}]
    quality_per_repo = [
        {
            "name": "a",
            "hasTests": False,
            "hasCI": False,
            "hasLintConfig": False,
            "docstringDensity": None,
            "readmeLength": 0,
            "readmeHeaderCount": 0,
        }
    ]
    ranked = rr.rank_repositories(repos, quality_per_repo)
    assert [r["name"] for r in ranked] == ["a"]


def test_rank_repositories_empty_input_returns_empty_list():
    assert rr.rank_repositories([], []) == []
