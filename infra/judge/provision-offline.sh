#!/usr/bin/env bash
set -euo pipefail
root=/var/lib/smartprep-judge
repo=$1
ctrl=$root/control
guest=$root/vm
ssh_options=(-i "$ctrl/setup-key" -o BatchMode=yes -o UserKnownHostsFile="$ctrl/known_hosts" -o StrictHostKeyChecking=yes)
run_ssh() { ssh "${ssh_options[@]}" -p 2228 judge-setup@127.0.0.1 "$@"; }

run_ssh 'command -v runsc; sudo docker image ls -q | wc -l'
tar -C "$repo" --exclude=__pycache__ -cf - scripts/judge_runner infra/judge |
    run_ssh 'sudo install -d /opt/smartprep-judge; sudo tar -C /opt/smartprep-judge -xf -'
run_ssh 'sudo install -d -m 0700 /etc/smartprep; sudo sh -c "umask 077; cat > /etc/smartprep/private-cases.json"' < "$ctrl/private-cases.json"
run_ssh 'set -eu
    sudo install -m 0644 /opt/smartprep-judge/infra/judge/guest.service /etc/systemd/system/smartprep-judge.service
    sudo install -m 0644 /opt/smartprep-judge/infra/judge/docker-daemon.json /etc/docker/daemon.json
    sudo systemctl daemon-reload
    sudo systemctl restart docker
    sudo docker info --format "{{range \$name, \$value := .Runtimes}}{{\$name}} {{end}}"
    sudo docker run --rm --pull=never --runtime=runsc --network=none --read-only --cap-drop=ALL \
      --security-opt=no-new-privileges --user=65534:65534 \
      python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 python -c "print(42)"
    sudo systemctl enable smartprep-judge.service
    sudo systemctl mask systemd-networkd-wait-online.service
    sudo systemctl disable ssh.service ssh.socket'

pid=$(cat "$guest/qemu.pid")
case "$pid" in ''|*[!0-9]*) exit 2 ;; esac
grep -azqF "$guest/guest.qcow2" "/proc/$pid/cmdline"
run_ssh 'sudo systemctl poweroff' || true
for attempt in $(seq 1 40); do
    if ! kill -0 "$pid" 2>/dev/null; then break; fi
    sleep 2
done
if kill -0 "$pid" 2>/dev/null; then echo "Guest did not power off"; exit 1; fi
bash "$repo/infra/judge/boot-offline.sh"
