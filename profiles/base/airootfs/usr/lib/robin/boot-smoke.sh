#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Write ROBIN-BOOT-OK <edition> to the serial console once the compositor and
# the panel run. A missing marker means the live session did not start.
set -euo pipefail

EDITION="${1:-}"
if [ -z "$EDITION" ]; then
    EDITION=$(tr -d '[:space:]' </etc/robin/edition 2>/dev/null || true)
fi
[ -n "$EDITION" ] || EDITION="unknown"
TTY="${ROBIN_SMOKE_TTY:-/dev/ttyS0}"
TIMEOUT="${ROBIN_SMOKE_TIMEOUT:-60}"
deadline=$((SECONDS + TIMEOUT))

while [ "$SECONDS" -lt "$deadline" ]; do
    if pgrep -x robin-comp >/dev/null 2>&1 && pgrep -x robin-panel >/dev/null 2>&1; then
        printf 'ROBIN-BOOT-OK %s\n' "$EDITION" >"$TTY"
        exit 0
    fi
    sleep 1
done
{
    printf 'boot-smoke: robin-comp and robin-panel did not start within %s seconds\n' "$TIMEOUT"
    printf '=== processes\n'
    ps -eo user,pid,comm,args | grep -E 'robin|greetd|seatd' | grep -v grep || true
    printf '=== greetd and seatd journal\n'
    journalctl -b -u greetd.service -u seatd.service -n 60 --no-pager || true
    printf '=== robin journal\n'
    journalctl -b --grep='robin|seat|drm|Wayland|GLES' -n 40 --no-pager || true
    printf '=== devices\n'
    ls -l /dev/dri /run/seatd.sock /run/user/1000 2>&1 || true
    printf '=== greetd config\n'
    cat /etc/greetd/config.toml || true
} >&2 || true
exit 1
