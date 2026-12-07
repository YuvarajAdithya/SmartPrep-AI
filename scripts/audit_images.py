"""Scan complete local runtime images sequentially; no vulnerability suppressions."""

import argparse
import json
import os
import subprocess
from collections import Counter
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trivy", default="trivy")
    parser.add_argument("--cache-dir", default="/var/cache/smartprep-trivy")
    parser.add_argument("--skip-db-update", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = root / "docs/evidence/runtime"
    output.mkdir(parents=True, exist_ok=True)
    # Resolved config contains credentials; consume in memory and never log it.
    config = json.loads(
        subprocess.check_output(
            ["docker", "compose", "--profile", "ai", "config", "--format", "json"],
            cwd=root,
            text=True,
        )
    )
    env = {**os.environ, "GOMEMLIMIT": "768MiB", "GOMAXPROCS": "2"}
    common = [args.trivy, "image", "--cache-dir", args.cache_dir]
    if not args.skip_db_update:
        subprocess.run([*common, "--download-db-only", "--timeout", "10m"], env=env, check=True)
    reports = []
    blocked = False
    for service in ("api", "web", "mysql", "redis", "ollama"):
        image = config["services"][service].get("image", f"{config['name']}-{service}:latest")
        destination = output / f"image-{service}-audit.json"
        # A tool failure aborts: do not report an old report as a fresh scan.
        temporary = destination.with_suffix(".pending.json")
        subprocess.run(
            [
                *common,
                "--scanners",
                "vuln",
                "--parallel",
                "1",
                "--skip-db-update",
                "--timeout",
                "15m",
                "--format",
                "json",
                "--output",
                str(temporary),
                image,
            ],
            env=env,
            check=True,
            timeout=960,
        )
        data = json.loads(temporary.read_text())
        findings = [v for r in data.get("Results", []) for v in r.get("Vulnerabilities", [])]
        counts = dict(Counter(v["Severity"] for v in findings))
        fixable = sum(bool(v.get("FixedVersion")) for v in findings)
        blocked |= bool(counts.get("CRITICAL", 0) or counts.get("HIGH", 0) or fixable)
        reports.append(
            {
                "image": service,
                "scan": "COMPLETE",
                "counts": counts,
                "fixable_records": fixable,
                "created_at": data.get("CreatedAt"),
                "artifact_id": data.get("ArtifactID"),
            }
        )
        temporary.replace(destination)
        print(json.dumps(reports[-1]), flush=True)
    (output / "image-scan-completion.json").write_text(json.dumps(reports, indent=2) + "\n")
    # Unfixed Low/Medium vendor advisories remain visible for review; no suppression.
    return 2 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
