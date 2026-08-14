from backend.pipeline import skill_extraction as se


def test_parse_requirements_txt_strips_versions_and_comments():
    text = "fastapi==0.100.0\n# a comment\npandas>=2.0\n\n-e .\nnumpy\n"
    assert se.parse_requirements_txt(text) == ["fastapi", "pandas", "numpy"]


def test_parse_package_json_reads_deps_and_dev_deps():
    text = '{"dependencies": {"react": "^18.0.0"}, "devDependencies": {"eslint": "^8.0.0"}}'
    assert set(se.parse_package_json(text)) == {"react", "eslint"}


def test_parse_package_json_malformed_json_degrades_gracefully():
    assert se.parse_package_json("{not valid json") == []


def test_parse_pyproject_toml_reads_project_and_poetry_dependencies():
    text = """
[project]
dependencies = ["fastapi>=0.100", "pydantic"]

[tool.poetry.dependencies]
python = "^3.12"
numpy = "^1.26"
"""
    tokens = se.parse_pyproject_toml(text)
    assert "fastapi" in tokens
    assert "pydantic" in tokens
    assert "numpy" in tokens
    assert "python" not in tokens


def test_parse_pyproject_toml_malformed_toml_degrades_gracefully():
    assert se.parse_pyproject_toml("[project\nbroken") == []


def test_parse_pom_xml_reads_artifact_ids():
    text = """<?xml version="1.0"?>
<project>
  <dependencies>
    <dependency><artifactId>spring-boot-starter</artifactId></dependency>
    <dependency><artifactId>junit</artifactId></dependency>
  </dependencies>
</project>"""
    assert set(se.parse_pom_xml(text)) == {"spring-boot-starter", "junit"}


def test_parse_pom_xml_malformed_xml_degrades_gracefully():
    assert se.parse_pom_xml("<not><closed>") == []


def test_parse_go_mod_reads_require_block():
    text = """module example.com/app

require (
    github.com/gin-gonic/gin v1.9.1
    github.com/gorilla/mux v1.8.0
)
"""
    assert set(se.parse_go_mod(text)) == {"github.com/gin-gonic/gin", "github.com/gorilla/mux"}


def test_extract_repo_skills_normalizes_and_cites_evidence():
    repo = {
        "name": "demo-repo",
        "primaryLanguage": {"name": "Python"},
        "languages": {"edges": [{"node": {"name": "Python"}}]},
        "manifests": {"requirements.txt": "pandas==2.0\nfastapi\nnot-a-real-package\n"},
    }
    result = se.extract_repo_skills(repo)
    skill_names = {s["skill"] for s in result["skills"]}
    assert {"Python", "Pandas", "FastAPI"} <= skill_names
    assert "not-a-real-package" not in skill_names

    pandas_entry = next(s for s in result["skills"] if s["skill"] == "Pandas")
    assert pandas_entry["evidence"][0]["repo"] == "demo-repo"
    assert pandas_entry["evidence"][0]["source"] == "requirements.txt"


def test_extract_developer_skills_aggregates_repo_counts_across_repos():
    repos = [
        {"name": "a", "manifests": {"requirements.txt": "pandas"}, "primaryLanguage": None, "languages": {}},
        {"name": "b", "manifests": {"requirements.txt": "pandas\nnumpy"}, "primaryLanguage": None, "languages": {}},
    ]
    result = se.extract_developer_skills(repos)
    pandas_entry = next(s for s in result if s["skill"] == "Pandas")
    assert pandas_entry["repoCount"] == 2
    numpy_entry = next(s for s in result if s["skill"] == "NumPy")
    assert numpy_entry["repoCount"] == 1


def test_extract_repo_skills_handles_missing_fields_gracefully():
    assert se.extract_repo_skills({}) == {"rawTokenCount": 0, "skills": []}


def test_extract_developer_skills_handles_empty_repo_list():
    assert se.extract_developer_skills([]) == []
