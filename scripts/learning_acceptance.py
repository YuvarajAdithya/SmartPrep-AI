"""Exercise learning profiles against the running local stack with a disposable account."""

import http.cookiejar
import json
import secrets
from urllib.request import HTTPCookieProcessor, Request, build_opener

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
        with browser.open(request, timeout=20) as response:
            assert response.status == expected, (path, response.status)
            return json.load(response)

    call(
        "auth/register",
        "POST",
        {
            "email": f"learning-{secrets.token_hex(8)}@example.test",
            "password": secrets.token_urlsafe(24),
        },
        201,
    )
    try:
        profile = call("learning")
        csrf = profile["csrf_token"]
        assert not profile["personalized_analysis"] and not profile["skills"]
        setup = call(
            "onboarding/setup",
            "PUT",
            {
                "language": "python",
                "goal": "dsa",
                "experience": "some",
            },
        )
        call(
            "onboarding/assessment",
            "POST",
            {
                "assessment_id": setup["setup"]["assessment_id"],
                "answers": {question["id"]: 0 for question in setup["questions"]},
            },
        )
        lesson = call("curriculum/python/values")
        call(
            "curriculum/python/values/quiz",
            "POST",
            {
                "content_version": lesson["content_version"],
                "answers": {question["id"]: 0 for question in lesson["quiz"]},
            },
        )
        profile = call(
            "learning/preferences",
            "PUT",
            {
                "personalized_analysis": True,
                "teaching_style": "detailed",
            },
        )
        assert profile["teaching_style"] == "detailed"
        assert len(profile["skills"]) == 3 and len(profile["recent"]) == 4
        refreshed = call("learning/refresh", "POST")
        assert refreshed["skills"] == profile["skills"]
        assert len(refreshed["recent"]) == 4
        off = call("learning/preferences", "PUT", {"personalized_analysis": False})
        assert not off["skills"] and not off["recent"]
        call("auth/reset-learning", "POST")
        again = call("learning/preferences", "PUT", {"personalized_analysis": True})
        assert not again["skills"]
    finally:
        call("auth/profile", "DELETE", {"confirm": "DELETE"})
    print("PASS: learning evidence, refresh, preferences and reset on the local stack.")


if __name__ == "__main__":
    main()
