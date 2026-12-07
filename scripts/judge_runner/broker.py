"""Private bridge between the app's loopback routes and the VM serial socket."""

import argparse
import json
import os
import re
import select
import socket
import sys
import time
from pathlib import Path
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

FRAME_LIMIT = 65536
API = "http://127.0.0.1:5006/internal/judge/"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Api:
    def __init__(self, token):
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
            raise ValueError("Broker token is invalid")
        self.token = token
        self.opener = build_opener(ProxyHandler({}), NoRedirect())

    def call(self, endpoint, payload=None):
        request = Request(
            API + endpoint,
            data=json.dumps(payload or {}).encode(),
            headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json"},
        )
        with self.opener.open(request, timeout=5) as response:
            raw = response.read(FRAME_LIMIT + 1)
        if len(raw) > FRAME_LIMIT:
            raise ValueError("Broker API response too large")
        return json.loads(raw)


class Channel:
    def __init__(self, connection):
        self.connection = connection
        self.buffer = bytearray()

    def send(self, frame):
        data = json.dumps(frame, separators=(",", ":")).encode() + b"\n"
        if len(data) > FRAME_LIMIT:
            raise ValueError("Oversized VM frame")
        self.connection.sendall(data)

    def receive(self, timeout):
        deadline = time.monotonic() + timeout
        while b"\n" not in self.buffer:
            time_left = deadline - time.monotonic()
            if time_left <= 0 or not select.select([self.connection], [], [], time_left)[0]:
                return None
            chunk = self.connection.recv(min(8192, FRAME_LIMIT + 1 - len(self.buffer)))
            if not chunk:
                raise ConnectionError("VM channel closed")
            self.buffer.extend(chunk)
            if len(self.buffer) > FRAME_LIMIT:
                raise ValueError("VM frame exceeds its limit")
        raw, _, remainder = self.buffer.partition(b"\n")
        self.buffer = bytearray(remainder)
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("VM frame must be an object")
        return payload


def serve(channel, api, digest):
    channel.send({"type": "hello"})
    if channel.receive(40) != {"type": "ready", "bundle_digest": digest, "runtime": "runsc"}:
        raise RuntimeError("The offline VM did not attest its ready runtime and bundle")
    print("Offline judge VM ready", flush=True)
    while True:
        api.call("heartbeat", {"bundle_digest": digest})
        lease = api.call("claim")["lease"]
        if lease is None:
            time.sleep(1)
            continue
        identity = {"submission_id": lease["submission_id"], "token": lease.pop("token")}
        deadline = time.monotonic() + 160
        try:
            channel.send({"type": "job", **lease})
            cancelled = False
            while time.monotonic() < deadline:
                frame = channel.receive(1)
                if frame is not None:
                    if (
                        frame.get("type") != "result"
                        or frame.get("submission_id") != identity["submission_id"]
                    ):
                        raise ValueError("Unexpected judge result")
                    if not cancelled:
                        api.call(
                            "finish",
                            {
                                **identity,
                                "outcome": frame["status"],
                                "result": {
                                    key: frame[key] for key in ("passed", "total", "failed_sample")
                                },
                            },
                        )
                    break
                api.call("heartbeat", {"bundle_digest": digest})
                if not cancelled and not api.call("status", identity)["active"]:
                    channel.send({"type": "cancel", "submission_id": identity["submission_id"]})
                    cancelled = True
            else:
                raise TimeoutError("VM job exceeded its outer lease budget")
        except (OSError, KeyError, ValueError, RuntimeError):
            try:
                channel.send({"type": "cancel", "submission_id": identity["submission_id"]})
            except OSError:
                pass
            try:
                api.call(
                    "finish",
                    {
                        **identity,
                        "outcome": "infrastructure_error",
                        "result": {"passed": 0, "total": 0, "failed_sample": None},
                    },
                )
            except (OSError, RuntimeError, ValueError):
                pass
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("socket", type=Path)
    parser.add_argument("credentials", type=Path)
    args = parser.parse_args()
    if args.credentials.stat().st_mode & 0o077:
        raise RuntimeError("Keep broker credentials private")
    settings = json.loads(args.credentials.read_text(encoding="utf-8"))
    digest = settings["digest"]
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Invalid judge bundle digest")
    if os.path.islink(args.socket):
        raise RuntimeError("Refusing a symlinked VM endpoint")
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(5)
        connection.connect(str(args.socket))
        serve(Channel(connection), Api(settings["token"]), digest)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        print(f"Judge broker stopped: {type(error).__name__}", file=sys.stderr)
        sys.exit(1)
