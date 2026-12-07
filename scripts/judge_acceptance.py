"""Exercise the local public judge routes using known reference programs."""

import json
import time
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4

from judge_runner.__main__ import FIXTURES
from judge_runner.catalog import REPEAT, WARMING

ORIGIN = "http://127.0.0.1:8086"


def main():
    http = build_opener(HTTPCookieProcessor(CookieJar()))
    headers = {"Origin": ORIGIN, "Content-Type": "application/json"}
    try:
        with http.open(Request(ORIGIN + "/internal/judge/claim", data=b"{}"), timeout=10):
            raise AssertionError("The web proxy exposed a broker route")
    except HTTPError as error:
        assert error.code == 404

    def api(path, *, body=None, method=None):
        request = Request(
            ORIGIN + "/api/v1" + path,
            data=None if body is None else json.dumps(body).encode(),
            headers=headers,
            method=method,
        )
        with http.open(request, timeout=10) as response:
            return json.load(response)

    email = f"local-judge-check-{uuid4()}@example.test"
    api("/auth/register", body={"email": email, "password": "local acceptance " + uuid4().hex})
    headers["X-CSRF-Token"] = api("/workspace")["csrf_token"]

    def evaluate(exercise, language, source, expected, *, samples=False):
        payload = {
            "exercise": exercise,
            "language": language,
            "source": source,
            "samples_only": samples,
            "key": str(uuid4()),
        }
        identifier = api("/judge", body=payload)["id"]
        assert api("/judge", body=payload)["id"] == identifier
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            history = api("/judge")["submissions"]
            row = next(item for item in history if item["id"] == identifier)
            if row["state"] not in {"queued", "running"}:
                assert "source" not in row and "bundle_digest" not in row
                assert row["outcome"] == expected, (exercise, language, expected, row["outcome"])
                result = row["result"]
                assert set(result) == {"passed", "total", "failed_sample"}
                if expected in {"accepted", "samples_passed"}:
                    assert result["passed"] == result["total"] and result["total"] >= 2
                    assert result["failed_sample"] is None
                print(exercise, language, expected, result, flush=True)
                return result["passed"]
            time.sleep(1)
        raise RuntimeError(f"Timed out waiting for {exercise} in {language}")

    try:
        assert api("/judge")["available"], "The offline judge is unavailable"
        total = sum(
            evaluate(problem.slug, language, source, "accepted")
            for problem in (WARMING, REPEAT)
            for language, source in FIXTURES[problem.version_id].items()
        )
        print(f"Six full programs passed {total} cases.", flush=True)
        evaluate(
            "warming-steps",
            "python",
            FIXTURES[WARMING.version_id]["python"],
            "samples_passed",
            samples=True,
        )
        for source, verdict in (
            ("def count_warming_steps(a):\n    return -99\n", "wrong_answer"),
            ("def count_warming_steps(a\n", "compilation_error"),
            ("def count_warming_steps(a):\n    raise ValueError('test')\n", "runtime_error"),
            ("def count_warming_steps(a):\n    while True:\n        pass\n", "time_limit"),
            ("def count_warming_steps(a):\n    print('x' * 50000)\n", "output_limit"),
        ):
            evaluate("warming-steps", "python", source, verdict, samples=True)
        exported = api("/auth/export")
        assert sum(row["verdict"] == "accepted" for row in exported["submissions"]) == 6
        assert len(exported["judge_runs"]) == 12
        print("Submission history, export and idempotency passed.", flush=True)
    finally:
        api("/auth/profile", body={"confirm": "DELETE"}, method="DELETE")


if __name__ == "__main__":
    main()
