"""Opaque database sessions and browser request protections."""

import base64
import hashlib
import hmac
import re
import secrets
from datetime import timedelta
from functools import wraps
from urllib.parse import urlsplit

from flask import Blueprint, abort, current_app, g, jsonify, request
from sqlalchemy import select, update

from .models import AuthSession, User, now

auth = Blueprint("auth", __name__)
TOKEN = re.compile(r"^[A-Za-z0-9_-]{43}$")
COOKIE = "smartprep_stage5_session"
IDLE = timedelta(minutes=30)
ABSOLUTE = timedelta(hours=12)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def csrf_for(token):
    mac = hmac.digest(token.encode(), b"smartprep:csrf:v1", "sha256")
    return base64.urlsafe_b64encode(mac).decode().rstrip("=")


def database():
    sessions = current_app.extensions.get("db_sessions")
    if sessions is None:
        abort(503, description="Authentication storage unavailable")
    return sessions


def cookie_secure():
    return not (
        current_app.config["ALLOW_LOCAL_HTTP"]
        and urlsplit(current_app.config["APP_ORIGIN"]).scheme == "http"
    )


@auth.before_request
def check_origin():
    if request.method not in SAFE_METHODS:
        if request.headers.get("Origin") != current_app.config["APP_ORIGIN"]:
            abort(403, description="Request origin is not allowed")


def require_session(role=None):
    def decorator(view):
        @wraps(view)
        def protected(*args, **kwargs):
            token = request.cookies.get(COOKIE, "")
            if not TOKEN.fullmatch(token):
                abort(401, description="Authentication required")
            with database().begin() as db:
                record = db.get(AuthSession, digest(token))
                if record is None:
                    abort(401, description="Authentication required")
                # Acquire account locks before session locks in all write paths.
                unsafe = request.method not in SAFE_METHODS
                user = db.get(User, record.user_id, with_for_update=unsafe)
                if unsafe:
                    record = db.get(
                        AuthSession, digest(token), populate_existing=True, with_for_update=True
                    )
                moment = now()
                if (
                    user is None
                    or not user.active
                    or record is None
                    or record.revoked_at
                    or record.expires_at <= moment
                    or (record.idle_expires_at is not None and record.idle_expires_at <= moment)
                ):
                    abort(401, description="Authentication required")
                if role and user.role != role:
                    abort(403, description="Insufficient permissions")
                if unsafe:
                    csrf = request.headers.get("X-CSRF-Token", "")
                    if not TOKEN.fullmatch(csrf) or not hmac.compare_digest(
                        digest(csrf), record.csrf_hash
                    ):
                        abort(403, description="Invalid CSRF token")
                g.db, g.account, g.auth_record, g.csrf = db, user, record, csrf_for(token)
                g.user_id, g.user_role = user.id, user.role
                if (
                    record.idle_expires_at is not None
                    and record.idle_expires_at < moment + IDLE - timedelta(minutes=5)
                    and record.idle_expires_at < record.expires_at
                ):
                    db.execute(
                        update(AuthSession)
                        .where(
                            AuthSession.id_hash == record.id_hash,
                            AuthSession.revoked_at.is_(None),
                            AuthSession.idle_expires_at == record.idle_expires_at,
                        )
                        .values(idle_expires_at=min(moment + IDLE, record.expires_at))
                    )
                return view(*args, **kwargs)

        return protected

    return decorator


def revoke_sessions(db, user_id):
    db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=now())
    )


def lock_account(db, **fields):
    return db.scalar(select(User).filter_by(**fields).with_for_update())


def issue_session(db, user, response):
    previous = request.cookies.get(COOKIE, "")
    if TOKEN.fullmatch(previous):
        db.execute(
            update(AuthSession)
            .where(AuthSession.id_hash == digest(previous), AuthSession.user_id == user.id)
            .values(revoked_at=now())
        )
    token = secrets.token_urlsafe(32)
    moment = now()
    db.add(
        AuthSession(
            id_hash=digest(token),
            user_id=user.id,
            csrf_hash=digest(csrf_for(token)),
            expires_at=moment + ABSOLUTE,
            idle_expires_at=moment + IDLE,
        )
    )
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(ABSOLUTE.total_seconds()),
        secure=cookie_secure(),
        httponly=True,
        samesite="Lax",
        path="/",
    )
    return response


def clear_cookie(response):
    response.delete_cookie(COOKIE, path="/", secure=cookie_secure(), httponly=True, samesite="Lax")
    return response


@auth.get("/me")
@require_session()
def me():
    return jsonify(user={"id": g.user_id, "role": g.user_role})


@auth.get("/admin")
@require_session(role="admin")
def admin_access():
    return jsonify(access="admin")
