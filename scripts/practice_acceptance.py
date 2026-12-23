"""Verify practice creation and persistence with a disposable local student."""

import http.cookiejar
import json
import secrets
import time
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4

ORIGIN = "http://127.0.0.1:8086"


def main():
    browser = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
    csrf = None

    def call(path, method="GET", body=None, expected=200):
        headers = {"Origin": ORIGIN}
        if csrf:
            headers["X-CSRF-Token"] = csrf
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(
            ORIGIN + "/api/v1/" + path,
            method=method,
            headers=headers,
            data=json.dumps(body).encode() if body is not None else None,
        )
        with browser.open(request, timeout=90) as response:
            assert response.status == expected, (path, response.status)
            return json.load(response)

    call(
        "auth/register",
        "POST",
        {
            "email": f"practice-{secrets.token_hex(8)}@example.test",
            "password": secrets.token_urlsafe(24),
        },
        201,
    )
    try:
        overview = call("practice")
        csrf = overview["csrf_token"]
        created = call("practice", "POST", {"focus": "sequences"}, 201)["exercise"]
        assert created["family"] == "first-repeat"
        assert created["origin"] in ("ai", "fallback")
        path = "practice/" + created["id"]
        detail = call(path, "GET")["exercise"]
        assert detail["examples"] and "reference" not in detail
        assert call("practice")["exercises"][0]["id"] == created["id"]
        if overview["judge_available"]:
            submission = call(
                path + "/submit",
                "POST",
                {
                    "language": "python",
                    "key": str(uuid4()),
                    "source": (
                        "def first_repeat(readings):\n"
                        "    seen = set()\n"
                        "    for i, value in enumerate(readings):\n"
                        "        if value in seen:\n"
                        "            return i\n"
                        "        seen.add(value)\n"
                        "    return -1\n"
                    ),
                },
                202,
            )
            for _ in range(60):
                attempts = call(path)["exercise"]["attempts"]
                match = next((a for a in attempts if a["id"] == submission["id"]), None)
                if match and match["state"] not in ("queued", "running"):
                    assert match["outcome"] == "accepted", match
                    break
                time.sleep(2)
            else:
                raise AssertionError("Practice submission did not finish")
            assert call(path + "/reference")["language"] == "python"
        exported = call("auth/export")
        assert len(exported["practice_exercises"]) == 1
        call("auth/reset-learning", "POST")
        assert call("practice")["exercises"] == []
    finally:
        call("auth/profile", "DELETE", {"confirm": "DELETE"})
    print("PASS: practice creation, persistence, export and reset on the local stack.")


if __name__ == "__main__":
    main()
