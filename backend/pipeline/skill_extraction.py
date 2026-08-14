"""Skill/tech extraction: manifests, imports-via-dependencies, file extensions → normalized taxonomy.

Rules.md §1: raw manifest tokens are evidence; the normalized skill list below
is inference computed from that evidence, and every entry cites which repo/file
it came from. This module never guesses — a manifest it can't parse yields no
tokens rather than a fabricated one (Rules.md §8: must degrade gracefully).
"""

import json
import re
import tomllib
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from typing import Any

_TAXONOMY_PATH = Path(__file__).resolve().parent.parent / "taxonomy" / "skills.json"


@lru_cache(maxsize=1)
def load_taxonomy() -> dict[str, dict[str, str]]:
    with open(_TAXONOMY_PATH, encoding="utf-8") as f:
        return json.load(f)


def _strip_version(spec: str) -> str:
    return re.split(r"[<>=!~\[\s;]", spec.strip(), maxsplit=1)[0].strip()


def parse_package_json(text: str) -> list[str]:
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return []
    tokens: list[str] = []
    for field in ("dependencies", "devDependencies"):
        deps = data.get(field)
        if isinstance(deps, dict):
            tokens.extend(deps.keys())
    return tokens


def parse_requirements_txt(text: str) -> list[str]:
    tokens = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        name = _strip_version(line)
        if name:
            tokens.append(name)
    return tokens


def parse_pyproject_toml(text: str) -> list[str]:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return []
    tokens: list[str] = []
    project_deps = data.get("project", {}).get("dependencies", [])
    if isinstance(project_deps, list):
        tokens.extend(_strip_version(d) for d in project_deps if isinstance(d, str))
    poetry = data.get("tool", {}).get("poetry", {})
    for section in ("dependencies", "dev-dependencies"):
        deps = poetry.get(section, {})
        if isinstance(deps, dict):
            tokens.extend(k for k in deps.keys() if k.lower() != "python")
    return tokens


def parse_pipfile(text: str) -> list[str]:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return []
    tokens: list[str] = []
    for section in ("packages", "dev-packages"):
        deps = data.get(section, {})
        if isinstance(deps, dict):
            tokens.extend(deps.keys())
    return tokens


def parse_setup_py(text: str) -> list[str]:
    match = re.search(r"install_requires\s*=\s*\[(.*?)\]", text, re.DOTALL)
    if not match:
        return []
    return [_strip_version(t) for t in re.findall(r"""["']([^"']+)["']""", match.group(1))]


def parse_gemfile(text: str) -> list[str]:
    return re.findall(r"""gem\s+["']([\w.\-]+)["']""", text)


def parse_go_mod(text: str) -> list[str]:
    match = re.search(r"require\s*\((.*?)\)", text, re.DOTALL)
    body = match.group(1) if match else text
    tokens = []
    for line in body.splitlines():
        line = line.strip()
        m = re.match(r"^([\w.\-/]+)\s+v[\w.\-+]+", line)
        if m:
            tokens.append(m.group(1))
    return tokens


def parse_cargo_toml(text: str) -> list[str]:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return []
    deps = data.get("dependencies", {})
    return list(deps.keys()) if isinstance(deps, dict) else []


def parse_pom_xml(text: str) -> list[str]:
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return []
    tokens = []
    for el in root.iter():
        if el.tag.endswith("artifactId") and el.text:
            tokens.append(el.text.strip())
    return tokens


def parse_composer_json(text: str) -> list[str]:
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return []
    tokens = []
    for field in ("require", "require-dev"):
        deps = data.get(field)
        if isinstance(deps, dict):
            tokens.extend(k for k in deps.keys() if k.lower() != "php")
    return tokens


_MANIFEST_PARSERS = {
    "package.json": parse_package_json,
    "requirements.txt": parse_requirements_txt,
    "pyproject.toml": parse_pyproject_toml,
    "Pipfile": parse_pipfile,
    "setup.py": parse_setup_py,
    "Gemfile": parse_gemfile,
    "go.mod": parse_go_mod,
    "Cargo.toml": parse_cargo_toml,
    "pom.xml": parse_pom_xml,
    "composer.json": parse_composer_json,
}


def extract_repo_skills(repo: dict[str, Any]) -> dict[str, Any]:
    """Extract normalized skills for a single repo. Evidence-cited, never fabricated."""
    raw_tokens: list[tuple[str, str]] = []

    manifests = repo.get("manifests") or {}
    for path, text in manifests.items():
        parser = _MANIFEST_PARSERS.get(path)
        if not parser or not isinstance(text, str):
            continue
        try:
            raw_tokens.extend((token, path) for token in parser(text))
        except Exception:
            # A malformed manifest yields no tokens rather than crashing the pipeline.
            continue

    for edge in (repo.get("languages") or {}).get("edges", []):
        name = (edge.get("node") or {}).get("name")
        if name:
            raw_tokens.append((name, "languages"))
    primary = (repo.get("primaryLanguage") or {}).get("name")
    if primary:
        raw_tokens.append((primary, "primaryLanguage"))

    taxonomy = load_taxonomy()
    normalized: dict[str, dict[str, Any]] = {}
    for token, source in raw_tokens:
        entry = taxonomy.get(token.strip().lower())
        if entry is None:
            continue
        skill = entry["name"]
        if skill not in normalized:
            normalized[skill] = {"skill": skill, "category": entry["category"], "evidence": []}
        normalized[skill]["evidence"].append({"repo": repo.get("name"), "source": source, "rawToken": token})

    return {"rawTokenCount": len(raw_tokens), "skills": list(normalized.values())}


def extract_developer_skills(repos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate normalized skills across all of a developer's repos."""
    aggregated: dict[str, dict[str, Any]] = {}
    for repo in repos:
        for item in extract_repo_skills(repo)["skills"]:
            name = item["skill"]
            if name not in aggregated:
                aggregated[name] = {
                    "skill": name,
                    "category": item["category"],
                    "repoCount": 0,
                    "evidence": [],
                }
            aggregated[name]["repoCount"] += 1
            aggregated[name]["evidence"].extend(item["evidence"])
    return sorted(aggregated.values(), key=lambda x: (-x["repoCount"], x["skill"]))
