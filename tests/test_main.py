import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.cache import ReportCache
from backend.github_client import GitHubRateLimitError, GitHubUserNotFoundError
from backend.llm import qa as qa_module

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def isolated_cache(tmp_path, monkeypatch):
    """Every test gets its own empty cache so tests can't see each other's data."""
    fresh_cache = ReportCache(str(tmp_path / "test.db"), freshness_hours=1.0)
    monkeypatch.setattr(main, "cache", fresh_cache)
    return fresh_cache


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """The Limiter's in-memory storage is shared module state (main.limiter),
    so without this every test in this file silently shares one call budget
    with every other — passing or failing depending on accumulated call
    count and test order, not on what each test actually checks."""
    main.limiter.reset()
    yield
    main.limiter.reset()


class _FakeGitHubClient:
    """Stands in for GitHubClient so tests never make real network calls."""

    def __init__(self, pat, max_repos, max_commits_per_repo):
        self.aclosed = False

    async def pull_raw_data(self, username):
        return {"profile": {"login": username}, "repositories": []}

    async def aclose(self):
        self.aclosed = True


class _RaisingGitHubClient(_FakeGitHubClient):
    exception: Exception = RuntimeError("boom")

    async def pull_raw_data(self, username):
        raise self.exception


def _fake_compute_full_report(raw, *, openai_api_key):
    return {
        "evidence": {"profile": raw["profile"], "repositories": []},
        "inference": {"dimensionScores": {}},
        "explanation": {"available": False, "text": None, "note": "stub"},
    }


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("username", ["has spaces", "-leadinghyphen", "trailinghyphen-", "a" * 40, ""])
def test_analyze_rejects_malformed_username(username):
    response = client.get(f"/analyze/{username}" if username else "/analyze/")
    assert response.status_code in (400, 404)  # empty segment 404s at the routing layer, not ours
    if username:
        assert response.status_code == 400
        assert "not a valid GitHub username" in response.json()["detail"]


def test_analyze_cache_hit_returns_cached_report_without_calling_github(isolated_cache, monkeypatch):
    isolated_cache.set("cacheduser", {"evidence": {"profile": {"login": "cacheduser"}}, "inference": {}, "explanation": {}})

    def _fail_if_called(*args, **kwargs):
        raise AssertionError("GitHubClient should not be constructed on a cache hit")

    monkeypatch.setattr(main, "GitHubClient", _fail_if_called)

    response = client.get("/analyze/cacheduser")
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "cache"
    assert body["evidence"]["profile"]["login"] == "cacheduser"


def test_analyze_without_github_pat_returns_500(monkeypatch):
    monkeypatch.setattr(main.settings, "github_pat", "")
    response = client.get("/analyze/someuser")
    assert response.status_code == 500
    assert "GITHUB_PAT" in response.json()["detail"]


def test_analyze_user_not_found_returns_404(monkeypatch):
    monkeypatch.setattr(main.settings, "github_pat", "fake-pat")
    error_client = _RaisingGitHubClient
    error_client.exception = GitHubUserNotFoundError("no such user")
    monkeypatch.setattr(main, "GitHubClient", error_client)

    response = client.get("/analyze/nonexistentuser")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


def test_analyze_rate_limit_returns_429(monkeypatch):
    monkeypatch.setattr(main.settings, "github_pat", "fake-pat")
    error_client = _RaisingGitHubClient
    error_client.exception = GitHubRateLimitError("rate limited")
    monkeypatch.setattr(main, "GitHubClient", error_client)

    response = client.get("/analyze/someuser")
    assert response.status_code == 429


def test_analyze_generic_github_error_returns_502(monkeypatch):
    monkeypatch.setattr(main.settings, "github_pat", "fake-pat")
    error_client = _RaisingGitHubClient
    error_client.exception = RuntimeError("network exploded")
    monkeypatch.setattr(main, "GitHubClient", error_client)

    response = client.get("/analyze/someuser")
    assert response.status_code == 502


def test_analyze_success_path_caches_and_returns_report(isolated_cache, monkeypatch):
    monkeypatch.setattr(main.settings, "github_pat", "fake-pat")
    monkeypatch.setattr(main, "GitHubClient", _FakeGitHubClient)
    monkeypatch.setattr(main, "compute_full_report", _fake_compute_full_report)

    response = client.get("/analyze/freshuser")
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "github"
    assert body["evidence"]["profile"]["login"] == "freshuser"
    assert "pulledAt" in body

    # Second call should now hit the cache we just populated.
    monkeypatch.setattr(main, "GitHubClient", lambda *a, **k: (_ for _ in ()).throw(AssertionError("should use cache")))
    second = client.get("/analyze/freshuser")
    assert second.status_code == 200
    assert second.json()["source"] == "cache"


def test_analyze_pipeline_error_returns_500(monkeypatch):
    monkeypatch.setattr(main.settings, "github_pat", "fake-pat")
    monkeypatch.setattr(main, "GitHubClient", _FakeGitHubClient)

    def _raise(raw, *, openai_api_key):
        raise RuntimeError("pipeline exploded")

    monkeypatch.setattr(main, "compute_full_report", _raise)

    response = client.get("/analyze/someuser")
    assert response.status_code == 500
    assert "Pipeline error" in response.json()["detail"]


def test_ask_rejects_malformed_username():
    response = client.post("/analyze/has spaces/ask", json={"question": "hi"})
    assert response.status_code == 400


def test_ask_without_prior_analysis_returns_404():
    response = client.post("/analyze/neveranalyzed/ask", json={"question": "What is their score?"})
    assert response.status_code == 404
    assert "analyze" in response.json()["detail"].lower()


def test_ask_empty_question_is_rejected_by_validation():
    response = client.post("/analyze/someuser/ask", json={"question": ""})
    assert response.status_code == 422


def test_ask_with_prior_analysis_grounds_on_evidence_and_inference(isolated_cache, monkeypatch):
    isolated_cache.set(
        "answereduser",
        {
            "evidence": {"profile": {"login": "answereduser"}, "repositories": []},
            "inference": {"dimensionScores": {"technicalDepth": {"score": 50.0}}},
            "explanation": {"available": True, "text": "some narrative"},
        },
    )

    captured = {}

    def _fake_answer_question(report_json, question, api_key):
        captured["report_json"] = report_json
        captured["question"] = question
        return {"answer": "The score is 50.0.", "available": True, "hadUnverifiedClaims": False, "strippedClaims": []}

    monkeypatch.setattr(qa_module, "answer_question", _fake_answer_question)

    response = client.post("/analyze/answereduser/ask", json={"question": "What is their score?"})
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "The score is 50.0."
    assert captured["question"] == "What is their score?"
    # Grounded on evidence.profile + inference, not the prior explanation.
    assert captured["report_json"] == {
        "profile": {"login": "answereduser"},
        "inference": {"dimensionScores": {"technicalDepth": {"score": 50.0}}},
    }


def test_analyze_rate_limiting_blocks_after_limit_exceeded(monkeypatch):
    monkeypatch.setattr(main.settings, "rate_limit", "3/minute")

    responses = [client.get("/analyze/-malformed") for _ in range(5)]
    statuses = [r.status_code for r in responses]

    assert statuses[:3] == [400, 400, 400]  # under the limit — rejected by our validation, not the limiter
    assert statuses[3:] == [429, 429]  # over the limit — rejected by the limiter before our code runs


def test_rate_limit_error_has_consistent_detail_shape(monkeypatch):
    monkeypatch.setattr(main.settings, "rate_limit", "1/minute")

    client.get("/analyze/-malformed")
    response = client.get("/analyze/-malformed")

    assert response.status_code == 429
    assert "Rate limit exceeded" in response.json()["detail"]


def test_analyze_and_ask_have_independent_rate_limit_buckets(monkeypatch, isolated_cache):
    monkeypatch.setattr(main.settings, "rate_limit", "1/minute")
    monkeypatch.setattr(qa_module, "answer_question", lambda *a, **k: {"answer": "stub", "available": True})
    isolated_cache.set("someuser", {"evidence": {"profile": {"login": "someuser"}}, "inference": {}, "explanation": {}})

    analyze_response = client.get("/analyze/someuser")
    ask_response = client.post("/analyze/someuser/ask", json={"question": "hi"})

    # Both are the first call to their own route this test, so neither
    # should be blocked by the other route's already-spent budget.
    assert analyze_response.status_code != 429
    assert ask_response.status_code != 429
