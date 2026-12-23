import logging
import os
from urllib.parse import urlsplit
from uuid import uuid4

from flask import Flask, g, jsonify
from redis import Redis
from werkzeug.exceptions import HTTPException

from .config import Settings
from .db import configure_database


def create_app(test_config=None):
    app = Flask(__name__)
    settings = Settings.from_env()
    app.config.update(
        DATABASE_URL=settings.database_url,
        REDIS_URL=settings.redis_url,
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=True,
        APP_ORIGIN=os.getenv("SMARTPREP_ORIGIN", "https://127.0.0.1:8086"),
        ALLOW_LOCAL_HTTP=os.getenv("SMARTPREP_LOCAL_HTTP") == "1",
        GITHUB_CLIENT_ID=os.getenv("SMARTPREP_GITHUB_ID", ""),
        GITHUB_CLIENT_SECRET=os.getenv("SMARTPREP_GITHUB_SECRET", ""),
        JUDGE_WORKER_TOKEN=os.getenv("SMARTPREP_JUDGE_WORKER_TOKEN", ""),
        JUDGE_BUNDLE_DIGEST=os.getenv("SMARTPREP_JUDGE_BUNDLE_DIGEST", ""),
    )
    if test_config:
        app.config.update(test_config)
    origin = urlsplit(app.config["APP_ORIGIN"])
    if (
        not origin.hostname
        or origin.username is not None
        or origin.path
        or origin.fragment
        or origin.query
        or not (
            origin.scheme == "https"
            or (
                origin.scheme == "http"
                and origin.hostname == "127.0.0.1"
                and app.config["ALLOW_LOCAL_HTTP"]
            )
        )
    ):
        raise ValueError("Use an HTTPS origin or explicitly enable loopback HTTP")
    configure_database(app, app.config["DATABASE_URL"])
    app.extensions["redis"] = Redis.from_url(
        app.config["REDIS_URL"], socket_connect_timeout=1, socket_timeout=1
    )
    from .integrations.ollama import OllamaProvider

    app.extensions["mentor_provider"] = OllamaProvider(settings.ollama_url, settings.ollama_model)

    from . import accounts, github  # noqa: F401
    from .api import api
    from .auth import auth
    from .curriculum import curriculum
    from .dsa import dsa
    from .judge_api import broker, judge
    from .learning_api import learning
    from .mentor_api import mentor
    from .onboarding import onboarding
    from .operator import register_commands
    from .practice_api import practice
    from .workspace import workspace

    app.register_blueprint(api, url_prefix="/api/v1")
    app.register_blueprint(auth, url_prefix="/api/v1/auth")
    app.register_blueprint(onboarding, url_prefix="/api/v1/onboarding")
    app.register_blueprint(curriculum, url_prefix="/api/v1/curriculum")
    app.register_blueprint(dsa, url_prefix="/api/v1/dsa")
    app.register_blueprint(judge, url_prefix="/api/v1/judge")
    app.register_blueprint(learning, url_prefix="/api/v1/learning")
    app.register_blueprint(practice, url_prefix="/api/v1/practice")
    app.register_blueprint(mentor, url_prefix="/api/v1/mentor")
    app.register_blueprint(broker, url_prefix="/internal/judge")
    app.register_blueprint(workspace, url_prefix="/api/v1/workspace")
    register_commands(app)

    @app.before_request
    def request_context():
        g.request_id = str(uuid4())

    @app.after_request
    def headers(response):
        response.headers["X-Request-ID"] = g.request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        response = error.get_response()  # preserve Allow / Retry-After headers
        response.data = app.json.dumps(
            {
                "error": {
                    "code": error.name.lower().replace(" ", "_"),
                    "message": error.description,
                    "request_id": g.request_id,
                }
            }
        )
        response.content_type = "application/json"
        return response

    @app.errorhandler(Exception)
    def internal_error(error):
        # Never serialize exception messages, SQL parameters, credentials, or student code.
        logging.getLogger(__name__).error(
            "request_failed id=%s type=%s", g.request_id, type(error).__name__
        )
        return jsonify(
            error={
                "code": "internal_error",
                "message": "Request failed",
                "request_id": g.request_id,
            }
        ), 500

    return app
