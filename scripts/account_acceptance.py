"""Exercise real account and operator flows using one generated account."""

import http.cookiejar
import json
import re
import secrets
import subprocess
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener

ORIGIN = "http://127.0.0.1:8084"


def client():
    return build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))


def call(browser, path, expected, method="GET", data=None, csrf=None):
    headers = {"Origin": ORIGIN}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if csrf:
        headers["X-CSRF-Token"] = csrf
    request = Request(
        f"{ORIGIN}/api/v1/auth/{path}",
        headers=headers,
        method=method,
        data=None if data is None else json.dumps(data).encode(),
    )
    try:
        response = browser.open(request, timeout=12)
    except HTTPError as error:
        response = error
    with response:
        assert response.code == expected, (path, response.code, expected)
        return json.load(response)


def operator(command, email=None):
    args = ["docker", "compose", "exec", "-T", "api", "flask", "--app", "smartprep", command]
    if email:
        args.append(email)
    return subprocess.run(
        args, text=True, capture_output=True, check=True, timeout=30
    ).stdout.strip()


def main():
    primary, secondary = client(), client()
    email = f"stage3-check-{secrets.token_hex(8)}@example.test"
    login = {"email": email, "password": secrets.token_urlsafe(24)}
    result = call(primary, "register", 201, "POST", login)
    assert result["user"]["role"] == "student"
    call(primary, "admin", 403)
    operator("promote-admin", email)
    call(primary, "me", 401)
    call(primary, "login", 200, "POST", login)
    call(secondary, "login", 200, "POST", login)
    call(primary, "admin", 200)
    code = operator("issue-recovery", email)
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", code)
    replacement = secrets.token_urlsafe(24)
    reset = {"token": code, "password": replacement}
    call(primary, "recover", 200, "POST", reset)
    call(primary, "recover", 400, "POST", reset)
    call(secondary, "me", 401)
    call(primary, "login", 401, "POST", login)
    login["password"] = replacement
    call(primary, "login", 200, "POST", login)
    csrf = call(primary, "profile", 200)["csrf_token"]
    call(primary, "profile", 200, "DELETE", {"confirm": "DELETE"}, csrf)
    call(primary, "me", 401)
    operator("prune-sessions")
    print(
        "PASS: registration, database role enforcement, operator recovery, revocation and deletion."
    )

    guess = {"email": f"missing-{secrets.token_hex(8)}@example.test", "password": replacement}
    for _ in range(10):
        call(primary, "login", 401, "POST", guess)
    call(primary, "login", 429, "POST", guess)
    print("PASS: Redis rate limit enforced for a disposable account key.")


if __name__ == "__main__":
    main()
