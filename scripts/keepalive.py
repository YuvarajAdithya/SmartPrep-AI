"""Keep a Windows-launched WSL session alive while this local stack is running."""

import fcntl
import subprocess
import time

# WSL systemd services alone do not keep the distribution alive. This process
# is launched by wsl.exe, owns no application data and exits when the stack stops.
with open("/run/smartprep-stage10-keepalive.lock", "w") as lock:
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit(0) from None
    while True:
        result = subprocess.run(
            [
                "docker",
                "ps",
                "-q",
                "--filter",
                "label=com.docker.compose.project=smartprep-stage10",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode or not result.stdout.strip():
            break
        time.sleep(30)
