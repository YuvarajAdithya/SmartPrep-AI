"""Real Compose integration checks against newly-created, disposable database schemas."""

import json
import os
import re
import subprocess
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/evidence/stage10"


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    values = dict(
        line.split("=", 1)
        for line in (ROOT / ".env").read_text().splitlines()
        if line and not line.startswith("#") and "=" in line
    )
    user = values.get("MYSQL_USER", "smartprep")
    assert re.fullmatch(r"[A-Za-z0-9_]+", user)
    database = "smartprep_check_" + uuid4().hex[:8]
    restored = "smartprep_check_" + uuid4().hex[:8]
    env = {**os.environ, "TEST_DATABASE_NAME": database, "COMPOSE_PARALLEL_LIMIT": "1"}
    results = []

    def command(args, *, stdin=None, timeout=180, check=True):
        result = subprocess.run(
            ["docker", "compose", *args],
            cwd=ROOT,
            env=env,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if check and result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        return result

    def sql(query):
        return command(
            [
                "exec",
                "-T",
                "mysql",
                "sh",
                "-c",
                'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot '
                "--connect-timeout=2 --batch --skip-column-names",
            ],
            stdin=query,
        ).stdout.strip()

    def record(name, action):
        start = time.monotonic()
        try:
            detail = action()
            row = {"check": name, "status": "PASS", "detail": detail}
        except Exception as error:
            row = {"check": name, "status": "FAIL", "detail": str(error)}
        row["seconds"] = round(time.monotonic() - start, 2)
        for key in ("MYSQL_PASSWORD", "MYSQL_ROOT_PASSWORD", "MYSQL_APP_PASSWORD"):
            row["detail"] = str(row["detail"]).replace(values.get(key, "__unset__"), "[redacted]")
        results.append(row)
        (EVIDENCE / f"{name}.log").write_text(row["detail"], encoding="utf-8")
        print(json.dumps({key: row[key] for key in ("check", "status", "seconds")}), flush=True)
        return row["status"] == "PASS"

    checks_args = [
        "-f",
        "compose.yaml",
        "-f",
        "compose.checks.yaml",
        "--profile",
        "checks",
        "run",
        "--rm",
        "--no-deps",
        "checks",
    ]
    created = []
    redis_key = "smartprep:acceptance:" + uuid4().hex
    try:
        for name in (database, restored):
            # Names are generated here; never accept a caller-selected database to drop.
            assert not sql(
                f"SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME='{name}';"
            )
            sql(
                f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci; "
                f"GRANT ALL ON `{name}`.* TO '{user}'@'%';"
            )
            created.append(name)
        if record("mysql-redis-integration", lambda: command(checks_args, timeout=180).stdout):

            def migrations():
                logs = []
                for args in (
                    ["alembic", "downgrade", "base"],
                    ["alembic", "upgrade", "head"],
                    ["alembic", "check"],
                ):
                    result = command([*checks_args, *args])
                    logs.append(result.stdout + result.stderr)
                return "\n".join(logs)

            record("mysql-migration-roundtrip", migrations)

        record(
            "celery-roundtrip",
            lambda: (
                command(
                    [
                        "exec",
                        "-T",
                        "worker",
                        "python",
                        "-c",
                        "from smartprep.tasks import ping; r=ping.delay().get(timeout=30); "
                        "assert r=={'status':'ok','stage':1}; print(r)",
                    ]
                ).stdout
            ),
        )

        def persistence():
            sql(
                f"CREATE TABLE `{database}`.persistence_probe "
                "(id INT PRIMARY KEY, label VARCHAR(64)); "
                f"INSERT INTO `{database}`.persistence_probe VALUES (1,'survived_restart');"
            )
            command(["exec", "-T", "redis", "redis-cli", "SET", redis_key, "survived_restart"])
            command(["restart", "mysql", "redis"])
            for attempt in range(60):
                try:
                    assert (
                        sql(f"SELECT label FROM `{database}`.persistence_probe WHERE id=1;")
                        == "survived_restart"
                    )
                    value = command(
                        ["exec", "-T", "redis", "redis-cli", "GET", redis_key]
                    ).stdout.strip()
                    assert value == "survived_restart"
                    return "MySQL row and Redis key survived service restart."
                except (RuntimeError, AssertionError):
                    if attempt == 59:
                        raise
                    time.sleep(1)

        record("restart-persistence", persistence)

        def backup_restore():
            dump = command(
                [
                    "exec",
                    "-T",
                    "mysql",
                    "sh",
                    "-c",
                    'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump -uroot '
                    "--single-transaction --set-gtid-purged=OFF --no-tablespaces " + database,
                ]
            ).stdout
            assert "CREATE TABLE" in dump
            sql(f"USE `{restored}`;\n" + dump)
            assert (
                sql(f"SELECT label FROM `{restored}`.persistence_probe WHERE id=1;")
                == "survived_restart"
            )
            revision = sql(f"SELECT version_num FROM `{restored}`.alembic_version;")
            assert revision == "0009_learning_intelligence"
            return "Backup restored into a separate empty database; row and schema revision match."

        record("mysql-backup-restore", backup_restore)

        def readiness():
            return command(
                [
                    "exec",
                    "-T",
                    "api",
                    "python",
                    "-c",
                    "import urllib.request,json; "
                    "url='http://127.0.0.1:5000/api/v1/health/ready'; "
                    "r=json.load(urllib.request.urlopen(url)); "
                    "assert r['status']=='ready'; print(r)",
                ]
            ).stdout

        record("readiness-after-restart", readiness)

        def runtime_privileges():
            grants = sql("SHOW GRANTS FOR 'smartprep_runtime'@'%';")
            assert "SELECT, INSERT, UPDATE, DELETE ON" in grants
            assert "ALL PRIVILEGES" not in grants and "GRANT OPTION" not in grants
            return "Application identity has schema-scoped DML only."

        record("mysql-runtime-privileges", runtime_privileges)
    finally:
        command(["exec", "-T", "redis", "redis-cli", "DEL", redis_key], check=False)
        for name in created:
            sql(f"DROP DATABASE `{name}`;")
        (EVIDENCE / "results.json").write_text(
            json.dumps(results, indent=2) + "\n", encoding="utf-8"
        )
    return int(any(row["status"] != "PASS" for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
