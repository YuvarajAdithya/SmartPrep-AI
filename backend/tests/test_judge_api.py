from uuid import uuid4

from redis.exceptions import ConnectionError
from test_workspace import ORIGIN, register

PUBLIC = "/api/v1/judge"
PRIVATE = "/internal/judge/"
DIGEST = "a" * 64
AUTH = {"Authorization": "Bearer " + "b" * 43}


def test_student_judge_lifecycle(app, client):
    assert client.get(PUBLIC).status_code == 401
    csrf = register(client, "judge-owner@example.test")
    other = app.test_client()
    other_csrf = register(other, "other-judge-student@example.test")
    headers = {**ORIGIN, "X-CSRF-Token": csrf}
    source = "def count_warming_steps(readings):\n    return 0\n"
    payload = {
        "exercise": "warming-steps",
        "language": "python",
        "source": source,
        "samples_only": True,
        "key": str(uuid4()),
    }

    def submit(**changes):
        return client.post(PUBLIC, headers=headers, json={**payload, **changes})

    def broker(route, body=None):
        return client.post(PRIVATE + route, headers=AUTH, json=body or {})

    assert client.get(PUBLIC).json == {"available": False, "submissions": []}
    assert submit().status_code == 503
    assert broker("heartbeat", {"bundle_digest": DIGEST}).status_code == 403
    app.config.update(JUDGE_WORKER_TOKEN="b" * 43, JUDGE_BUNDLE_DIGEST=DIGEST)
    cache = app.extensions["redis"]
    assert client.post(PRIVATE + "claim", json={}).status_code == 403
    assert broker("claim").status_code == 503
    assert broker("heartbeat", {"bundle_digest": "wrong"}).status_code == 409
    cache.setex.side_effect = ConnectionError
    assert broker("heartbeat", {"bundle_digest": DIGEST}).status_code == 503
    cache.setex.side_effect = None
    assert broker("heartbeat", {"bundle_digest": DIGEST}).json == {"ready": True}
    cache.get.return_value = DIGEST.encode()
    assert broker("claim").json == {"lease": None}
    assert submit(exercise="unknown").status_code == 400
    assert submit(source="").status_code == 400
    assert client.post(PUBLIC, headers=ORIGIN, json=payload).status_code == 403
    accepted = submit()
    assert accepted.status_code == 202
    identifier = accepted.json["id"]
    assert submit().json == {"id": identifier}
    assert other.get(PUBLIC).json["submissions"] == []
    own = client.get(PUBLIC).json["submissions"][0]
    assert own["id"] == identifier and own["state"] == "queued"
    assert "source" not in own and "bundle_digest" not in own
    path = f"{PUBLIC}/{identifier}/cancel"
    assert (
        other.post(path, headers={**ORIGIN, "X-CSRF-Token": other_csrf}, json={}).status_code == 404
    )
    lease = broker("claim").json["lease"]
    assert lease["source"] == source and lease["bundle_digest"] == DIGEST
    key = {"submission_id": identifier, "token": lease["token"]}
    assert broker("status", {}).status_code == 400
    assert broker("status", {**key, "token": "bad"}).status_code == 400
    assert broker("status", key).json == {"active": True}
    result = {"passed": 2, "total": 2, "failed_sample": None}
    assert broker("finish", {**key, "outcome": "samples_passed", "result": {}}).status_code == 400
    assert broker("finish", {**key, "outcome": "accepted", "result": result}).status_code == 400
    assert broker("finish", {**key, "outcome": "samples_passed", "result": result}).json == {
        "applied": True
    }
    assert broker("status", key).json == {"active": False}
    own = client.get(PUBLIC).json["submissions"][0]
    assert own["outcome"] == "samples_passed" and own["result"] == result
    assert client.post(path, headers=headers, json={}).status_code == 404
    next_id = submit(key=str(uuid4()), samples_only=False).json["id"]
    assert client.post(f"{PUBLIC}/{next_id}/cancel", headers=headers, json={}).json == {
        "cancelled": True
    }
    exported = client.get("/api/v1/auth/export").json["judge_runs"]
    assert len(exported) == 2
    assert any(row.get("source") == source for row in exported)
    assert all("lease_hash" not in row for row in exported)
