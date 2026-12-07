"""Controlled Docker isolation probes, not a public judge or a sandbox-escape proof."""

import json
import subprocess
from uuid import uuid4

IMAGE = "python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7"


def docker(*args, **kwargs):
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=30, **kwargs)


def probe(name, source, *, memory="128m", timeout=10, expected=0, oom=False, wall=False):
    container = f"smartprep-probe-{name}-{uuid4().hex[:10]}"
    command = [
        "docker",
        "run",
        "--name",
        container,
        "--pull=never",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=65534:65534",
        "--pids-limit=32",
        "--cpus=0.5",
        f"--memory={memory}",
        f"--memory-swap={memory}",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=8m",
        IMAGE,
        "python",
        "-c",
        source,
    ]
    try:
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
            passed = not wall and result.returncode == expected
            detail = result.stdout.strip() or result.stderr[-500:]
        except subprocess.TimeoutExpired:
            docker("kill", container)
            passed, detail = wall, "Stopped at host wall deadline"
        state = json.loads(docker("inspect", container).stdout)[0]
        if oom:
            passed = state["State"]["OOMKilled"] is True
        config = state["HostConfig"]
        passed = passed and config["NetworkMode"] == "none" and config["ReadonlyRootfs"]
        print(
            json.dumps(
                {
                    "probe": name,
                    "passed": passed,
                    "detail": detail,
                    "oom_killed": state["State"]["OOMKilled"],
                }
            ),
            flush=True,
        )
        return passed
    finally:
        docker("rm", "-f", container)


def output_probe():
    """Enforce a bounded host-side sink; Docker itself does not cap stdout bytes."""
    name = "smartprep-probe-output-" + uuid4().hex[:10]
    command = [
        "docker",
        "run",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=65534:65534",
        "--memory=64m",
        "--memory-swap=64m",
        "--pids-limit=16",
        "--cpus=0.5",
        IMAGE,
        "python",
        "-c",
        "import os; [os.write(1,b'x'*8192) for _ in range(128)]",
    ]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    received = 0
    try:
        while received < 32768:
            chunk = process.stdout.read(min(4096, 32768 - received))
            if not chunk:
                break
            received += len(chunk)
        # Close the pipe before waiting: the Docker CLI may otherwise block
        # writing its already-buffered output after the container is killed.
        process.stdout.close()
        docker("kill", name)
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
        state = json.loads(docker("inspect", name).stdout)[0]["State"]
        passed = received == 32768 and not state["Running"]
        print(
            json.dumps(
                {
                    "probe": "bounded_output",
                    "passed": passed,
                    "captured_bytes": received,
                    "limit_bytes": 32768,
                }
            ),
            flush=True,
        )
        return passed
    finally:
        if process.poll() is None:
            docker("kill", name)
            process.kill()
            process.wait(timeout=10)
        if not process.stdout.closed:
            process.stdout.close()
        docker("rm", "-f", name)


def main():
    results = [
        probe(
            "identity_and_syscalls",
            """
import os
assert os.geteuid() == 65534
status = open('/proc/self/status').read()
assert 'NoNewPrivs:\\t1' in status and 'Seccomp:\\t2' in status
print('non-root, no-new-privileges and seccomp verified')
""",
        ),
        probe(
            "filesystem",
            """
from pathlib import Path
try:
    Path('/probe').write_text('blocked')
    raise AssertionError('Root filesystem writable')
except PermissionError:
    pass
except OSError as exc:
    assert exc.errno == 30
assert not Path('/var/run/docker.sock').exists()
Path('/tmp/probe').write_text('temporary')
print('root writes denied; temporary storage works; no daemon socket')
""",
        ),
        probe(
            "network",
            """
import socket
s=socket.socket(); s.settimeout(2)
assert s.connect_ex(('1.1.1.1',53)) != 0
print('external connection denied')
""",
        ),
        probe("memory", "a=bytearray(256*1024*1024)", memory="64m", oom=True),
        probe("wall_time", "while True: pass", timeout=3, wall=True),
        probe(
            "process_limit",
            """
import os, signal, time
children=[]
blocked=False
try:
    for _ in range(40):
        try:
            pid=os.fork()
        except OSError as exc:
            assert exc.errno == 11
            blocked=True
            break
        if pid == 0:
            time.sleep(10)
            os._exit(0)
        children.append(pid)
    assert blocked and len(children)<32
    print('process creation capped:',len(children))
finally:
    for pid in children:
        os.kill(pid,signal.SIGKILL)
        os.waitpid(pid,0)
""",
        ),
        output_probe(),
    ]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
