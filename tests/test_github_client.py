import asyncio

import httpx
import pytest

import backend.github_client as github_client_module
from backend.github_client import (
    GitHubClient,
    GitHubRateLimitError,
    GitHubUserNotFoundError,
    _REPO_COMMITS_ONLY_QUERY,
    _REPO_DETAIL_QUERY,
)


async def _no_sleep(attempt):
    return None


def _response(status_code=200, json_body=None):
    request = httpx.Request("POST", "https://api.github.com/graphql")
    return httpx.Response(status_code=status_code, json=json_body or {}, request=request)


def _client_with_post_sequence(responses):
    client = GitHubClient(pat="fake-pat")
    queue = list(responses)

    async def fake_post(url, json):
        return queue.pop(0)

    client._client.post = fake_post
    return client


def test_graphql_returns_data_on_immediate_success():
    client = _client_with_post_sequence([_response(200, {"data": {"ok": True}})])
    result = asyncio.run(client._graphql("query {}", {}))
    assert result == {"ok": True}


def test_graphql_retries_on_http_403_then_succeeds(monkeypatch):
    monkeypatch.setattr(github_client_module, "_backoff", _no_sleep)
    client = _client_with_post_sequence(
        [_response(403), _response(200, {"data": {"ok": True}})]
    )
    result = asyncio.run(client._graphql("query {}", {}))
    assert result == {"ok": True}


def test_graphql_retries_on_rate_limited_graphql_error_then_succeeds(monkeypatch):
    monkeypatch.setattr(github_client_module, "_backoff", _no_sleep)
    client = _client_with_post_sequence(
        [
            _response(200, {"errors": [{"type": "RATE_LIMITED", "message": "slow down"}]}),
            _response(200, {"data": {"ok": True}}),
        ]
    )
    result = asyncio.run(client._graphql("query {}", {}))
    assert result == {"ok": True}


def test_graphql_not_found_error_raises_user_not_found():
    client = _client_with_post_sequence(
        [_response(200, {"errors": [{"type": "NOT_FOUND", "message": "no such user"}]})]
    )
    with pytest.raises(GitHubUserNotFoundError):
        asyncio.run(client._graphql("query {}", {}))


def test_graphql_other_error_raises_runtime_error():
    client = _client_with_post_sequence(
        [_response(200, {"errors": [{"type": "SOMETHING_ELSE", "message": "oops"}]})]
    )
    with pytest.raises(RuntimeError):
        asyncio.run(client._graphql("query {}", {}))


def test_graphql_exhausting_retries_raises_rate_limit_error(monkeypatch):
    monkeypatch.setattr(github_client_module, "_backoff", _no_sleep)
    client = _client_with_post_sequence([_response(429)] * 5)
    with pytest.raises(GitHubRateLimitError):
        asyncio.run(client._graphql("query {}", {}))


def test_fetch_all_repos_stops_at_max_repos_without_overfetching(monkeypatch):
    # Regression test for the fixed overfetch bug: previously this stopped
    # only once len(repos) >= max_repos * 2, fetching a full extra page.
    client = GitHubClient(pat="fake-pat", max_repos=30)
    call_count = {"n": 0}

    async def fake_graphql(query, variables):
        call_count["n"] += 1
        page_repos = [{"name": f"repo-{i}"} for i in range(50)]
        return {
            "user": {
                "login": "someuser",
                "name": None,
                "bio": None,
                "avatarUrl": None,
                "createdAt": "2020-01-01T00:00:00Z",
                "followers": {"totalCount": 0},
                "following": {"totalCount": 0},
                "repositories": {
                    "totalCount": 100,
                    "pageInfo": {"hasNextPage": True, "endCursor": "cursor1"},
                    "nodes": page_repos,
                },
            }
        }

    monkeypatch.setattr(client, "_graphql", fake_graphql)
    profile, repos = asyncio.run(client._fetch_all_repos("someuser"))

    assert call_count["n"] == 1  # one 50-repo page already satisfies max_repos=30 — no second page
    assert len(repos) == 30  # truncated to max_repos


def test_fetch_repo_detail_switches_to_commits_only_query_after_first_page(monkeypatch):
    # Regression test for the fixed redundant-README-refetch bug.
    client = GitHubClient(pat="fake-pat", max_commits_per_repo=150)
    queries_seen = []

    def _commit_page(has_next, cursor):
        commits = [
            {"committedDate": "2026-01-01T00:00:00Z", "additions": 1, "deletions": 0, "messageHeadline": "x", "author": {}}
            for _ in range(100)
        ]
        return {
            "totalCount": 200,
            "pageInfo": {"hasNextPage": has_next, "endCursor": cursor},
            "nodes": commits,
        }

    async def fake_graphql(query, variables):
        queries_seen.append(query)
        is_first_page = variables["commitsCursor"] is None
        repo_data = {
            "defaultBranchRef": {
                "target": {"history": _commit_page(has_next=is_first_page, cursor="c1" if is_first_page else None)}
            }
        }
        if is_first_page:
            repo_data["readmeMd"] = {"text": "# Hello"}
            for alias in ("readmeLowerMd", "readmeTitleMd", "readmeNoExt", "readmeRst", "readmeMarkdown"):
                repo_data[alias] = None
        return {"repository": repo_data}

    monkeypatch.setattr(client, "_graphql", fake_graphql)
    result = asyncio.run(client._fetch_repo_detail("owner", "repo"))

    assert queries_seen == [_REPO_DETAIL_QUERY, _REPO_COMMITS_ONLY_QUERY]
    assert result["readme"] == "# Hello"
    assert len(result["commitHistory"]) == 150  # capped at max_commits_per_repo


def test_fetch_repo_detail_missing_repository_degrades_gracefully():
    client = GitHubClient(pat="fake-pat")

    async def fake_graphql(query, variables):
        return {"repository": None}

    client._graphql = fake_graphql
    result = asyncio.run(client._fetch_repo_detail("owner", "repo"))
    assert result == {"commitHistory": [], "readme": None, "error": "repository not found"}
