"""GitHub GraphQL client — pulls profile, repos, languages, commit history, README,
manifest files, CI/lint/test markers, and a bounded sample of source files.

Rules.md §5: authenticated PAT only, prefer GraphQL batching, back off with
jitter on rate limits, cache upstream (handled by cache.py), never retry in a
tight loop.
"""

import asyncio
import random
import re
from typing import Any

import httpx

GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"

_PROFILE_AND_REPOS_QUERY = """
query ProfileAndRepos($login: String!, $reposCursor: String) {
  user(login: $login) {
    login
    name
    bio
    avatarUrl
    createdAt
    followers { totalCount }
    following { totalCount }
    repositories(
      first: 50
      after: $reposCursor
      ownerAffiliations: [OWNER]
      isFork: false
      orderBy: { field: PUSHED_AT, direction: DESC }
    ) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        description
        url
        stargazerCount
        forkCount
        createdAt
        pushedAt
        primaryLanguage { name }
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
          edges { size node { name } }
        }
        defaultBranchRef { name }
      }
    }
  }
}
"""

_README_ALIASES = ["readmeMd", "readmeLowerMd", "readmeTitleMd", "readmeNoExt", "readmeRst", "readmeMarkdown"]

_COMMIT_HISTORY_FIELDS = """
    defaultBranchRef {
      target {
        ... on Commit {
          history(first: 100, after: $commitsCursor) {
            totalCount
            pageInfo { hasNextPage endCursor }
            nodes {
              committedDate
              additions
              deletions
              messageHeadline
              author { name email user { login } }
            }
          }
        }
      }
    }
"""

# First page only: README aliases + commit history in one request. The
# README aliases are static (unaffected by $commitsCursor), so re-sending
# them on every pagination page would re-fetch the same blob repeatedly for
# no benefit — only the first non-empty alias is ever kept. Subsequent pages
# use _REPO_COMMITS_ONLY_QUERY instead, which omits them.
_REPO_DETAIL_QUERY = f"""
query RepoDetail($owner: String!, $name: String!, $commitsCursor: String) {{
  repository(owner: $owner, name: $name) {{
    readmeMd: object(expression: "HEAD:README.md") {{ ... on Blob {{ text }} }}
    readmeLowerMd: object(expression: "HEAD:readme.md") {{ ... on Blob {{ text }} }}
    readmeTitleMd: object(expression: "HEAD:Readme.md") {{ ... on Blob {{ text }} }}
    readmeNoExt: object(expression: "HEAD:README") {{ ... on Blob {{ text }} }}
    readmeRst: object(expression: "HEAD:README.rst") {{ ... on Blob {{ text }} }}
    readmeMarkdown: object(expression: "HEAD:README.markdown") {{ ... on Blob {{ text }} }}
{_COMMIT_HISTORY_FIELDS}
  }}
}}
"""

_REPO_COMMITS_ONLY_QUERY = f"""
query RepoCommitsOnly($owner: String!, $name: String!, $commitsCursor: String) {{
  repository(owner: $owner, name: $name) {{
{_COMMIT_HISTORY_FIELDS}
  }}
}}
"""


# Manifest files we fetch content for (skill/tech extraction — Phase 2).
_MANIFEST_PATHS = {
    "packageJson": "package.json",
    "requirementsTxt": "requirements.txt",
    "pyprojectToml": "pyproject.toml",
    "pipfile": "Pipfile",
    "setupPy": "setup.py",
    "gemfile": "Gemfile",
    "goMod": "go.mod",
    "cargoToml": "Cargo.toml",
    "pomXml": "pom.xml",
    "composerJson": "composer.json",
}

# Presence-only markers (code-quality proxies — Phase 2). Values are the
# category each alias feeds into.
_MARKER_PATHS = {
    "ciGithubWorkflows": (".github/workflows", "ci"),
    "ciTravis": (".travis.yml", "ci"),
    "ciCircle": (".circleci/config.yml", "ci"),
    "ciGitlab": (".gitlab-ci.yml", "ci"),
    "lintEslintJson": (".eslintrc.json", "lint"),
    "lintEslintJs": (".eslintrc.js", "lint"),
    "lintEslintYml": (".eslintrc.yml", "lint"),
    "lintEslintPlain": (".eslintrc", "lint"),
    "lintEslintFlatJs": ("eslint.config.js", "lint"),
    "lintEslintFlatMjs": ("eslint.config.mjs", "lint"),
    "lintEslintFlatCjs": ("eslint.config.cjs", "lint"),
    "lintFlake8": (".flake8", "lint"),
    "lintPylintrc": (".pylintrc", "lint"),
    "lintRuffToml": ("ruff.toml", "lint"),
    "lintPrettierrc": (".prettierrc", "lint"),
    "lintSetupCfg": ("setup.cfg", "lint"),
    "testsDir": ("tests", "test"),
    "testDir": ("test", "test"),
    "testsDunder": ("__tests__", "test"),
    "specDir": ("spec", "test"),
}

_LANGUAGE_EXTENSIONS: dict[str, tuple[str, ...]] = {
    "Python": (".py",),
    "JavaScript": (".js", ".jsx", ".mjs"),
    "TypeScript": (".ts", ".tsx"),
    "Java": (".java",),
    "Go": (".go",),
    "C++": (".cpp", ".cc", ".cxx", ".hpp"),
    "C": (".c", ".h"),
    "Ruby": (".rb",),
    "PHP": (".php",),
    "C#": (".cs",),
    "Rust": (".rs",),
}

_MAX_SAMPLE_SOURCE_FILES = 6

_FILES_QUERY = "query RepoFiles($owner: String!, $name: String!) {\n  repository(owner: $owner, name: $name) {\n" + "\n".join(
    f'    {alias}: object(expression: "HEAD:{path}") {{ ... on Blob {{ text }} }}'
    for alias, path in _MANIFEST_PATHS.items()
) + "\n" + "\n".join(
    f'    {alias}: object(expression: "HEAD:{path}") {{ __typename }}'
    for alias, (path, _category) in _MARKER_PATHS.items()
) + """
    rootTree: object(expression: "HEAD:") { ... on Tree { entries { name type } } }
    srcTree: object(expression: "HEAD:src") { ... on Tree { entries { name type } } }
  }
}
"""


def _safe_alias(path: str) -> str:
    return "f_" + re.sub(r"[^a-zA-Z0-9]", "_", path)


class GitHubUserNotFoundError(Exception):
    pass


class GitHubRateLimitError(Exception):
    pass


async def _backoff(attempt: int) -> None:
    delay = min(2**attempt, 30) + random.uniform(0, 1)
    await asyncio.sleep(delay)


class GitHubClient:
    def __init__(self, pat: str, max_repos: int = 30, max_commits_per_repo: int = 300):
        if not pat:
            raise ValueError("GitHub PAT is required")
        self._max_repos = max_repos
        self._max_commits = max_commits_per_repo
        self._concurrency = asyncio.Semaphore(5)
        self._client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {pat}",
                "User-Agent": "DevLens",
                "Accept": "application/vnd.github+json",
            },
            timeout=30.0,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        max_attempts = 5
        for attempt in range(max_attempts):
            response = await self._client.post(
                GITHUB_GRAPHQL_URL, json={"query": query, "variables": variables}
            )
            if response.status_code in (403, 429):
                await _backoff(attempt)
                continue
            response.raise_for_status()
            payload = response.json()
            errors = payload.get("errors")
            if errors:
                if any(e.get("type") == "RATE_LIMITED" for e in errors):
                    await _backoff(attempt)
                    continue
                if any(e.get("type") == "NOT_FOUND" for e in errors):
                    raise GitHubUserNotFoundError(errors[0].get("message", "user not found"))
                raise RuntimeError(f"GitHub GraphQL error: {errors}")
            return payload["data"]
        raise GitHubRateLimitError("GitHub rate limit exceeded after retries")

    async def _fetch_all_repos(self, username: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        repos: list[dict[str, Any]] = []
        cursor: str | None = None
        user_profile: dict[str, Any] | None = None
        while True:
            data = await self._graphql(
                _PROFILE_AND_REPOS_QUERY, {"login": username, "reposCursor": cursor}
            )
            user = data["user"]
            if user is None:
                raise GitHubUserNotFoundError(f"GitHub user '{username}' not found")
            if user_profile is None:
                user_profile = {
                    "login": user["login"],
                    "name": user["name"],
                    "bio": user["bio"],
                    "avatarUrl": user["avatarUrl"],
                    "createdAt": user["createdAt"],
                    "followers": user["followers"]["totalCount"],
                    "following": user["following"]["totalCount"],
                    "publicRepoCount": user["repositories"]["totalCount"],
                }
            repos.extend(user["repositories"]["nodes"])
            page_info = user["repositories"]["pageInfo"]
            if not page_info["hasNextPage"] or len(repos) >= self._max_repos:
                break
            cursor = page_info["endCursor"]
        assert user_profile is not None
        return user_profile, repos[: self._max_repos]

    async def _fetch_repo_detail(self, owner: str, name: str) -> dict[str, Any]:
        async with self._concurrency:
            try:
                commits: list[dict[str, Any]] = []
                cursor: str | None = None
                readme_text: str | None = None
                first_page = True
                while True:
                    query = _REPO_DETAIL_QUERY if first_page else _REPO_COMMITS_ONLY_QUERY
                    data = await self._graphql(
                        query,
                        {"owner": owner, "name": name, "commitsCursor": cursor},
                    )
                    repo = data.get("repository")
                    if repo is None:
                        return {"commitHistory": [], "readme": None, "error": "repository not found"}
                    if first_page:
                        for alias in _README_ALIASES:
                            blob = repo.get(alias)
                            if blob and blob.get("text"):
                                readme_text = blob["text"]
                                break
                        first_page = False
                    branch_ref = repo.get("defaultBranchRef")
                    if not branch_ref or not branch_ref.get("target"):
                        break
                    history = branch_ref["target"]["history"]
                    commits.extend(history["nodes"])
                    page_info = history["pageInfo"]
                    if not page_info["hasNextPage"] or len(commits) >= self._max_commits:
                        break
                    cursor = page_info["endCursor"]
                return {"commitHistory": commits[: self._max_commits], "readme": readme_text}
            except Exception as exc:
                # Partial-data degradation per Rules.md §6 — one repo failing
                # must not fail the whole analysis.
                return {"commitHistory": [], "readme": None, "error": str(exc)}

    def _pick_sample_paths(
        self,
        root_entries: list[dict[str, Any]],
        src_entries: list[dict[str, Any]],
        primary_language: str | None,
    ) -> list[str]:
        extensions = _LANGUAGE_EXTENSIONS.get(primary_language or "", ())
        if not extensions:
            return []
        candidates: list[str] = []
        for prefix, entries in (("", root_entries), ("src/", src_entries)):
            for entry in entries:
                if entry.get("type") != "blob":
                    continue
                name = entry.get("name", "")
                if name.endswith(extensions):
                    candidates.append(f"{prefix}{name}")
        return candidates[:_MAX_SAMPLE_SOURCE_FILES]

    async def _fetch_sample_sources(
        self, owner: str, name: str, paths: list[str]
    ) -> list[dict[str, Any]]:
        if not paths:
            return []
        aliases = {_safe_alias(p): p for p in paths}
        query = (
            "query RepoSources($owner: String!, $name: String!) {\n"
            "  repository(owner: $owner, name: $name) {\n"
            + "\n".join(
                f'    {alias}: object(expression: "HEAD:{path}") {{ ... on Blob {{ text }} }}'
                for alias, path in aliases.items()
            )
            + "\n  }\n}\n"
        )
        data = await self._graphql(query, {"owner": owner, "name": name})
        repo = data.get("repository") or {}
        sources = []
        for alias, path in aliases.items():
            blob = repo.get(alias)
            if blob and blob.get("text") is not None:
                sources.append({"path": path, "text": blob["text"]})
        return sources

    async def _fetch_repo_files(self, owner: str, name: str, primary_language: str | None) -> dict[str, Any]:
        async with self._concurrency:
            try:
                data = await self._graphql(_FILES_QUERY, {"owner": owner, "name": name})
                repo = data.get("repository")
                if repo is None:
                    return {"manifests": {}, "markers": {}, "sampledSourceFiles": [], "error": "repository not found"}

                manifests = {
                    path: repo[alias]["text"]
                    for alias, path in _MANIFEST_PATHS.items()
                    if repo.get(alias) and repo[alias].get("text") is not None
                }
                markers: dict[str, list[str]] = {"ci": [], "lint": [], "test": []}
                for alias, (path, category) in _MARKER_PATHS.items():
                    if repo.get(alias) is not None:
                        markers[category].append(path)

                root_entries = ((repo.get("rootTree") or {}).get("entries")) or []
                src_entries = ((repo.get("srcTree") or {}).get("entries")) or []
                sample_paths = self._pick_sample_paths(root_entries, src_entries, primary_language)
                sampled = await self._fetch_sample_sources(owner, name, sample_paths)

                return {"manifests": manifests, "markers": markers, "sampledSourceFiles": sampled}
            except Exception as exc:
                return {"manifests": {}, "markers": {}, "sampledSourceFiles": [], "error": str(exc)}

    async def pull_raw_data(self, username: str) -> dict[str, Any]:
        profile, repos = await self._fetch_all_repos(username)
        details = await asyncio.gather(
            *(self._fetch_repo_detail(profile["login"], repo["name"]) for repo in repos)
        )
        files = await asyncio.gather(
            *(
                self._fetch_repo_files(
                    profile["login"], repo["name"], (repo.get("primaryLanguage") or {}).get("name")
                )
                for repo in repos
            )
        )
        for repo, detail, file_data in zip(repos, details, files):
            repo.update(detail)
            repo.update(file_data)
        return {"profile": profile, "repositories": repos}
