"""Optional GitHub OAuth account entry with one-use browser-bound state."""

import base64
import hashlib
import hmac
import secrets
from urllib.parse import urlencode

import httpx
from flask import current_app, jsonify, redirect, request
from redis.exceptions import RedisError
from sqlalchemy.exc import IntegrityError

from .accounts import normalize_email, throttle
from .auth import TOKEN, auth, cookie_secure, database, digest, issue_session, lock_account
from .models import LearningConsent, User

CALLBACK = "/api/v1/auth/github/callback"
STATE_COOKIE = "smartprep_stage6_oauth_state"


def enabled():
    return bool(
        current_app.config["GITHUB_CLIENT_ID"] and current_app.config["GITHUB_CLIENT_SECRET"]
    )


@auth.get("/providers")
def providers():
    return jsonify(github=enabled())


@auth.get("/github/start")
def start():
    if not enabled():
        return redirect("/?account=github-disabled#account")
    throttle("github")
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
    try:
        current_app.extensions["redis"].setex("smartprep:oauth:" + digest(state), 600, verifier)
    except RedisError:
        return redirect("/?account=github-failed#account")
    params = urlencode(
        {
            "client_id": current_app.config["GITHUB_CLIENT_ID"],
            "redirect_uri": current_app.config["APP_ORIGIN"] + CALLBACK,
            "scope": "user:email",
            "state": state,
            "code_challenge": challenge.decode().rstrip("="),
            "code_challenge_method": "S256",
        }
    )
    response = redirect("https://github.com/login/oauth/authorize?" + params)
    response.set_cookie(
        STATE_COOKIE,
        state,
        max_age=600,
        httponly=True,
        samesite="Lax",
        secure=cookie_secure(),
        path=CALLBACK,
    )
    return response


def finish(response):
    response.delete_cookie(
        STATE_COOKIE, path=CALLBACK, secure=cookie_secure(), httponly=True, samesite="Lax"
    )
    return response


def exchange(code, verifier):
    with httpx.Client(timeout=5, trust_env=False, follow_redirects=False) as client:
        token_response = client.post(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": current_app.config["GITHUB_CLIENT_ID"],
                "client_secret": current_app.config["GITHUB_CLIENT_SECRET"],
                "redirect_uri": current_app.config["APP_ORIGIN"] + CALLBACK,
                "code": code,
                "code_verifier": verifier.decode(),
            },
            headers={"Accept": "application/json"},
        )
        token = token_response.raise_for_status().json().get("access_token")
        if not isinstance(token, str) or not token:
            raise ValueError("Missing GitHub token")
        headers = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"}
        identity = (
            client.get("https://api.github.com/user", headers=headers).raise_for_status().json()
        )
        emails = (
            client.get("https://api.github.com/user/emails", headers=headers)
            .raise_for_status()
            .json()
        )
    identifier = identity["id"]
    if type(identifier) is not int or not 0 < identifier < 10**31:
        raise ValueError("Invalid GitHub identity")
    email = next(
        (
            normalize_email(row["email"])
            for row in emails
            if row.get("primary") is True and row.get("verified") is True
        ),
        None,
    )
    return str(identifier), email


@auth.get("/github/callback")
def callback():
    failed = redirect("/?account=github-failed#account")
    state, code = request.args.get("state", ""), request.args.get("code", "")
    cookie = request.cookies.get(STATE_COOKIE, "")
    if (
        not enabled()
        or not 1 <= len(code) <= 512
        or not TOKEN.fullmatch(state)
        or not TOKEN.fullmatch(cookie)
        or not hmac.compare_digest(state, cookie)
    ):
        return finish(failed)
    try:
        verifier = current_app.extensions["redis"].getdel("smartprep:oauth:" + digest(state))
        if verifier is None:
            return finish(failed)
        identifier, email = exchange(code, verifier)
        with database().begin() as db:
            account = lock_account(db, github_id=identifier)
            if account is None:
                # Matching email addresses never link an existing password account.
                if email is None:
                    return finish(failed)
                account = User(email=email, github_id=identifier, role="student")
                db.add(account)
                db.flush()
                db.add(LearningConsent(user_id=account.id))
            if not account.active:
                return finish(failed)
            return finish(issue_session(db, account, redirect("/#account")))
    except (
        httpx.HTTPError,
        RedisError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IntegrityError,
    ):
        return finish(failed)
