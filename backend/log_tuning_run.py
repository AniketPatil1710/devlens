"""Logs the current hand-curated weights/thresholds as one MLflow run.

Architecture.md: "Experiment tracking: MLflow, used lightly (logging
role-matching thresholds / any tuning), not a full model registry." There's
no learned model here to register — every number below is a stated, curated
constant (Rules.md §2: "if any weighted combination is ever introduced, the
weight source must be logged"). This script is that log. It reads the
constants directly from the modules that use them (no duplicated copies to
drift out of sync) and is run manually whenever a weight changes — it is not
part of the request path.

Usage: python -m backend.log_tuning_run
"""

import os
from pathlib import Path

# MLflow 3.x put the local filesystem tracking backend into "maintenance
# mode" and requires this opt-in — set before importing mlflow. A sqlite/
# database backend is the "modern" alternative, but that pulls in
# SQLAlchemy and a real DB file for what Architecture.md scopes as light,
# manual, local logging — the plain file store (mlruns/) is the right
# amount of infrastructure for that, not a compromise.
os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")

import mlflow

from backend.pipeline import repo_ranking, role_matching, scoring
from backend.llm import narrative

_TAXONOMY_DIR = Path(__file__).resolve().parent / "taxonomy"
_MLRUNS_DIR = Path(__file__).resolve().parent.parent / "mlruns"


def _module_constants(module, names: list[str]) -> dict:
    return {name.lstrip("_"): getattr(module, name) for name in names}


def main() -> None:
    # mlflow-skinny (deliberately lightweight — no SQL backend) defaults to a
    # sqlite tracking store on this MLflow version, which it can't open.
    # Local file store is the "not a full model registry" choice anyway.
    mlflow.set_tracking_uri(f"file:{_MLRUNS_DIR}")
    mlflow.set_experiment("devlens-tuning")
    with mlflow.start_run(run_name="scoring-and-ranking-weights"):
        mlflow.set_tag("source", "curated by project author — see docs/Rules.md §2 and docs/Memory.md")

        mlflow.log_params(
            {
                f"technicalDepth.{k}": v
                for k, v in _module_constants(
                    scoring, ["_DEPTH_CATEGORY_WEIGHT", "_DEPTH_REPO_CAP", "_DEPTH_SCALE"]
                ).items()
            }
        )
        mlflow.log_params(
            {
                f"engineeringActivity.{k}": v
                for k, v in _module_constants(
                    scoring, ["_ACTIVITY_WEIGHTS", "_ACTIVITY_VOLUME_DIVISOR"]
                ).items()
            }
        )
        mlflow.log_params(
            {
                f"codeQuality.{k}": v
                for k, v in _module_constants(
                    scoring, ["_QUALITY_WEIGHTS", "_README_MIN_LENGTH", "_README_MIN_HEADERS"]
                ).items()
            }
        )
        mlflow.log_params(
            {
                f"collaboration.{k}": v
                for k, v in _module_constants(scoring, ["_COLLAB_WEIGHTS", "_COLLAB_FOLLOWERS_CAP"]).items()
            }
        )
        mlflow.log_params(
            {
                f"projectImpact.{k}": v
                for k, v in _module_constants(
                    scoring, ["_IMPACT_FORK_MULTIPLIER", "_IMPACT_LOG_SCALE"]
                ).items()
            }
        )
        mlflow.log_params(
            {
                f"repoRanking.{k}": v
                for k, v in _module_constants(
                    repo_ranking,
                    [
                        "_QUALITY_WEIGHTS",
                        "_RANK_WEIGHTS",
                        "_IMPACT_FORK_MULTIPLIER",
                        "_IMPACT_LOG_SCALE",
                        "_STARS_REASON_THRESHOLD",
                        "_DOCSTRING_REASON_THRESHOLD",
                    ],
                ).items()
            }
        )
        mlflow.log_params(
            {f"roleMatching.{k}": v for k, v in _module_constants(role_matching, ["_DEV_VECTOR_REPO_CAP"]).items()}
        )
        mlflow.log_params(
            {f"narrativeValidation.{k}": v for k, v in _module_constants(narrative, ["_VERIFICATION_TOLERANCE"]).items()}
        )

        mlflow.log_artifact(str(_TAXONOMY_DIR / "skills.json"), artifact_path="taxonomy")
        mlflow.log_artifact(str(_TAXONOMY_DIR / "role_vectors.json"), artifact_path="taxonomy")

        print(f"Logged run: {mlflow.active_run().info.run_id}")


if __name__ == "__main__":
    main()
