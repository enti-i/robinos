# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# shellcheck shell=bash
# Enable systemd units inside an airootfs tree by creating wants symlinks.

enable_units() {
    # enable_units AIROOTFS UNIT...
    local root=$1
    shift
    local wants="$root/etc/systemd/system/multi-user.target.wants"
    local unit target
    mkdir -p "$wants"
    for unit in "$@"; do
        target="/etc/systemd/system/$unit"
        if [ ! -e "$root$target" ]; then
            printf 'enable_units: unit file missing in airootfs: %s\n' "$target" >&2
            return 1
        fi
        ln -sfn "$target" "$wants/$unit"
    done
}

enable_package_units() {
    # enable_package_units AIROOTFS UNIT...
    # Packages install their units to /usr/lib/systemd/system.
    local root=$1
    shift
    local wants="$root/etc/systemd/system/multi-user.target.wants"
    local unit
    mkdir -p "$wants"
    for unit in "$@"; do
        case "$unit" in
            *.service | *.target | *.socket) ;;
            *)
                printf 'enable_package_units: not a unit name: %s\n' "$unit" >&2
                return 1
                ;;
        esac
        ln -sfn "/usr/lib/systemd/system/$unit" "$wants/$unit"
    done
}
