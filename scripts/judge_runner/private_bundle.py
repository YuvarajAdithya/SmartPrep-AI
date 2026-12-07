"""Generate and load deployment-private tests without exposing expected output to the sandbox."""

import argparse
import hashlib
import json
import os
import secrets
from pathlib import Path

from .catalog import PROBLEMS, WARMING, Case


def answer(problem, values):
    if problem == WARMING:
        return sum(values[i] > values[i - 1] for i in range(1, len(values)))
    for index, value in enumerate(values):
        if value in values[:index]:
            return index
    return -1


def generate(path):
    payload = {}
    for version, problem in PROBLEMS.items():
        values = [[secrets.randbelow(201) - 100 for _ in range(n)] for n in (1, 7, 19)]
        if problem != WARMING:
            values[-1].append(values[-1][3])
        payload[str(version)] = [
            {"values": item, "expected": answer(problem, item)} for item in values
        ]
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as output:
        output.write(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())


def load(path):
    data = Path(path).read_bytes()
    if len(data) > 16384:
        raise ValueError("Private bundle exceeds the deployment size limit")
    payload = json.loads(data)
    if not isinstance(payload, dict) or set(payload) != {str(version) for version in PROBLEMS}:
        raise ValueError("Private bundle must match the approved version inventory")
    tests = {}
    for version, problem in PROBLEMS.items():
        entries = payload[str(version)]
        if not isinstance(entries, list) or not 1 <= len(entries) <= 18:
            raise ValueError("Invalid number of private cases")
        cases = []
        for item in entries:
            values = item["values"]
            expected = item["expected"]
            if (
                not isinstance(values, list)
                or len(values) > 128
                or any(type(value) is not int or not -100 <= value <= 100 for value in values)
                or type(expected) is not int
                or expected != answer(problem, values)
            ):
                raise ValueError("Private case disagrees with the reference")
            cases.append(Case(tuple(values), expected, False))
        tests[version] = tuple(cases)
    return hashlib.sha256(data).hexdigest(), tests


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    if args.generate:
        generate(args.path)
    digest, _ = load(args.path)
    print(digest)
