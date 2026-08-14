"""LLM narrative layer (OpenAI API) — Rules.md §3: used only to turn pipeline
evidence/inference into readable prose. Never a source of a score, ranking,
or skill classification, and never given open-ended "analyze this profile"
prompting — only the pipeline's own JSON output as grounding.

Every numeric claim in the model's output is validated against that JSON
before display; a claim that doesn't match is stripped, never silently
corrected to the "right" number (Rules.md §3). Rules.md §6: an LLM call
failure falls back to a pipeline-only report rather than blocking the
response — see generate_narrative's except branch.
"""

import json
import re
from typing import Any

from openai import OpenAI

_MODEL = "gpt-4o-mini"
_MAX_TOKENS = 1024

_SYSTEM_PROMPT = """You are the narrative-explanation layer of DevLens, a developer-analysis tool.

You will be given ONLY a JSON object containing numbers and evidence a separate, deterministic pipeline already computed about one developer's public GitHub activity. Your job is to turn that JSON into 2-4 short paragraphs of plain-language narrative explaining what it shows.

Strict rules:
- Every number you state (a score, a percentage, a count) MUST come directly from the JSON you were given. Never compute, estimate, round differently, or invent a number that isn't literally present in the JSON.
- If the JSON shows sparse or missing data for something, say so plainly ("limited data available for X") rather than filling the gap with a plausible-sounding claim.
- Never state or imply a judgment about the developer's intelligence, personality, or general hiring suitability.
- Never claim a role-match percentage is a guarantee of fit — describe it only as a similarity to a reference profile.
- Do not invent job-market statistics, benchmarks, or comparisons to other developers that aren't in the JSON.
- Write for the developer reading their own report: clear, factual, neutral in tone."""


# No leading sign: every pipeline number in this domain (scores, percentages,
# counts) is non-negative, so a leading "-?" only invited false positives —
# e.g. it read the "-42" in a username like "brand-new-dev-42" as a claimed
# negative number. The lookbehinds/lookahead exclude digits embedded in an
# identifier (a username, a repo name, a model name like "gpt-4o") rather
# than stated as a data claim: "user42", "dev-42", and "gpt-4o" are all
# skipped, while "score of 4.4" and "2.1% similarity" still match.
# (?<!\d) matters even after the letter/letter-hyphen exclusions: without it,
# rejecting a match starting at the "4" of "dev-42" just makes re.finditer
# retry starting at the "2" — which has no letter immediately before it (the
# "4" is a digit, not a letter) — and "2" alone would slip through as a
# false claim. Blocking any start position preceded by another digit closes
# that gap.
_NUMBER_RE = re.compile(r"(?<!\d)(?<![A-Za-z])(?<![A-Za-z]-)\d[\d,]*(?:\.\d+)?(?![A-Za-z])")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_VERIFICATION_TOLERANCE = 1.0  # allows natural-language rounding (e.g. "46%" for 45.9)


def _build_user_message(pipeline_json: dict[str, Any]) -> str:
    return (
        "Here is the pipeline output for one developer. Write the narrative summary "
        "described in your instructions, grounded only in this data:\n\n"
        + json.dumps(pipeline_json, indent=2)
    )


def call_narrative_model(pipeline_json: dict[str, Any], api_key: str) -> str:
    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=_MODEL,
        max_tokens=_MAX_TOKENS,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_message(pipeline_json)},
        ],
    )
    return response.choices[0].message.content or ""


def collect_pipeline_numbers(data: Any, numbers: set[float] | None = None) -> set[float]:
    if numbers is None:
        numbers = set()
    if isinstance(data, bool):
        pass
    elif isinstance(data, (int, float)):
        numbers.add(round(float(data), 2))
    elif isinstance(data, dict):
        for v in data.values():
            collect_pipeline_numbers(v, numbers)
    elif isinstance(data, list):
        for v in data:
            collect_pipeline_numbers(v, numbers)
    return numbers


def extract_numeric_claims(text: str) -> list[float]:
    claims = []
    for match in _NUMBER_RE.finditer(text):
        token = match.group().replace(",", "")
        try:
            claims.append(float(token))
        except ValueError:
            continue
    return claims


def _is_verified(claim: float, pipeline_numbers: set[float]) -> bool:
    return any(abs(claim - p) <= _VERIFICATION_TOLERANCE for p in pipeline_numbers)


def validate_narrative(text: str, pipeline_json: dict[str, Any]) -> dict[str, Any]:
    """Rules.md §3: strip any numeric claim not present in the pipeline output —
    never silently correct it to the "right" number."""
    pipeline_numbers = collect_pipeline_numbers(pipeline_json)
    sentences = _SENTENCE_SPLIT_RE.split(text.strip()) if text.strip() else []

    kept_sentences = []
    stripped = []
    for sentence in sentences:
        claims = extract_numeric_claims(sentence)
        unverified = [c for c in claims if not _is_verified(c, pipeline_numbers)]
        if unverified:
            stripped.append({"sentence": sentence, "unverifiedNumbers": unverified})
            kept_sentences.append("[claim removed — could not be verified against pipeline data]")
        else:
            kept_sentences.append(sentence)

    return {
        "text": " ".join(kept_sentences),
        "stripped": stripped,
        "hadUnverifiedClaims": len(stripped) > 0,
    }


def generate_narrative(pipeline_json: dict[str, Any], api_key: str) -> dict[str, Any]:
    if not api_key:
        return {"text": None, "available": False, "note": "summary unavailable — no API key configured"}

    try:
        raw_text = call_narrative_model(pipeline_json, api_key)
    except Exception as exc:
        return {"text": None, "available": False, "note": f"summary unavailable — LLM call failed: {exc}"}

    validated = validate_narrative(raw_text, pipeline_json)
    return {
        "text": validated["text"],
        "available": True,
        "hadUnverifiedClaims": validated["hadUnverifiedClaims"],
        "strippedClaims": validated["stripped"],
    }
