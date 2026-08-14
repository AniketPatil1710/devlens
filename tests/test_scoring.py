import math

import pytest

from backend.pipeline import scoring


def test_score_technical_depth_weights_by_category_and_repo_count():
    skills = [
        {"skill": "Python", "category": "language", "repoCount": 10},
        {"skill": "PyTorch", "category": "ml", "repoCount": 3},
    ]
    # Python's repoCount of 10 implies at least 10 total repos; giving this
    # developer 20 total repos (repoCountFactor=1.0) isolates the per-skill
    # weighting math this test is actually about from the repo-count scale-down.
    result = scoring.score_technical_depth(skills, total_repos=20)
    # Python: min(10,5)*1.0=5.0, PyTorch: min(3,5)*1.5=4.5 -> weighted_total=9.5 -> score=9.5*2.2*1.0
    assert result["score"] == pytest.approx(20.9, abs=0.01)
    assert result["topContributingSkills"][0]["skill"] == "Python"
    assert result["repoCountFactor"] == pytest.approx(1.0)


def test_score_technical_depth_empty_skills_returns_zero():
    result = scoring.score_technical_depth([], total_repos=0)
    assert result["score"] == 0.0
    assert result["topContributingSkills"] == []


def test_score_technical_depth_caps_at_100():
    skills = [{"skill": f"Skill{i}", "category": "ml", "repoCount": 10} for i in range(20)]
    result = scoring.score_technical_depth(skills, total_repos=10)
    assert result["score"] == 100.0


def test_score_technical_depth_scales_down_for_developers_with_few_repos():
    # Same per-skill signal as the caps_at_100 case (weighted_total alone would
    # blow past the cap), but only 5 total repos -- not enough evidence yet to
    # justify a maxed-out score. Regression test for the real saturation bug
    # (a 5-repo account with a common ML toolchain scored 100 before this fix).
    skills = [{"skill": f"Skill{i}", "category": "ml", "repoCount": 5} for i in range(8)]
    result = scoring.score_technical_depth(skills, total_repos=5)
    # weighted_total = 8*5*1.5=60 -> *2.2=132 -> repoCountFactor=min(5/20,1)=0.25 -> 33.0
    assert result["score"] == pytest.approx(33.0)
    assert result["repoCountFactor"] == pytest.approx(0.25)
    assert result["capped"] is False


def test_score_engineering_activity_computes_weighted_average():
    activity_result = {"totalCommits": 100, "activeWeekRatio": 0.5, "giniWeeklyCommits": 0.4}
    result = scoring.score_engineering_activity(activity_result)
    # consistency=50, evenness=60, volume=20 -> 50*0.4 + 60*0.3 + 20*0.3 = 44.0
    assert result["score"] == pytest.approx(44.0)
    assert result["breakdown"]["consistency"] == 50.0
    assert result["breakdown"]["evenness"] == 60.0
    assert result["breakdown"]["volume"] == 20.0


def test_score_engineering_activity_no_commits_returns_zero_with_note():
    result = scoring.score_engineering_activity({"totalCommits": 0, "note": "no commit history available"})
    assert result["score"] == 0.0
    assert "note" in result


def test_score_code_quality_computes_weighted_average():
    quality_result = {
        "repoCount": 2,
        "testCoverageRatio": 0.5,
        "ciCoverageRatio": 1.0,
        "lintCoverageRatio": 0.0,
        "avgDocstringDensity": 0.6,
        "docstringSampledRepoCount": 1,
        "perRepo": [
            {"readmeLength": 300, "readmeHeaderCount": 2},
            {"readmeLength": 50, "readmeHeaderCount": 0},
        ],
    }
    result = scoring.score_code_quality(quality_result)
    # test=50*0.3=15, ci=100*0.25=25, lint=0, docstring=60*0.15=9, readme=50*0.1=5 -> 54.0
    assert result["score"] == pytest.approx(54.0)
    assert result["breakdown"]["readme"] == 50.0


def test_score_code_quality_no_repos_returns_zero():
    result = scoring.score_code_quality({"repoCount": 0})
    assert result["score"] == 0.0
    assert "note" in result


def test_score_code_quality_flags_when_no_docstrings_sampled():
    quality_result = {
        "repoCount": 1,
        "testCoverageRatio": 0,
        "ciCoverageRatio": 0,
        "lintCoverageRatio": 0,
        "avgDocstringDensity": None,
        "docstringSampledRepoCount": 0,
        "perRepo": [{"readmeLength": 0, "readmeHeaderCount": 0}],
    }
    result = scoring.score_code_quality(quality_result)
    assert "note" in result


def test_score_collaboration_detects_multi_contributor_repos():
    repos = [
        {
            "name": "a",
            "commitHistory": [
                {"author": {"user": {"login": "dev1"}}},
                {"author": {"user": {"login": "dev2"}}},
            ],
        },
        {"name": "b", "commitHistory": [{"author": {"user": {"login": "dev1"}}}]},
    ]
    profile = {"followers": 25}
    result = scoring.score_collaboration(repos, profile)
    # multiContribRatio=0.5 -> 0.5*100*0.7=35, followers=min(25/50,1)=0.5 -> 0.5*100*0.3=15 -> 50.0
    assert result["score"] == pytest.approx(50.0)
    assert result["breakdown"]["multiContributorRepos"] == ["a"]
    assert "limitation" in result


def test_score_collaboration_empty_repos_returns_zero_with_limitation_note():
    result = scoring.score_collaboration([], {"followers": 0})
    assert result["score"] == 0.0
    assert "limitation" in result


def test_score_collaboration_handles_commits_with_no_linked_user():
    repos = [{"name": "a", "commitHistory": [{"author": {"name": "Someone", "user": None}}]}]
    result = scoring.score_collaboration(repos, {})
    assert result["score"] == pytest.approx(0.0)


def test_score_project_impact_uses_log_scale():
    repos = [{"name": "a", "stargazerCount": 10, "forkCount": 5}, {"name": "b", "stargazerCount": 0, "forkCount": 0}]
    result = scoring.score_project_impact(repos)
    expected = round(min(100.0, 20 * math.log1p(10 + 2 * 5)), 1)
    assert result["score"] == pytest.approx(expected)
    assert result["breakdown"]["totalStars"] == 10
    assert result["breakdown"]["totalForks"] == 5


def test_score_project_impact_empty_repos_returns_zero():
    result = scoring.score_project_impact([])
    assert result["score"] == 0.0


def test_score_project_impact_caps_at_100_for_viral_repo():
    repos = [{"name": "a", "stargazerCount": 100_000, "forkCount": 10_000}]
    result = scoring.score_project_impact(repos)
    assert result["score"] == 100.0


def test_compute_dimension_scores_returns_five_unaggregated_dimensions():
    result = scoring.compute_dimension_scores(
        repos=[],
        profile={"followers": 0},
        skills=[],
        activity_result={"totalCommits": 0, "note": "no commit history available"},
        quality_result={"repoCount": 0},
    )
    assert set(result.keys()) == {
        "technicalDepth",
        "engineeringActivity",
        "codeQuality",
        "collaboration",
        "projectImpact",
    }
    # Rules.md §2 — no composite/overall score key anywhere in the output.
    assert "overall" not in result
    assert "overallScore" not in result
