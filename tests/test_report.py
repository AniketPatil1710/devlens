from backend.llm import narrative as nar
from backend.pipeline import report

_FAKE_RAW = {
    "profile": {
        "login": "testuser",
        "name": "Test User",
        "followers": 5,
        "publicRepoCount": 1,
    },
    "repositories": [
        {
            "name": "demo-repo",
            "description": "A demo repo",
            "url": "https://github.com/testuser/demo-repo",
            "stargazerCount": 12,
            "forkCount": 2,
            "createdAt": "2024-01-01T00:00:00Z",
            "pushedAt": "2026-01-01T00:00:00Z",
            "primaryLanguage": {"name": "Python"},
            "languages": {"edges": [{"size": 100, "node": {"name": "Python"}}]},
            "manifests": {"requirements.txt": "fastapi\npandas\n"},
            "markers": {"test": ["tests"], "ci": ["ci.yml"], "lint": []},
            "readme": "# Demo\n\nSome docs.\n",
            "commitHistory": [
                {"committedDate": "2026-01-01T00:00:00Z", "author": {"user": {"login": "testuser"}}},
                {"committedDate": "2026-01-08T00:00:00Z", "author": {"user": {"login": "testuser"}}},
            ],
            "sampledSourceFiles": [],
        }
    ],
}


def _fake_call_narrative_model(pipeline_json, api_key):
    return "This developer shows a technical depth score consistent with the pipeline output."


def test_compute_full_report_separates_evidence_inference_explanation(monkeypatch):
    monkeypatch.setattr(nar, "call_narrative_model", _fake_call_narrative_model)
    result = report.compute_full_report(_FAKE_RAW, openai_api_key="fake-key")
    assert set(result.keys()) == {"evidence", "inference", "explanation"}


def test_compute_full_report_evidence_trims_heavy_raw_fields():
    result = report.compute_full_report(_FAKE_RAW, openai_api_key="")
    repo_evidence = result["evidence"]["repositories"][0]
    assert repo_evidence["name"] == "demo-repo"
    assert repo_evidence["stargazerCount"] == 12
    assert "commitHistory" not in repo_evidence
    assert "manifests" not in repo_evidence
    assert "sampledSourceFiles" not in repo_evidence


def test_compute_full_report_inference_has_all_five_dimension_scores():
    result = report.compute_full_report(_FAKE_RAW, openai_api_key="")
    scores = result["inference"]["dimensionScores"]
    assert set(scores.keys()) == {
        "technicalDepth",
        "engineeringActivity",
        "codeQuality",
        "collaboration",
        "projectImpact",
    }


def test_compute_full_report_inference_drops_heavy_per_repo_quality_dump():
    result = report.compute_full_report(_FAKE_RAW, openai_api_key="")
    assert "perRepo" not in result["inference"]["codeQuality"]


def test_compute_full_report_includes_role_matches_and_ranking_and_timeline():
    result = report.compute_full_report(_FAKE_RAW, openai_api_key="")
    inference = result["inference"]
    assert len(inference["roleMatches"]) == 4
    assert inference["repoRanking"][0]["name"] == "demo-repo"
    assert "commitFrequencyByMonth" in inference["timeline"]


def test_compute_full_report_explanation_unavailable_without_api_key():
    result = report.compute_full_report(_FAKE_RAW, openai_api_key="")
    assert result["explanation"]["available"] is False


def test_compute_full_report_explanation_uses_narrative_layer(monkeypatch):
    monkeypatch.setattr(nar, "call_narrative_model", _fake_call_narrative_model)
    result = report.compute_full_report(_FAKE_RAW, openai_api_key="fake-key")
    assert result["explanation"]["available"] is True
    assert "technical depth" in result["explanation"]["text"]


def test_compute_full_report_handles_developer_with_no_repos():
    raw = {"profile": {"login": "empty-user", "followers": 0, "publicRepoCount": 0}, "repositories": []}
    result = report.compute_full_report(raw, openai_api_key="")
    assert result["evidence"]["repositories"] == []
    assert result["inference"]["dimensionScores"]["technicalDepth"]["score"] == 0.0
    assert len(result["inference"]["roleMatches"]) == 4
