"""Cosine-similarity role-match scores against the Phase 2.5 curated role vectors.

Rules.md §7: a role-match percentage is a similarity score against a stated,
curated reference vector — never a guarantee of fit. Pure function of
(skills, role vectors) so results are reproducible (Phase 3 acceptance check).
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

_ROLE_VECTORS_PATH = Path(__file__).resolve().parent.parent / "taxonomy" / "role_vectors.json"
_DEV_VECTOR_REPO_CAP = 5  # a skill seen in this many repos or more gets full confidence weight (1.0)


@lru_cache(maxsize=1)
def load_role_vectors() -> dict[str, Any]:
    with open(_ROLE_VECTORS_PATH, encoding="utf-8") as f:
        return json.load(f)


def build_developer_vector(skills: list[dict[str, Any]]) -> dict[str, float]:
    return {s["skill"]: min(s["repoCount"], _DEV_VECTOR_REPO_CAP) / _DEV_VECTOR_REPO_CAP for s in skills}


def cosine_similarity(a: dict[str, float], b: dict[str, float]) -> float:
    keys = set(a) | set(b)
    if not keys:
        return 0.0
    dot = sum(a.get(k, 0.0) * b.get(k, 0.0) for k in keys)
    norm_a = sum(v * v for v in a.values()) ** 0.5
    norm_b = sum(v * v for v in b.values()) ** 0.5
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def compute_role_matches(skills: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dev_vector = build_developer_vector(skills)
    role_data = load_role_vectors()

    if not dev_vector:
        return [
            {
                "role": role,
                "matchPercent": 0.0,
                "matchingSkills": [],
                "note": "no extracted skills to compare",
            }
            for role in role_data["roles"]
        ]

    results = []
    for role, data in role_data["roles"].items():
        role_vector = data["skills"]
        similarity = cosine_similarity(dev_vector, role_vector)
        overlap = sorted(
            (
                {"skill": skill, "developerWeight": dev_vector[skill], "roleWeight": role_vector[skill]}
                for skill in dev_vector
                if skill in role_vector
            ),
            key=lambda x: -(x["developerWeight"] * x["roleWeight"]),
        )
        results.append(
            {
                "role": role,
                "matchPercent": round(similarity * 100, 1),
                "matchingSkills": overlap[:8],
                "disclosure": "Similarity to a curated reference vector, not a guarantee of fit (Rules.md §7).",
            }
        )
    return sorted(results, key=lambda r: -r["matchPercent"])
