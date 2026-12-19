# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# shellcheck shell=bash
# Helpers for merging archiso profiles and rendering templates.
# Sourced by build/build.sh; the functions are also called from tests.

merge_packages() {
    # merge_packages BASE EDITION OUT
    # Merge the base and edition package lists: drop comments and blank lines,
    # remove duplicates and sort in a stable locale.
    local base=$1 edition=$2 out=$3
    [ -f "$base" ] || {
        printf 'missing package list: %s\n' "$base" >&2; return 1
    }
    [ -f "$edition" ] || {
        printf 'missing package list: %s\n' "$edition" >&2; return 1
    }
    sed -e 's/#.*$//' -e 's/[[:space:]]//g' "$base" "$edition" |
        sed '/^$/d' | LC_ALL=C sort -u >"$out"
}

render_template() {
    # render_template TEMPLATE OUT KEY=VALUE...
    # Replace every @KEY@ placeholder with its value. Unknown placeholders stay.
    local template=$1 out=$2
    shift 2
    [ -f "$template" ] || {
        printf 'missing template: %s\n' "$template" >&2; return 1
    }
    local content pair key value
    content=$(<"$template")
    for pair in "$@"; do
        key=${pair%%=*}
        value=${pair#*=}
        content=${content//@$key@/$value}
    done
    printf '%s\n' "$content" >"$out"
}

render_pacman_conf() {
    # render_pacman_conf TEMPLATE OUT [LOCALREPO_DIR]
    # Fill the robin-local server path. Without a repository the [robin-local]
    # section is removed so the image only uses official mirrors.
    local template=$1 out=$2 repo=${3:-}
    [ -f "$template" ] || {
        printf 'missing pacman.conf template: %s\n' "$template" >&2; return 1
    }
    if [ -n "$repo" ]; then
        render_template "$template" "$out" "LOCALREPO=$repo"
    else
        awk '
            /^\[robin-local\]/ { skip = 1; next }
            /^\[/ { skip = 0 }
            !skip { print }
        ' "$template" >"$out"
    fi
}
