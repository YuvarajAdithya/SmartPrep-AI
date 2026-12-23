"""Constrained original practice drafts and independent validation."""

import ast
import hashlib
import inspect
import json

from .judge_catalog import JUDGE_VERSIONS
from .workspace import EXERCISES

VALIDATION_VERSION = "practice-validation-v1"
SCENARIOS = {
    "warming-steps": {
        "tide": ("Rising tide readings", "tide level readings"),
        "trail": ("Trail elevation changes", "trail elevation readings"),
        "greenhouse": ("Greenhouse temperature rises", "greenhouse temperature readings"),
    },
    "first-repeat": {
        "tiles": ("First repeated tile number", "tile numbers"),
        "parcels": ("First repeated parcel code", "parcel codes"),
        "tickets": ("First repeated ticket number", "ticket numbers"),
    },
}
CASES = {
    "warming-steps": [[], [0], [1, 1], [-2, 0, -1, 3], [3, 2, 1], [1, 2, 3]],
    "first-repeat": [[], [0], [1, 1], [-2, 0, -2, 0], [3, 2, 1], [1, 2, 1]],
}


def count_warming_steps(readings):
    return sum(a < b for a, b in zip(readings[:-1], readings[1:], strict=True))


def first_repeat(readings):
    seen = set()
    for index, value in enumerate(readings):
        if value in seen:
            return index
        seen.add(value)
    return -1


REFERENCES = {"warming-steps": count_warming_steps, "first-repeat": first_repeat}


def oracle(family, values):
    if family == "warming-steps":
        return sum(values[i] < values[i + 1] for i in range(len(values) - 1))
    return next((i for i, value in enumerate(values) if value in values[:i]), -1)


def mutants(family, values):
    if family == "warming-steps":
        pairs = list(zip(values[:-1], values[1:], strict=True))
        return [
            sum(a <= b for a, b in pairs),
            sum(a > b for a, b in pairs),
            int(any(a < b for a, b in pairs)),
        ]
    repeats = [i for i, value in enumerate(values) if value in values[:i]]
    return [
        next((i for i in range(1, len(values)) if values[i] == values[i - 1]), -1),
        repeats[-1] if repeats else -1,
        repeats[0] if repeats else 0,
    ]


def reference_source(family):
    return inspect.getsource(REFERENCES[family]).strip()


def parse_candidate(raw):
    if not isinstance(raw, str) or len(raw) > 16000:
        raise ValueError("Invalid draft size")
    raw = raw.strip()
    if raw.startswith("```json\n") and raw.endswith("\n```"):
        raw = raw[len("```json\n") : -len("\n```")]
    elif raw.startswith("```\n") and raw.endswith("\n```"):
        raw = raw[len("```\n") : -len("\n```")]
    try:
        candidate = json.loads(raw)
    except (ValueError, RecursionError) as error:
        raise ValueError("Draft must be a JSON object") from error
    if not isinstance(candidate, dict):
        raise ValueError("Draft must be an object")
    return candidate


def validate(candidate, family):
    if not isinstance(candidate, dict) or set(candidate) != {
        "family",
        "scenario",
        "reference",
        "tests",
    }:
        raise ValueError("Draft fields do not match")
    if family not in SCENARIOS or candidate["family"] != family:
        raise ValueError("Unexpected exercise family")
    scenario = candidate["scenario"]
    if not isinstance(scenario, str) or scenario not in SCENARIOS[family]:
        raise ValueError("Unknown scenario")
    source = candidate["reference"]
    if not isinstance(source, str) or len(source) > 2000:
        raise ValueError("Invalid reference")
    try:
        actual = ast.dump(ast.parse(source), include_attributes=False)
        expected = ast.dump(ast.parse(reference_source(family)), include_attributes=False)
    except (SyntaxError, ValueError, RecursionError) as error:
        raise ValueError("Invalid reference syntax") from error
    if actual != expected:
        raise ValueError("Reference differs from the reviewed implementation")
    tests = candidate["tests"]
    if not isinstance(tests, list) or not 5 <= len(tests) <= 12:
        raise ValueError("Provide 5 to 12 test cases")
    seen = set()
    detected = [False] * 3
    clean = []
    for case in tests:
        if not isinstance(case, dict) or set(case) != {"values", "expected"}:
            raise ValueError("Invalid test fields")
        values, result = case["values"], case["expected"]
        if (
            not isinstance(values, list)
            or len(values) > 32
            or any(type(value) is not int or not -100 <= value <= 100 for value in values)
            or type(result) is not int
        ):
            raise ValueError("Invalid test values")
        key = tuple(values)
        if key in seen:
            raise ValueError("Duplicate test input")
        seen.add(key)
        if result != oracle(family, values) or result != REFERENCES[family](values):
            raise ValueError("Test expectation differs from the oracle")
        detected = [
            old or value != result
            for old, value in zip(detected, mutants(family, values), strict=True)
        ]
        clean.append({"values": values, "expected": result})
    if () not in seen or not any(len(values) == 1 for values in seen) or not all(detected):
        raise ValueError("Tests must cover empty, singleton and common mistakes")
    title, subject = SCENARIOS[family][scenario]
    if family == "warming-steps":
        statement = (
            f"Given {subject}, count the readings strictly greater than the reading immediately "
            "before them. Equal readings do not count."
        )
    else:
        statement = (
            f"Scan {subject} from left to right. Return the zero-based index of the first value "
            "that appeared earlier, or -1 when all values are distinct."
        )
    return {
        "family": family,
        "scenario": scenario,
        "title": title,
        "statement": statement,
        "constraints": "The list may be empty and contains at most 32 integers from -100 to 100.",
        "reference": reference_source(family),
        "tests": clean,
        "validation_version": VALIDATION_VERSION,
    }


def fallback(family, index=0):
    scenario = list(SCENARIOS[family])[index % len(SCENARIOS[family])]
    return validate(
        {
            "family": family,
            "scenario": scenario,
            "reference": reference_source(family),
            "tests": [
                {"values": values, "expected": oracle(family, values)} for values in CASES[family]
            ],
        },
        family,
    )


def prompt_for(family, index=0):
    scenarios = list(SCENARIOS[family])
    offset = index % len(scenarios)
    scenarios = scenarios[offset:] + scenarios[:offset]
    example = {
        "family": family,
        "scenario": scenarios[0],
        "reference": reference_source(family),
        "tests": [
            {"values": values, "expected": oracle(family, values)} for values in CASES[family]
        ],
    }
    return (
        "Draft one original programming practice exercise as a JSON object only. "
        "Choose a scenario from the supplied list. Copy the reference implementation exactly. "
        "Provide 5 to 12 distinct test inputs including empty and singleton lists, duplicates, "
        "increases and decreases. Compute expected results. No markdown or extra fields.\n"
        f"Allowed scenarios, in preferred order: {json.dumps(scenarios)}\n"
        f"Example format: {json.dumps(example)}"
    )


def draft_schema(family):
    return {
        "type": "object",
        "required": ["family", "scenario", "reference", "tests"],
        "additionalProperties": False,
        "properties": {
            "family": {"type": "string", "enum": [family]},
            "scenario": {"type": "string", "enum": list(SCENARIOS[family])},
            "reference": {"type": "string", "enum": [reference_source(family)]},
            "tests": {
                "type": "array",
                "minItems": 5,
                "maxItems": 12,
                "items": {
                    "type": "object",
                    "required": ["values", "expected"],
                    "additionalProperties": False,
                    "properties": {
                        "values": {
                            "type": "array",
                            "maxItems": 32,
                            "items": {"type": "integer", "minimum": -100, "maximum": 100},
                        },
                        "expected": {"type": "integer", "minimum": -1, "maximum": 32},
                    },
                },
            },
        },
    }


def fingerprint(content):
    return hashlib.sha256(
        json.dumps(content, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def public_content(content, language):
    family = content["family"]
    examples = sorted(
        content["tests"], key=lambda case: (len(case["values"]) < 2, len(case["values"]))
    )[:2]
    return {
        key: content[key]
        for key in ("family", "title", "statement", "constraints", "validation_version")
    } | {
        "examples": examples,
        "starter": EXERCISES[family]["starters"][language],
    }


def judge_version(content):
    return JUDGE_VERSIONS[content["family"]]
