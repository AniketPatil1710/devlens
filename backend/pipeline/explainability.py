"""Feature attribution per dimension score (Phase 5 build item).

Deliberately not SHAP (Rules.md §4: don't add it "to look impressive" when
not needed for the current phase). Every scoring.py formula is a stated,
deterministic weighted sum — SHAP exists to explain opaque models, and there
is nothing opaque here to explain. This is direct feature-contribution
listing, built from the exact weighted-point values scoring.py already
computes (weightedContributions / pointContribution) — not an approximation
reconstructed after the fact.
"""

from typing import Any


def attribute_dimension(dimension_name: str, score_result: dict[str, Any]) -> dict[str, Any]:
    score = score_result["score"]

    if dimension_name == "technicalDepth":
        factors = [
            {"factor": s["skill"], "pointContribution": s["pointContribution"]}
            for s in score_result.get("topContributingSkills", [])
        ]
    else:
        contributions = score_result.get("weightedContributions", {})
        factors = [{"factor": k, "pointContribution": v} for k, v in contributions.items()]

    factors.sort(key=lambda f: -f["pointContribution"])
    for f in factors:
        f["shareOfScore"] = round(f["pointContribution"] / score, 4) if score > 0 else None

    result = {
        "dimension": dimension_name,
        "score": score,
        "formula": score_result.get("formula"),
        "factors": factors,
    }
    if score_result.get("note"):
        result["note"] = score_result["note"]
    return result


def attribute_all_dimensions(scores: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {name: attribute_dimension(name, result) for name, result in scores.items()}
