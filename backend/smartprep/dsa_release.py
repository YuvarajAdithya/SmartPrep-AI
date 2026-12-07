"""Validate a source-only DSA release and pin its reviewed snapshot."""

import hashlib
import json
import re
from functools import cache
from importlib.resources import files
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, uuid5

RELEASE = "dsa-v1"
APPROVED = "b4a2140d5b4f2b2c070076a152a35750ebab19aae2a7515f446c03075dd32d6b"
PINNED = {"dsa-v1": APPROVED}
HOSTS = {
    "striver_a2z": "takeuforward.org",
    "leetcode_study_plans": "leetcode.com",
    "codewithharry": "archive.codewithharry.com",
    "apna_college": "www.youtube.com",
}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def fingerprint(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def catalog_id(kind, key):
    return str(uuid5(NAMESPACE_URL, f"smartprep:dsa:{kind}:{key}"))


def source_id(source):
    return catalog_id("source", source["key"])


def problem_id(problem):
    return catalog_id("problem", problem["slug"])


def version_id(problem, release=RELEASE):
    return catalog_id(release, problem["slug"])


def fail(reason):
    raise ValueError("DSA release: " + reason)


def expect_keys(row, keys):
    if not isinstance(row, dict) or set(row) != set(keys.split()):
        fail("record fields differ from the reviewed schema")


def check_url(value, hostname, query_allowed=False):
    if not isinstance(value, str) or len(value) > 500:
        fail("invalid URL")
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or parsed.netloc != hostname
        or parsed.fragment
        or (parsed.query and not query_allowed)
    ):
        fail("URL must identify the reviewed HTTPS publisher")
    return parsed


def check_entries(rows, key):
    if not isinstance(rows, list) or not rows:
        fail("release collections must be nonempty lists")
    values = [row.get(key) if isinstance(row, dict) else None for row in rows]
    if any(not isinstance(value, str) or not value for value in values):
        fail("record keys must be nonempty strings")
    if len(set(values)) != len(values):
        fail("duplicate record key")
    return set(values)


def validate(candidate):
    expect_keys(candidate, "release reviewed_on editor sources patterns problems")
    if not isinstance(candidate["release"], str) or not re.fullmatch(
        r"dsa-v[1-9][0-9]*", candidate["release"]
    ):
        fail("expected a release identifier such as dsa-v1")
    date = candidate["reviewed_on"]
    if not isinstance(date, str) or not DATE.fullmatch(date):
        fail("review date must use YYYY-MM-DD")
    if not isinstance(candidate["editor"], str) or not candidate["editor"].strip():
        fail("editor attribution is required")
    sources = candidate["sources"]
    if check_entries(sources, "key") != set(HOSTS):
        fail("the four source identities are required")
    for source in sources:
        expect_keys(source, "key name kind url scope rights access reviewed_on")
        if (
            source["kind"] not in ("sheet", "study_plan", "tutorial")
            or source["rights"] != "link_only"
            or source["access"] != "publicly_readable"
            or source["reviewed_on"] != date
        ):
            fail("source review and link-only rights are required")
        check_url(source["url"], HOSTS[source["key"]], source["key"] == "apna_college")
    patterns = candidate["patterns"]
    pattern_ids = check_entries(patterns, "id")
    for pattern in patterns:
        expect_keys(pattern, "id topic name recognize invariant trace cost pitfall")
        if not SLUG.fullmatch(pattern["id"]) or any(
            not isinstance(value, str) or not value.strip() for value in pattern.values()
        ):
            fail("invalid pattern guide")
    problems = candidate["problems"]
    check_entries(problems, "slug")
    platform_ids = set()
    for position, row in enumerate(problems, 1):
        expect_keys(
            row,
            "slug platform_id title pattern difficulty position source publisher "
            "url rights access reviewed_on",
        )
        check_url(row["url"], HOSTS["leetcode_study_plans"])
        if (
            not SLUG.fullmatch(row["slug"])
            or row["url"] != f"https://leetcode.com/problems/{row['slug']}/"
            or row["rights"] != "link_only"
            or row["access"] != "public_problem_page"
            or row["source"] != "leetcode_study_plans"
            or row["publisher"] != "LeetCode"
            or row["reviewed_on"] != date
            or type(row["position"]) is not int
            or row["position"] != position
            or row["difficulty"] not in ("easy", "medium", "hard")
            or not isinstance(row["pattern"], str)
            or row["pattern"] not in pattern_ids
            or not isinstance(row["title"], str)
            or not 0 < len(row["title"]) <= 200
            or type(row["platform_id"]) is not int
            or row["platform_id"] < 1
            or row["platform_id"] in platform_ids
        ):
            fail("problem lacks valid attribution, ordering or public access evidence")
        platform_ids.add(row["platform_id"])
    return candidate


@cache
def approved_release(release=RELEASE):
    if release not in PINNED:
        fail("release has no approval")
    payload = (
        files("smartprep").joinpath("dsa_assets", f"{release}.json").read_text(encoding="utf-8")
    )
    candidate = validate(json.loads(payload))
    if candidate["release"] != release or fingerprint(candidate) != PINNED[release]:
        fail("reviewed snapshot digest does not match")
    return candidate
