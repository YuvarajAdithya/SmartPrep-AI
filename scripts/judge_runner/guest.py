"""Single-job virtio worker, deployed inside the separate networkless Linux VM."""

import json
import os
import queue
import subprocess
import sys
import threading
from dataclasses import asdict
from pathlib import Path
from uuid import UUID

from .engine import Job, Verdict, evaluate
from .private_bundle import load
from .sandbox import DockerSandbox

DEVICE = "/dev/virtio-ports/org.smartprep.judge"
FRAME_LIMIT = 65536


def check_guest():
    vm = subprocess.run(
        ["systemd-detect-virt", "--vm"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    names = {item.name for item in Path("/sys/class/net").iterdir()}
    if vm.returncode or vm.stdout.strip() not in {"kvm", "qemu"} or names != {"lo"}:
        raise RuntimeError("Judge requires an offline dedicated KVM guest")


def main():
    check_guest()
    executor = DockerSandbox()
    digest, tests = load("/etc/smartprep/private-cases.json")
    messages = queue.Queue(maxsize=1)
    stopped = threading.Event()
    cancel = threading.Event()
    current_id = None
    with (
        open(DEVICE, "r+b", buffering=0) as writer,
        os.fdopen(os.dup(writer.fileno()), "rb", buffering=8192) as reader,
    ):

        def send(payload):
            frame = memoryview(json.dumps(payload, separators=(",", ":")).encode() + b"\n")
            while frame:
                size = writer.write(frame)
                if not size:
                    raise OSError("VM channel did not accept the frame")
                frame = frame[size:]

        def receive():
            nonlocal current_id
            try:
                while True:
                    raw = reader.readline(FRAME_LIMIT + 1)
                    if not raw or len(raw) > FRAME_LIMIT:
                        break
                    message = json.loads(raw)
                    if message == {"type": "hello"}:
                        messages.put_nowait(message)
                    elif message.get("type") == "cancel":
                        if message.get("submission_id") == current_id:
                            cancel.set()
                    elif message.get("type") == "job" and current_id is None:
                        current_id = message["submission_id"]
                        cancel.clear()
                        messages.put_nowait(message)
                    else:
                        break
            except (OSError, ValueError, KeyError, AttributeError, queue.Full):
                pass
            finally:
                stopped.set()
                cancel.set()

        threading.Thread(target=receive, daemon=True).start()
        while not stopped.is_set():
            try:
                payload = messages.get(timeout=0.5)
            except queue.Empty:
                continue
            if payload["type"] == "hello":
                send({"type": "ready", "bundle_digest": digest, "runtime": "runsc"})
                continue
            try:
                if payload["bundle_digest"] != digest:
                    raise ValueError("Mismatched private test bundle")
                job = Job(
                    UUID(payload["version_id"]),
                    payload["language"],
                    payload["source"],
                    payload["samples_only"],
                )
                verdict = evaluate(
                    job, executor, cancel.is_set, private_cases=tests[job.version_id]
                )
            except (ValueError, KeyError, TypeError):
                verdict = Verdict("infrastructure_error", 0, 0)
            current_id = None
            send({"type": "result", "submission_id": payload["submission_id"], **asdict(verdict)})
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError) as issue:
        # Startup failures only. Job data and process output stay out of logs.
        print(f"Judge guest startup failed: {type(issue).__name__}", file=sys.stderr)
        sys.exit(2)
