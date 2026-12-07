#!/usr/bin/env bash
set -euo pipefail
root=/var/lib/smartprep-judge
cd "$root"
test -f noble-server-cloudimg-amd64.img
gpgv --keyring /usr/share/keyrings/ubuntu-cloudimage-keyring.gpg SHA256SUMS.gpg SHA256SUMS
grep -E '[ *]noble-server-cloudimg-amd64\.img$' SHA256SUMS | sha256sum -c -
if ! id smartprep-vm >/dev/null 2>&1; then
    useradd --system --user-group --groups kvm --home-dir "$root/vm" --shell /usr/sbin/nologin smartprep-vm
fi
chgrp smartprep-vm "$root"
chmod 0710 "$root"
install -d -o smartprep-vm -g smartprep-vm -m 0700 "$root/vm"
install -d -m 0700 "$root/control"
test ! -e "$root/vm/guest.qcow2"
test ! -e "$root/control/setup-key"
ssh-keygen -q -t ed25519 -N '' -f "$root/control/setup-key"
cat > "$root/control/user-data" <<EOF
#cloud-config
hostname: smartprep-judge
manage_etc_hosts: true
ssh_pwauth: false
disable_root: true
users:
  - name: judge-setup
    shell: /bin/bash
    sudo: ALL=(ALL) NOPASSWD:ALL
    lock_passwd: true
    ssh_authorized_keys:
      - $(cat "$root/control/setup-key.pub")
package_update: true
packages:
  - docker.io
  - ca-certificates
  - curl
  - gnupg
EOF
printf 'instance-id: smartprep-judge-stage8\nlocal-hostname: smartprep-judge\n' > "$root/control/meta-data"
cloud-localds "$root/vm/seed.img" "$root/control/user-data" "$root/control/meta-data"
chgrp smartprep-vm "$root/vm/seed.img"
chmod 0440 "$root/vm/seed.img"
chgrp smartprep-vm "$root/noble-server-cloudimg-amd64.img"
chmod 0440 "$root/noble-server-cloudimg-amd64.img"
runuser -u smartprep-vm -- qemu-img create -f qcow2 -F qcow2 \
    -b "$root/noble-server-cloudimg-amd64.img" "$root/vm/guest.qcow2" 10G
runuser -u smartprep-vm -- qemu-system-x86_64 \
    -machine q35,accel=kvm -cpu host -smp 2 -m 2048 \
    -display none -monitor none -serial "file:$root/vm/console.log" \
    -drive "file=$root/vm/guest.qcow2,if=virtio,format=qcow2" \
    -drive "file=$root/vm/seed.img,if=virtio,format=raw,readonly=on" \
    -nic user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:2228-:22 \
    -daemonize -pidfile "$root/vm/qemu.pid"
echo "Verified Ubuntu cloud image and booted an isolated provisioning guest."
