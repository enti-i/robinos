#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Post-install configuration for ro.bin. Calamares runs this script inside the
# installed system (chroot). ROBIN_ROOT prefixes every written path so the
# script can be exercised against a temporary directory.
set -euo pipefail

ROOT="${ROBIN_ROOT:-}"
ROOT="${ROOT%/}"
EDITION="${1:-}"
EDITION_FILE="$ROOT/etc/robin/edition"
TEMPLATE="$ROOT/usr/lib/robin/snapper.conf"
LIVE_USER="live"

log() { printf 'robin-postinstall: %s\n' "$*"; }
die() {
    printf 'robin-postinstall: %s\n' "$*" >&2; exit 1
}

if [[ -z "$EDITION" && -f "$EDITION_FILE" ]]; then
    EDITION="$(tr -d '[:space:]' <"$EDITION_FILE")"
fi
case "$EDITION" in
    min | win | gin) ;;
    *) die "edition must be min, win or gin (got '${EDITION}')" ;;
esac
[[ -f "$TEMPLATE" ]] || die "missing snapper template $TEMPLATE"

log "edition $EDITION, root '${ROOT:-/}'"

# 1. Remove configuration that only belongs to the live system.
rm -f "$ROOT/etc/sudoers.d/10-robin-live" \
    "$ROOT/etc/xdg/autostart/robin-installer.desktop" \
    "$ROOT/usr/share/applications/robin-installer.desktop"
if [[ -f "$ROOT/etc/passwd" ]] && grep -q "^${LIVE_USER}:" "$ROOT/etc/passwd"; then
    if [[ -z "$ROOT" ]]; then
        userdel -r "$LIVE_USER" || true
    else
        for file in passwd group shadow gshadow; do
            if [[ -f "$ROOT/etc/$file" ]]; then
                sed -i "/^${LIVE_USER}:/d" "$ROOT/etc/$file"
            fi
        done
    fi
fi

# 2. Persist the edition.
install -d "$ROOT/etc/robin"
printf '%s\n' "$EDITION" >"$EDITION_FILE"

# 3. Configure greetd for the installed system. The greeter runs inside the
#    ro.bin compositor; the live autologin block stays removed.
install -d "$ROOT/etc/greetd"
cat >"$ROOT/etc/greetd/config.toml" <<'EOF'
# Managed by /usr/lib/robin/postinstall.sh
[terminal]
vt = 1

[default_session]
command = "/usr/bin/robin-comp --backend drm --client /usr/bin/robin-greeter"
user = "greeter"
EOF

# 4. Snapper configurations for / and /home.
install -d "$ROOT/etc/snapper/configs" "$ROOT/etc/conf.d"
sed -e 's|@SUBVOLUME@|/|g' "$TEMPLATE" >"$ROOT/etc/snapper/configs/root"
sed -e 's|@SUBVOLUME@|/home|g' "$TEMPLATE" >"$ROOT/etc/snapper/configs/home"
chmod 600 "$ROOT/etc/snapper/configs/root" "$ROOT/etc/snapper/configs/home"
printf 'SNAPPER_CONFIGS="root home"\n' >"$ROOT/etc/conf.d/snapper"

# 5. Enable snapshot timers, the GRUB snapshot daemon and system services.
for unit in \
    snapper-timeline.timer \
    snapper-cleanup.timer \
    grub-btrfsd.service \
    ollama.service \
    NetworkManager.service \
    firewalld.service \
    bluetooth.service; do
    systemctl enable "$unit"
done

# 6. Plymouth theme and initramfs.
if command -v plymouth-set-default-theme >/dev/null 2>&1; then
    plymouth-set-default-theme robin
    if command -v mkinitcpio >/dev/null 2>&1; then
        mkinitcpio -P
    fi
fi

# 7. GRUB configuration; grub-btrfs adds the "ro.bin Snapshots" submenu.
install -d "$ROOT/boot/grub"
grub-mkconfig -o "$ROOT/boot/grub/grub.cfg"

# 8. First snapshot of the fresh installation.
snapper -c root create -d "Fresh install"

log "done"
