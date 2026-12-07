"""Fail-closed session boundary. No session issuance until Stage 3 is reviewed."""

import hashlib
import hmac
import re
from functools import wraps

from flask import Blueprint, abort, current_app, g, jsonify, request

from .models import AuthSession, User, now

auth = Blueprint("auth", __name__)
TOKEN = re.compile(r"^[A-Za-z0-9_-]{43}$")


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def require_session(role=None):
    def decorator(view):
        @wraps(view)
        def protected(*args, **kwargs):
            token = request.cookies.get("smartprep_session", "")
            if not TOKEN.fullmatch(token):
                abort(401, description="Authentication required")
            sessions = current_app.extensions.get("db_sessions")
            if sessions is None:
                abort(503, description="Authentication storage unavailable")
            with sessions() as session:
                record = session.get(AuthSession, digest(token))
                if record is None or record.revoked_at or record.expires_at <= now():
                    abort(401, description="Authentication required")
                user = session.get(User, record.user_id)
                if user is None or not user.active:
                    abort(401, description="Authentication required")
                if role and user.role != role:
                    abort(403, description="Insufficient permissions")
                if request.method not in {"GET", "HEAD", "OPTIONS"}:
                    csrf = request.headers.get("X-CSRF-Token", "")
                    if not TOKEN.fullmatch(csrf) or not hmac.compare_digest(
                        digest(csrf), record.csrf_hash
                    ):
                        abort(403, description="Invalid CSRF token")
                g.user_id, g.user_role = user.id, user.role
            return view(*args, **kwargs)

        return protected

    return decorator


@auth.get("/me")
@require_session()
def me():
    return jsonify(user={"id": g.user_id, "role": g.user_role})
