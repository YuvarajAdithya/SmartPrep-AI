from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

api = Blueprint("api", __name__)


def judge_status():
    from .judge_api import available

    return "available" if available() else "disabled_until_isolation_verified"


@api.get("/health/live")
def live():
    return jsonify(status="ok", service="smartprep-api", stage=11)


@api.get("/health/ready")
def ready():
    checks = {}
    engine = current_app.extensions["db_engine"]
    try:
        if engine is None:
            raise RuntimeError("Database not configured")
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
            if revision != "0010_ai_practice":
                raise RuntimeError("Migration required")
        checks["database"] = "ready"
    except Exception:
        checks["database"] = "unavailable"
    try:
        current_app.extensions["redis"].ping()
        checks["redis"] = "ready"
    except Exception:
        checks["redis"] = "unavailable"
    healthy = all(value == "ready" for value in checks.values())
    return jsonify(
        status="ready" if healthy else "not_ready", checks=checks
    ), 200 if healthy else 503


@api.get("/capabilities")
def capabilities():
    return jsonify(
        stage=11,
        budget="local-first",
        features={
            "authentication": "local_accounts",
            "onboarding": "student_baseline",
            "curriculum": "programming_fundamentals",
            "verified_dsa": "reviewed_link_catalog",
            "workspace": "code_editing_and_drafts",
            "judge": judge_status(),
            "ai_mentor": "local_workspace_mentor",
            "adaptive_learning": "student_evidence_profiles",
            "ai_practice": "validated_original_scenarios",
        },
    )
