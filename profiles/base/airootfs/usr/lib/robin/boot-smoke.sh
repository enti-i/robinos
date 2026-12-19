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
printf 'boot-smoke: robin-comp and robin-panel did not start within %s seconds\n' "$TIMEOUT" >&2
exit 1
