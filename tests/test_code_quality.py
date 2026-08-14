from backend.pipeline import code_quality as cq

_PYTHON_SAMPLE = '''
def documented_function(x):
    """Does a thing."""
    return x


def undocumented_function(y):
    return y


class DocumentedClass:
    """A class with a docstring."""
    pass
'''


def test_compute_repo_quality_detects_lint_config_embedded_in_package_json():
    repo = {
        "name": "demo",
        "markers": {},
        "manifests": {"package.json": '{"xo": {"rules": {}}}'},
    }
    assert cq.compute_repo_quality(repo)["hasLintConfig"] is True


def test_compute_repo_quality_detects_lint_config_embedded_in_pyproject_toml():
    repo = {
        "name": "demo",
        "markers": {},
        "manifests": {"pyproject.toml": "[tool.ruff]\nline-length = 100\n"},
    }
    assert cq.compute_repo_quality(repo)["hasLintConfig"] is True


def test_compute_repo_quality_malformed_manifest_does_not_crash_lint_detection():
    repo = {
        "name": "demo",
        "markers": {},
        "manifests": {"package.json": "{not valid json", "pyproject.toml": "[broken"},
    }
    assert cq.compute_repo_quality(repo)["hasLintConfig"] is False


def test_compute_repo_quality_reads_markers():
    repo = {
        "name": "demo",
        "markers": {"test": ["tests"], "ci": [], "lint": ["ruff.toml"]},
        "readme": "",
    }
    result = cq.compute_repo_quality(repo)
    assert result["hasTests"] is True
    assert result["hasCI"] is False
    assert result["hasLintConfig"] is True


def test_compute_repo_quality_readme_headers_and_code_blocks():
    repo = {
        "name": "demo",
        "readme": "# Title\n\nSome text.\n\n## Usage\n\n```python\nprint(1)\n```\n",
        "markers": {},
    }
    result = cq.compute_repo_quality(repo)
    assert result["readmeHeaderCount"] == 2
    assert result["readmeCodeBlockCount"] == 1
    assert result["readmeLength"] == len(repo["readme"])


def test_compute_repo_quality_docstring_density_for_python():
    repo = {
        "name": "demo",
        "primaryLanguage": {"name": "Python"},
        "sampledSourceFiles": [{"path": "app.py", "text": _PYTHON_SAMPLE}],
        "markers": {},
    }
    result = cq.compute_repo_quality(repo)
    assert result["docstringDensity"] == round(2 / 3, 4)


def test_compute_repo_quality_no_sampled_files_yields_none_not_zero():
    repo = {"name": "demo", "primaryLanguage": {"name": "Python"}, "markers": {}}
    result = cq.compute_repo_quality(repo)
    assert result["docstringDensity"] is None


def test_compute_repo_quality_unsupported_language_yields_none():
    repo = {
        "name": "demo",
        "primaryLanguage": {"name": "COBOL"},
        "sampledSourceFiles": [{"path": "x.cbl", "text": "IDENTIFICATION DIVISION."}],
        "markers": {},
    }
    result = cq.compute_repo_quality(repo)
    assert result["docstringDensity"] is None


def test_compute_repo_quality_handles_missing_fields_gracefully():
    result = cq.compute_repo_quality({})
    assert result["hasTests"] is False
    assert result["readmeLength"] == 0
    assert result["docstringDensity"] is None


def test_compute_developer_code_quality_averages_across_repos():
    repos = [
        {"name": "a", "markers": {"test": ["tests"]}, "readme": "hello"},
        {"name": "b", "markers": {}, "readme": ""},
    ]
    result = cq.compute_developer_code_quality(repos)
    assert result["repoCount"] == 2
    assert result["testCoverageRatio"] == 0.5
    assert result["avgReadmeLength"] == 2.5


def test_compute_developer_code_quality_empty_repo_list_degrades_gracefully():
    result = cq.compute_developer_code_quality([])
    assert result["repoCount"] == 0
    assert result["avgDocstringDensity"] is None
