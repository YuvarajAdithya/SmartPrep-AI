"""Verify non-root MySQL can initialize an empty, disposable named volume."""

import json
import os
import secrets
import subprocess
import time
from pathlib import Path
from uuid import uuid4


def main():
    token = uuid4().hex
    name = f"smartprep-firstboot-{token}"
    volume = f"smartprep-firstboot-{token}"
    env = {
        **os.environ,
        "MYSQL_ROOT_PASSWORD": secrets.token_urlsafe(32),
        "MYSQL_APP_PASSWORD": secrets.token_urlsafe(32),
    }

    def docker(*args, check=True):
        result = subprocess.run(
            ["docker", *args], capture_output=True, text=True, env=env, timeout=120
        )
        if check and result.returncode:
            raise RuntimeError(result.stderr[-1500:])
        return result

    if docker("volume", "inspect", volume, check=False).returncode == 0:
        raise RuntimeError("Refusing to reuse an existing volume")
    if docker("inspect", name, check=False).returncode == 0:
        raise RuntimeError("Refusing to reuse an existing container")
    created = False
    try:
        docker("volume", "create", volume)
        created = True
        docker(
            "run",
            "-d",
            "--name",
            name,
            "--network=none",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--memory=1g",
            "--pids-limit=256",
            "--mount",
            f"type=volume,source={volume},target=/var/lib/mysql",
            "--env",
            "MYSQL_ROOT_PASSWORD",
            "--env",
            "MYSQL_DATABASE=firstboot_check",
            "--env",
            "MYSQL_APP_PASSWORD",
            "smartprep-stage11-mysql:latest",
        )
        for attempt in range(60):
            result = docker(
                "exec",
                name,
                "sh",
                "-c",
                'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -D firstboot_check -Nse "SELECT 42"',
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip() == "42":
                break
            state = json.loads(docker("inspect", name).stdout)[0]["State"]
            if not state["Running"]:
                raise RuntimeError(
                    "Fresh MySQL initialization stopped: " + docker("logs", name).stdout[-1500:]
                )
            if attempt == 59:
                raise RuntimeError(
                    "Fresh MySQL initialization did not become ready within 120 seconds"
                )
            time.sleep(2)
        assert docker("exec", name, "id", "-u").stdout.strip() == "999"
        assert (
            docker(
                "exec",
                name,
                "sh",
                "-c",
                "test ! -e /usr/local/bin/gosu && test ! -d /usr/lib/mysqlsh",
            ).returncode
            == 0
        )
        record = {
            "status": "PASS",
            "uid": 999,
            "empty_volume_initialization": True,
            "application_database_untouched": True,
            "removed_unused_tools": True,
        }
        evidence = Path(__file__).resolve().parents[1] / "docs/evidence/stage11"
        evidence.mkdir(parents=True, exist_ok=True)
        (evidence / "mysql-firstboot.json").write_text(json.dumps(record, indent=2) + "\n")
        print(json.dumps(record))
    finally:
        # Only the random container/volume created above are removed.
        if created:
            docker("rm", "-f", name, check=False)
            docker("volume", "rm", volume)


if __name__ == "__main__":
    main()
