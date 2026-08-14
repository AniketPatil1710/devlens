"""Code-quality proxies: test dir presence, CI config, lint config, docstring
density, README length/structure.

Rules.md §8: must degrade gracefully on missing/malformed data — a repo with
no sampled source files or no README simply yields None/0 for that signal,
never a crash or a fabricated number.
"""

import json
import re
import tomllib
from typing import Any

_DEF_PATTERNS = {
    "Python": re.compile(r"^[ \t]*(?:async\s+)?(?:def|class)\s+\w+", re.MULTILINE),
    "JavaScript": re.compile(
        r"^[ \t]*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+\w+|"
        r"^[ \t]*(?:export\s+)?class\s+\w+",
        re.MULTILINE,
    ),
    "TypeScript": re.compile(
        r"^[ \t]*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+\w+|"
        r"^[ \t]*(?:export\s+)?class\s+\w+",
        re.MULTILINE,
    ),
}

_DOCSTRING_PATTERNS = {
    "Python": re.compile(r'(?:def|class)\s+\w+[^\n:]*:\s*\n[ \t]*("""|\'\'\')'),
    "JavaScript": re.compile(r"/\*\*[\s\S]*?\*/\s*\n[ \t]*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function|class)\s+\w+"),
    "TypeScript": re.compile(r"/\*\*[\s\S]*?\*/\s*\n[ \t]*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function|class)\s+\w+"),
}

_README_HEADER_RE = re.compile(r"^#{1,6}\s", re.MULTILINE)


def _has_marker(repo: dict[str, Any], category: str) -> bool:
    return bool((repo.get("markers") or {}).get(category))


def _has_embedded_lint_config(repo: dict[str, Any]) -> bool:
    """Lint config embedded inside a manifest rather than a standalone dotfile
    (e.g. package.json's "eslintConfig"/"xo" key, pyproject.toml's [tool.ruff])."""
    manifests = repo.get("manifests") or {}

    package_json = manifests.get("package.json")
    if package_json:
        try:
            data = json.loads(package_json)
            if any(key in data for key in ("eslintConfig", "xo", "prettier")):
                return True
        except (json.JSONDecodeError, TypeError):
            pass

    pyproject = manifests.get("pyproject.toml")
    if pyproject:
        try:
            data = tomllib.loads(pyproject)
            tool = data.get("tool", {})
            if any(key in tool for key in ("ruff", "black", "flake8", "isort", "pylint")):
                return True
        except tomllib.TOMLDecodeError:
            pass

    return False


def compute_repo_quality(repo: dict[str, Any]) -> dict[str, Any]:
    readme = repo.get("readme") or ""

    docstring_density = None
    sampled = repo.get("sampledSourceFiles") or []
    primary_language = (repo.get("primaryLanguage") or {}).get("name")
    def_pattern = _DEF_PATTERNS.get(primary_language or "")
    doc_pattern = _DOCSTRING_PATTERNS.get(primary_language or "")
    if sampled and def_pattern and doc_pattern:
        total_defs = sum(len(def_pattern.findall(f.get("text") or "")) for f in sampled)
        total_documented = sum(len(doc_pattern.findall(f.get("text") or "")) for f in sampled)
        if total_defs > 0:
            docstring_density = round(min(total_documented / total_defs, 1.0), 4)

    return {
        "name": repo.get("name"),
        "hasTests": _has_marker(repo, "test"),
        "hasCI": _has_marker(repo, "ci"),
        "hasLintConfig": _has_marker(repo, "lint") or _has_embedded_lint_config(repo),
        "readmeLength": len(readme),
        "readmeHeaderCount": len(_README_HEADER_RE.findall(readme)),
        "readmeCodeBlockCount": readme.count("```") // 2,
        "docstringDensity": docstring_density,
        "sampledSourceFileCount": len(sampled),
    }


def compute_developer_code_quality(repos: list[dict[str, Any]]) -> dict[str, Any]:
    per_repo = [compute_repo_quality(r) for r in repos]
    n = len(per_repo)
    if n == 0:
        return {
            "repoCount": 0,
            "testCoverageRatio": 0.0,
            "ciCoverageRatio": 0.0,
            "lintCoverageRatio": 0.0,
            "avgReadmeLength": 0.0,
            "avgDocstringDensity": None,
            "docstringSampledRepoCount": 0,
            "perRepo": [],
        }

    density_values = [r["docstringDensity"] for r in per_repo if r["docstringDensity"] is not None]
    return {
        "repoCount": n,
        "testCoverageRatio": round(sum(r["hasTests"] for r in per_repo) / n, 4),
        "ciCoverageRatio": round(sum(r["hasCI"] for r in per_repo) / n, 4),
        "lintCoverageRatio": round(sum(r["hasLintConfig"] for r in per_repo) / n, 4),
        "avgReadmeLength": round(sum(r["readmeLength"] for r in per_repo) / n, 1),
        "avgDocstringDensity": round(sum(density_values) / len(density_values), 4) if density_values else None,
        "docstringSampledRepoCount": len(density_values),
        "perRepo": per_repo,
    }
