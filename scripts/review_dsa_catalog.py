"""Validate a candidate or verify the pinned approved DSA release."""

import argparse
import json
from pathlib import Path

from smartprep.dsa_release import approved_release, fingerprint, validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    if args.candidate:
        release = validate(json.loads(args.candidate.read_text(encoding="utf-8")))
        status = "validated"
    else:
        release = approved_release()
        status = "approved"
    print(
        json.dumps(
            {
                "release": release["release"],
                "status": status,
                "sha256": fingerprint(release),
                "source_count": len(release["sources"]),
                "problem_count": len(release["problems"]),
                "pattern_count": len(release["patterns"]),
            }
        )
    )


if __name__ == "__main__":
    main()
