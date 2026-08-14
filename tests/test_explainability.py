from backend.pipeline import explainability


def test_attribute_dimension_technical_depth_uses_point_contribution():
    score_result = {
        "score": 20.9,
        "formula": "stub formula",
        "topContributingSkills": [
            {"skill": "Python", "category": "language", "contribution": 5.0, "pointContribution": 11.0},
            {"skill": "PyTorch", "category": "ml", "contribution": 4.5, "pointContribution": 9.9},
        ],
    }
    result = explainability.attribute_dimension("technicalDepth", score_result)
    assert result["dimension"] == "technicalDepth"
    assert result["factors"][0]["factor"] == "Python"
    assert result["factors"][0]["pointContribution"] == 11.0
    assert result["factors"][0]["shareOfScore"] == round(11.0 / 20.9, 4)


def test_attribute_dimension_uses_weighted_contributions_for_other_dimensions():
    score_result = {
        "score": 44.0,
        "formula": "stub formula",
        "weightedContributions": {"consistency": 20.0, "evenness": 18.0, "volume": 6.0},
    }
    result = explainability.attribute_dimension("engineeringActivity", score_result)
    factors_by_name = {f["factor"]: f for f in result["factors"]}
    assert factors_by_name["consistency"]["pointContribution"] == 20.0
    assert factors_by_name["consistency"]["shareOfScore"] == round(20.0 / 44.0, 4)
    # sorted descending by contribution
    assert [f["factor"] for f in result["factors"]] == ["consistency", "evenness", "volume"]


def test_attribute_dimension_handles_zero_score_without_dividing_by_zero():
    score_result = {"score": 0.0, "formula": "stub", "weightedContributions": {"test": 0.0, "ci": 0.0}}
    result = explainability.attribute_dimension("codeQuality", score_result)
    assert all(f["shareOfScore"] is None for f in result["factors"])


def test_attribute_dimension_carries_note_when_present():
    score_result = {"score": 0.0, "formula": "stub", "weightedContributions": {}, "note": "no repositories available"}
    result = explainability.attribute_dimension("projectImpact", score_result)
    assert result["note"] == "no repositories available"


def test_attribute_dimension_omits_note_when_absent():
    score_result = {"score": 10.0, "formula": "stub", "weightedContributions": {"x": 10.0}}
    result = explainability.attribute_dimension("collaboration", score_result)
    assert "note" not in result


def test_attribute_all_dimensions_covers_every_key():
    scores = {
        "technicalDepth": {"score": 0.0, "topContributingSkills": []},
        "engineeringActivity": {"score": 0.0, "weightedContributions": {}},
    }
    result = explainability.attribute_all_dimensions(scores)
    assert set(result.keys()) == {"technicalDepth", "engineeringActivity"}
