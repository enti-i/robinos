#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
check() {
    local pattern=$1
    shift
    if git grep -nIiP "$pattern" -- "$@"; then
        exit 1
    else
        test "$?" -eq 1
    fi
}
check 'enti''14' .
check '\b(apple|macos|finder|microsoft|(?<!list-)windows|google|chromeos|android|fluent)\b' . ':!tools/ci/forbidden-terms.sh' ':!docs/LEGAL.md' ':!LICENSES' ':!Cargo.lock'
