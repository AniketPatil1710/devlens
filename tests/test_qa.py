from backend.llm import qa

_REPORT = {
    "profile": {"login": "testuser", "followers": 5},
    "inference": {
        "dimensionScores": {"technicalDepth": {"score": 84.0}},
        "roleMatches": [{"role": "Data Scientist", "matchPercent": 45.9}],
    },
}


def test_answer_question_empty_question_is_unavailable():
    result = qa.answer_question(_REPORT, "   ", api_key="fake-key")
    assert result["available"] is False
    assert result["answer"] is None


def test_answer_question_no_api_key_is_unavailable():
    result = qa.answer_question(_REPORT, "What is their technical depth score?", api_key="")
    assert result["available"] is False


def test_answer_question_llm_failure_falls_back_gracefully(monkeypatch):
    def _raise(*args, **kwargs):
        raise RuntimeError("simulated API outage")

    monkeypatch.setattr(qa, "call_qa_model", _raise)
    result = qa.answer_question(_REPORT, "What is their technical depth score?", api_key="fake-key")
    assert result["available"] is False
    assert "simulated API outage" in result["note"]


def test_answer_question_success_returns_grounded_answer(monkeypatch):
    def _fake_call(report_json, question, api_key):
        return "Their technical depth score is 84.0."

    monkeypatch.setattr(qa, "call_qa_model", _fake_call)
    result = qa.answer_question(_REPORT, "What is their technical depth score?", api_key="fake-key")
    assert result["available"] is True
    assert result["hadUnverifiedClaims"] is False
    assert "84.0" in result["answer"]


def test_answer_question_strips_fabricated_number(monkeypatch):
    def _fake_call(report_json, question, api_key):
        return "They have contributed to over 500 open source projects."

    monkeypatch.setattr(qa, "call_qa_model", _fake_call)
    result = qa.answer_question(_REPORT, "How many projects have they contributed to?", api_key="fake-key")
    assert result["available"] is True
    assert result["hadUnverifiedClaims"] is True
    assert "500" not in result["answer"]
    assert "[claim removed" in result["answer"]


def test_build_user_message_includes_question_and_report():
    message = qa._build_user_message(_REPORT, "What roles does this person match well?")
    assert "What roles does this person match well?" in message
    assert "45.9" in message
