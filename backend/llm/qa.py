"""Scoped RAG assistant (PRD.md stretch goal, cut from Phase 6 for time,
built later on request): answers a follow-up question about a single
already-analyzed developer's report.

"Retrieval" here is trivial by design, not by omission — Phases.md scoped
this as "not general-purpose," and one developer's report is a few KB of
JSON already in hand, not a corpus that needs a vector index. The entire
report (minus the LLM-generated explanation, which isn't evidence/inference
to reason from) is passed as context, same as narrative.py's approach, and
answers are checked with the exact same validation machinery — Rules.md §3's
"never invent a number" rule doesn't stop applying just because the prompt
came from a user instead of being fixed.

Stateless by design: each question is answered independently, grounded fresh
in the report. No server-side conversation history — Rules.md's own
"don't design for hypothetical future requirements" cuts against adding
session/memory infrastructure a single-report Q&A tool doesn't need.
"""

import json
from typing import Any

from openai import OpenAI

from backend.llm.narrative import validate_narrative

_MODEL = "gpt-4o-mini"
_MAX_TOKENS = 512

_SYSTEM_PROMPT = """You are the follow-up-question assistant for DevLens, a developer-analysis tool.

You will be given a JSON report a separate, deterministic pipeline already computed about one developer's public GitHub activity, plus a question about that developer. Answer the question using ONLY the JSON you were given.

Strict rules:
- Every number you state (a score, a percentage, a count) MUST come directly from the JSON you were given. Never compute, estimate, or invent a number that isn't literally present in the JSON.
- If the JSON doesn't contain the information needed to answer, say so plainly ("The report doesn't include that") rather than guessing or answering from general knowledge.
- Never state or imply a judgment about the developer's intelligence, personality, or general hiring suitability.
- Never claim a role-match percentage is a guarantee of fit — describe it only as a similarity to a reference profile.
- Do not invent job-market statistics, benchmarks, or comparisons to other developers that aren't in the JSON.
- Answer directly and concisely — a sentence or two, not a full report."""


def _build_user_message(report_json: dict[str, Any], question: str) -> str:
    return (
        "Developer report (JSON):\n\n"
        + json.dumps(report_json, indent=2)
        + f"\n\nQuestion: {question}"
    )


def call_qa_model(report_json: dict[str, Any], question: str, api_key: str) -> str:
    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=_MODEL,
        max_tokens=_MAX_TOKENS,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_message(report_json, question)},
        ],
    )
    return response.choices[0].message.content or ""


def answer_question(report_json: dict[str, Any], question: str, api_key: str) -> dict[str, Any]:
    if not question.strip():
        return {"answer": None, "available": False, "note": "no question provided"}

    if not api_key:
        return {"answer": None, "available": False, "note": "answer unavailable — no API key configured"}

    try:
        raw_text = call_qa_model(report_json, question, api_key)
    except Exception as exc:
        return {"answer": None, "available": False, "note": f"answer unavailable — LLM call failed: {exc}"}

    validated = validate_narrative(raw_text, report_json)
    return {
        "answer": validated["text"],
        "available": True,
        "hadUnverifiedClaims": validated["hadUnverifiedClaims"],
        "strippedClaims": validated["stripped"],
    }
