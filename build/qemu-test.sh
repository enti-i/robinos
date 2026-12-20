#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Boot an ISO in QEMU (BIOS and UEFI) and wait for the ROBIN-BOOT-OK marker.
set -euo pipefail

usage() {
    cat <<'EOF'
Usage: build/qemu-test.sh ISO EDITION [--timeout SECONDS]

Boot the ISO in QEMU in BIOS and UEFI mode (KVM when /dev/kvm is usable,
otherwise TCG) and fail unless the serial console prints "ROBIN-BOOT-OK <EDITION>".
The default timeout is 180 seconds and can be set with ROBIN_QEMU_TIMEOUT.
EOF
}

die() {
    printf 'qemu-test.sh: %s\n' "$*" >&2
    exit 1
}

ISO=""
EDITION=""
TIMEOUT="${ROBIN_QEMU_TIMEOUT:-180}"

while [ $# -gt 0 ]; do
    case "$1" in
        --timeout)
            [ $# -ge 2 ] || die "--timeout needs a value"
            TIMEOUT=$2
            shift 2
            ;;
        --help | -h)
            usage
            exit 0
            ;;
        -*)
            usage >&2
            die "unknown option: $1"
            ;;
        *)
            if [ -z "$ISO" ]; then
                ISO=$1
            elif [ -z "$EDITION" ]; then
                EDITION=$1
            else
                usage >&2
                die "unexpected argument: $1"
            fi
            shift
            ;;
    esac
done

[ -n "$ISO" ] && [ -n "$EDITION" ] || {
    usage >&2
    exit 2
}
[[ "$TIMEOUT" =~ ^[0-9]+$ ]] || die "timeout must be a whole number of seconds"
[ -f "$ISO" ] || die "ISO not found: $ISO"
case "$EDITION" in
    min | win | gin) ;;
    *) die "edition must be min, win or gin: $EDITION" ;;
esac
command -v qemu-system-x86_64 >/dev/null 2>&1 || die "missing required tool: qemu-system-x86_64"

ACCEL=()
if [ -r /dev/kvm ] && [ -w /dev/kvm ]; then
    ACCEL=(-enable-kvm)
fi

find_first() {
    local path
    for path in "$@"; do
        if [ -f "$path" ]; then
            printf '%s\n' "$path"
            return 0
        fi
    done
    return 1
}

OVMF_CODE=$(find_first \
    /usr/share/edk2/x64/OVMF_CODE.4m.fds \
    /usr/share/edk2/x64/OVMF_CODE.fd \
    /usr/share/edk2-ovmf/x64/OVMF_CODE.fd \
    /usr/share/ovmf/x64/OVMF_CODE.fd \
    /usr/share/OVMF/OVMF_CODE_4M.fd \
    /usr/share/OVMF/OVMF_CODE.fd \
    /usr/share/ovmf/OVMF_CODE.fd || true)
OVMF_VARS=$(find_first \
    /usr/share/edk2/x64/OVMF_VARS.4m.fds \
    /usr/share/edk2/x64/OVMF_VARS.fd \
    /usr/share/edk2-ovmf/x64/OVMF_VARS.fd \
    /usr/share/ovmf/x64/OVMF_VARS.fd \
    /usr/share/OVMF/OVMF_VARS_4M.fd \
    /usr/share/ovmf/OVMF_VARS.fd \
    /usr/share/ovmf/OVMF_VARS.fd || true)

TMP=$(mktemp -d)
cleanup() {
    rm -rf "$TMP"
}
trap cleanup EXIT

boot_mode() {
    local mode=$1
    local serial="$TMP/serial-$mode.log"
    local -a args
    local pid deadline ok
    : >"$serial"
    args=(
        -machine q35 -cpu max
        -m 4096 -smp 4
        -drive "id=cd,if=none,format=raw,media=cdrom,readonly=on,file=$ISO"
        -device "virtio-scsi-pci,id=scsi0"
        -device "scsi-cd,bus=scsi0.0,drive=cd"
        -boot d -display none -monitor none -no-reboot
        -serial "file:$serial"
        -net none
    )
    if [ "${#ACCEL[@]}" -gt 0 ]; then
        args+=("${ACCEL[@]}")
    fi
    if [ "$mode" = uefi ]; then
        [ -n "$OVMF_CODE" ] && [ -n "$OVMF_VARS" ] ||
            die "OVMF firmware not found; install edk2-ovmf (or edk2-x86_64)"
        cp "$OVMF_VARS" "$TMP/vars-$mode.fd"
        args+=(
            -drive "if=pflash,format=raw,readonly=on,file=$OVMF_CODE"
            -drive "if=pflash,format=raw,file=$TMP/vars-$mode.fd"
        )
    fi
    printf '==> booting %s mode (%s)\n' "$mode" "${ACCEL[0]:-tcg}"
    qemu-system-x86_64 "${args[@]}" &
    pid=$!
    ok=0
    deadline=$((SECONDS + TIMEOUT))
    while kill -0 "$pid" 2>/dev/null; do
        if grep -qF "ROBIN-BOOT-OK $EDITION" "$serial" 2>/dev/null; then
            ok=1
            break
        fi
        if [ "$SECONDS" -ge "$deadline" ]; then
            break
        fi
        sleep 1
    done
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
    if [ "$ok" -ne 1 ]; then
        printf 'qemu-test.sh: %s boot did not print ROBIN-BOOT-OK %s within %ss\n' \
            "$mode" "$EDITION" "$TIMEOUT" >&2
        tail -n 150 "$serial" >&2 || true
        return 1
    fi
    printf '==> %s boot printed ROBIN-BOOT-OK %s\n' "$mode" "$EDITION"
}

boot_mode bios
boot_mode uefi
printf 'qemu-test.sh: ro.bin %s boots in BIOS and UEFI mode\n' "$EDITION"
