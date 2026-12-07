from copy import deepcopy

import pytest

from smartprep.dsa_release import APPROVED, approved_release, fingerprint, validate
from smartprep.models import ExternalProgress, ProblemVersion, Submission

URL = "/api/v1/dsa"
ORIGIN = {"Origin": "https://127.0.0.1:8086"}


def register(client, email="dsa-student@example.test"):
    response = client.post(
        "/api/v1/auth/register",
        headers=ORIGIN,
        json={
            "email": email,
            "password": "verified dsa testing password",
        },
    )
    assert response.status_code == 201
    return client.get(URL).json


def save(client, token, version, status, origin=ORIGIN):
    return client.put(
        URL + "/progress/" + version,
        headers={**origin, "X-CSRF-Token": token},
        json={"status": status},
    )


def test_catalog_contains_only_approved_links_and_original_guides(client):
    assert client.get(URL).status_code == 401
    catalog = register(client)
    assert catalog["release"] == "dsa-v1"
    assert len(catalog["sources"]) == 4
    assert len(catalog["patterns"]) == len(catalog["problems"]) == 12
    assert {source["kind"] for source in catalog["sources"]} == {"study_plan", "sheet", "tutorial"}
    assert [item["position"] for item in catalog["problems"]] == list(range(1, 13))
    assert {item["pattern"] for item in catalog["problems"]} == {
        pattern["id"] for pattern in catalog["patterns"]
    }
    for item in catalog["problems"]:
        assert item["hosting"] == "external" and item["version"] == 1
        assert item["rights"] == "link_only" and item["progress"] == "not_started"
        assert not {"statement", "solution", "tests"} & item.keys()
        assert item["url"].startswith("https://leetcode.com/problems/")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("approval", "draft"),
        ("content_hash", "unknown"),
        ("statement", "not link-only"),
    ],
)
def test_unapproved_or_modified_version_never_serves_or_accepts_progress(app, client, field, value):
    catalog = register(client)
    item = catalog["problems"][0]
    with app.extensions["db_sessions"].begin() as db:
        setattr(db.get(ProblemVersion, item["version_id"]), field, value)
    public_versions = {row["version_id"] for row in client.get(URL).json["problems"]}
    assert item["version_id"] not in public_versions
    assert save(client, catalog["csrf_token"], item["version_id"], "attempted").status_code == 404


def test_self_report_is_private_idempotent_and_resettable(app, client):
    student = register(client)
    token, version = student["csrf_token"], student["problems"][0]["version_id"]
    assert save(client, token, version, "accepted").status_code == 400
    assert save(client, token, "unknown", "attempted").status_code == 404
    assert save(client, "bad", version, "attempted").status_code == 403
    assert save(client, token, version, "attempted", origin={}).status_code == 403
    assert save(client, token, version, "attempted").status_code == 200
    assert save(client, token, version, "self_reported").status_code == 200
    assert save(client, token, version, "self_reported").status_code == 200
    assert client.get(URL).json["problems"][0]["progress"] == "self_reported"

    other = app.test_client()
    outsider = register(other, email="dsa-other@example.test")
    assert outsider["problems"][0]["progress"] == "not_started"
    assert other.get("/api/v1/auth/export").json["external_dsa_progress"] == []
    export = client.get("/api/v1/auth/export").json
    assert len(export["external_dsa_progress"]) == 1
    assert export["submissions"] == []
    assert save(other, outsider["csrf_token"], version, "attempted").status_code == 200
    assert save(other, outsider["csrf_token"], version, "not_started").status_code == 200
    response = client.post("/api/v1/auth/reset-learning", headers={**ORIGIN, "X-CSRF-Token": token})
    assert response.status_code == 200
    assert client.get(URL).json["problems"][0]["progress"] == "not_started"
    assert save(client, token, version, "attempted").status_code == 200
    deleted = client.delete(
        "/api/v1/auth/profile",
        json={"confirm": "DELETE"},
        headers={**ORIGIN, "X-CSRF-Token": token},
    )
    assert deleted.status_code == 200
    with app.extensions["db_sessions"]() as db:
        assert db.query(ExternalProgress).count() == 0
        assert db.query(Submission).count() == 0


def test_review_preserves_source_origin_and_approved_digest():
    release = approved_release()
    assert fingerprint(release) == APPROVED
    candidate = deepcopy(release)
    candidate["problems"][0]["title"] = "Proposed title"
    assert fingerprint(validate(candidate)) != APPROVED
    candidate["problems"][0]["url"] = "https://unknown.example/two-sum/"
    with pytest.raises(ValueError, match="reviewed HTTPS publisher"):
        validate(candidate)
    candidate = deepcopy(release)
    candidate["problems"][0]["statement"] = "Third-party statement field"
    with pytest.raises(ValueError, match="record fields"):
        validate(candidate)
    candidate = deepcopy(release)
    candidate["problems"][1]["slug"] = candidate["problems"][0]["slug"]
    with pytest.raises(ValueError, match="duplicate"):
        validate(candidate)
    with pytest.raises(ValueError, match="no approval"):
        approved_release("dsa-v2")
