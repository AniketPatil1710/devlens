from backend.llm import narrative


def test_collect_pipeline_numbers_walks_nested_structure():
    data = {"scores": {"technicalDepth": {"score": 84.0}}, "matches": [{"matchPercent": 45.9}, {"matchPercent": 0.0}]}
    numbers = narrative.collect_pipeline_numbers(data)
    assert 84.0 in numbers
    assert 45.9 in numbers
    assert 0.0 in numbers


def test_collect_pipeline_numbers_ignores_booleans():
    numbers = narrative.collect_pipeline_numbers({"available": True, "count": 3})
    assert numbers == {3.0}


def test_extract_numeric_claims_parses_numbers_and_commas():
    claims = narrative.extract_numeric_claims("They have a score of 84.0 and 1,234 total commits.")
    assert 84.0 in claims
    assert 1234.0 in claims


def test_extract_numeric_claims_ignores_digits_embedded_in_identifiers():
    # Regression: a username like "brand-new-dev-42" was previously misread
    # as a claimed number -42, stripping an otherwise well-grounded sentence.
    claims = narrative.extract_numeric_claims(
        'The user "brand-new-dev-42" has a score of 4.4, similar to gpt-4o-mini and user42.'
    )
    assert 4.4 in claims
    assert -42.0 not in claims
    assert 42.0 not in claims
    assert 4.0 not in claims  # from "gpt-4o-mini"


def test_validate_narrative_keeps_verified_claims():
    pipeline = {"scores": {"technicalDepth": {"score": 84.0}}}
    text = "Their technical depth score is 84.0, reflecting broad tooling use."
    result = narrative.validate_narrative(text, pipeline)
    assert result["hadUnverifiedClaims"] is False
    assert "84.0" in result["text"]
    assert result["stripped"] == []


def test_validate_narrative_does_not_strip_sentences_over_a_username_with_digits():
    # Same regression as extract_numeric_claims, at the validate_narrative
    # level: a real GitHub username containing digits must not falsely
    # trigger the fabrication-stripping path.
    pipeline = {"username": "brand-new-dev-42", "scores": {"technicalDepth": {"score": 4.4}}}
    text = 'The user "brand-new-dev-42" has a technical depth score of 4.4.'
    result = narrative.validate_narrative(text, pipeline)
    assert result["hadUnverifiedClaims"] is False
    assert result["text"] == text


def test_validate_narrative_strips_unverified_claims_on_sparse_data():
    # Sparse pipeline: only one real number (a score of 12.0). A sentence
    # inventing an unrelated number (e.g. a fabricated commit count) must be
    # stripped rather than shown — this is Phase 5's acceptance check.
    pipeline = {"scores": {"engineeringActivity": {"score": 12.0, "note": "few commits available"}}}
    fabricated_text = (
        "Engineering activity is low, with a score of 12.0. "
        "This developer has made over 500 commits in the last year, showing strong consistency."
    )
    result = narrative.validate_narrative(fabricated_text, pipeline)
    assert result["hadUnverifiedClaims"] is True
    assert "500" not in result["text"]
    assert "[claim removed" in result["text"]
    # the verified sentence survives untouched
    assert "12.0" in result["text"]


def test_validate_narrative_allows_reasonable_rounding():
    pipeline = {"matchPercent": 45.9}
    text = "Their match is about 46%."
    result = narrative.validate_narrative(text, pipeline)
    assert result["hadUnverifiedClaims"] is False


def test_validate_narrative_empty_text_returns_empty():
    result = narrative.validate_narrative("", {"score": 10})
    assert result["text"] == ""
    assert result["stripped"] == []


def test_generate_narrative_no_api_key_returns_unavailable():
    result = narrative.generate_narrative({"score": 10}, api_key="")
    assert result["available"] is False
    assert result["text"] is None


def test_generate_narrative_llm_failure_falls_back_gracefully(monkeypatch):
    def _raise(*args, **kwargs):
        raise RuntimeError("simulated API outage")

    monkeypatch.setattr(narrative, "call_narrative_model", _raise)
    result = narrative.generate_narrative({"score": 10}, api_key="fake-key")
    assert result["available"] is False
    assert "simulated API outage" in result["note"]


def test_generate_narrative_success_strips_fabricated_number(monkeypatch):
    pipeline = {"scores": {"codeQuality": {"score": 30.0}}}

    def _fake_call(pipeline_json, api_key):
        return "Code quality scored 30.0. It also ranks in the top 1% of all developers."

    monkeypatch.setattr(narrative, "call_narrative_model", _fake_call)
    result = narrative.generate_narrative(pipeline, api_key="fake-key")
    assert result["available"] is True
    assert result["hadUnverifiedClaims"] is True
    assert "top 1%" not in result["text"]
    assert "[claim removed" in result["text"]
    assert "Code quality scored 30.0." in result["text"]
