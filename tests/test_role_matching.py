import pytest

from backend.pipeline import role_matching as rm


def test_cosine_similarity_identical_vectors_is_one():
    a = {"X": 1.0, "Y": 0.5}
    assert rm.cosine_similarity(a, a) == pytest.approx(1.0)


def test_cosine_similarity_orthogonal_vectors_is_zero():
    assert rm.cosine_similarity({"X": 1.0}, {"Y": 1.0}) == 0.0


def test_cosine_similarity_empty_vectors_degrades_gracefully():
    assert rm.cosine_similarity({}, {}) == 0.0
    assert rm.cosine_similarity({"X": 1.0}, {}) == 0.0


def test_build_developer_vector_caps_at_one():
    skills = [
        {"skill": "Python", "repoCount": 10},
        {"skill": "Rust", "repoCount": 2},
    ]
    vector = rm.build_developer_vector(skills)
    assert vector["Python"] == 1.0
    assert vector["Rust"] == 0.4


def test_compute_role_matches_is_reproducible():
    skills = [{"skill": "Python", "category": "language", "repoCount": 5}]
    first = rm.compute_role_matches(skills)
    second = rm.compute_role_matches(skills)
    assert first == second


def test_compute_role_matches_empty_skills_returns_zero_for_every_role():
    role_count = len(rm.load_role_vectors()["roles"])
    results = rm.compute_role_matches([])
    assert len(results) == role_count
    assert all(r["matchPercent"] == 0.0 for r in results)
    assert all(r["note"] == "no extracted skills to compare" for r in results)


def test_compute_role_matches_returns_sorted_descending_by_match_percent():
    skills = [
        {"skill": "LangChain", "category": "ml", "repoCount": 5},
        {"skill": "OpenAI API", "category": "ml", "repoCount": 5},
        {"skill": "Anthropic API", "category": "ml", "repoCount": 5},
    ]
    results = rm.compute_role_matches(skills)
    percents = [r["matchPercent"] for r in results]
    assert percents == sorted(percents, reverse=True)
    # These are all AI Engineer signature skills, so it should win.
    assert results[0]["role"] == "AI Engineer"


def test_compute_role_matches_includes_disclosure():
    skills = [{"skill": "Python", "category": "language", "repoCount": 3}]
    results = rm.compute_role_matches(skills)
    assert all("disclosure" in r for r in results)
