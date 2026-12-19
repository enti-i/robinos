# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# shellcheck shell=bash
# Build the packages in packages/ with makepkg and index them as robin-local.
# The Calamares installer is not in the official repositories and is built
# from its AUR snapshot into the same local repository.

build_localrepo() {
    # build_localrepo ROOT REPO_DIR WORK_DIR
    local root=$1 repo=$2 work=$3
    local -a dirs=() prefix=() builddirs=()
    local entry dir pkg user aur
    mkdir -p "$repo" "$work"
    for entry in "$root"/packages/*/PKGBUILD; do
        [ -f "$entry" ] || continue
        dirs+=("$(dirname "$entry")")
    done
    if [ "${#dirs[@]}" -eq 0 ]; then
        printf 'build_localrepo: no PKGBUILD found below %s/packages\n' "$root" >&2
        return 1
    fi
    aur="$work/aur"
    rm -rf "$aur"
    mkdir -p "$aur"
    if ! curl -fsSL https://aur.archlinux.org/cgit/aur.git/snapshot/calamares.tar.gz -o "$aur/calamares.tar.gz" ||
        ! tar -xzf "$aur/calamares.tar.gz" -C "$aur"; then
        printf 'build_localrepo: cannot fetch the calamares AUR snapshot\n' >&2
        return 1
    fi
    builddirs=("${dirs[@]}" "$aur/calamares")
    if [ "$EUID" -eq 0 ]; then
        user=${SUDO_USER:-}
        if [ -z "$user" ] || [ "$user" = root ]; then
            # Container builds run as root only: reuse the owner of the source tree.
            local owner_uid
            owner_uid=$(stat -c %u "$root")
            if [ "$owner_uid" -eq 0 ]; then
                printf 'build_localrepo: makepkg must not run as root; run build.sh with sudo from a normal user\n' >&2
                return 1
            fi
            user=$(id -nu "$owner_uid" 2>/dev/null || true)
            if [ -z "$user" ]; then
                user=robinbuild
                useradd -o -u "$owner_uid" -M -d /tmp -s /bin/bash "$user"
            fi
        fi
        chown -R "$user:" "$repo" "$work" "${dirs[@]}" "$aur" 2>/dev/null || true
        prefix=(sudo -u "$user")
    fi
    for dir in "${builddirs[@]}"; do
        pkg=$(basename "$dir")
        printf '==> makepkg %s\n' "$pkg"
        (
            cd "$dir" || exit 1
            if [ "$pkg" = calamares ]; then
                "${prefix[@]}" env PKGDEST="$repo" BUILDDIR="$work" \
                    makepkg --noconfirm --force --cleanbuild --clean
            else
                "${prefix[@]}" env PKGDEST="$repo" BUILDDIR="$work" \
                    makepkg --noconfirm --nodeps --force --cleanbuild --clean
            fi
        )
    done
    if ! compgen -G "$repo/*.pkg.tar.zst" >/dev/null; then
        printf 'build_localrepo: no package was built\n' >&2
        return 1
    fi
    repo-add "$repo/robin-local.db.tar.zst" "$repo"/*.pkg.tar.zst
}
