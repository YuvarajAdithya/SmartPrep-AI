#!/usr/bin/env bash
set -euo pipefail
guest=/var/lib/smartprep-judge/vm
if [[ -e "$guest/qemu.pid" ]] && kill -0 "$(cat "$guest/qemu.pid")" 2>/dev/null; then
    echo "The judge VM is already running. Power it off before starting this boot." >&2
    exit 1
fi
test -f "$guest/guest.qcow2"
test ! -e "$guest/virtio.sock"
test ! -e "$guest/qmp.sock"
runuser -u smartprep-vm -- qemu-system-x86_64 \
    -machine q35,accel=kvm -cpu host -smp 2 -m 2048 \
    -nodefaults -display none -monitor none -qmp "unix:$guest/qmp.sock,server=on,wait=off" \
    -serial "file:$guest/offline-console.log" \
    -drive "file=$guest/guest.qcow2,if=virtio,format=qcow2" -nic none \
    -device virtio-serial-pci \
    -chardev "socket,id=judge,path=$guest/virtio.sock,server=on,wait=off" \
    -device virtserialport,chardev=judge,name=org.smartprep.judge \
    -daemonize -pidfile "$guest/qemu.pid"
echo "Offline VM booted with one private virtio channel and no network device."
