#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Build ro.bin live ISO images from the archiso profiles in profiles/.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=build/lib/merge.sh
source "$ROOT/build/lib/merge.sh"
# shellcheck source=build/lib/units.sh
source "$ROOT/build/lib/units.sh"
# shellcheck source=build/lib/localrepo.sh
source "$ROOT/build/lib/localrepo.sh"

EDITION="all"
OUT="$ROOT/out"
LOCALREPO=1
KEEP_WORK=0
VERSION="0.1.0"
WORK="$ROOT/build/work"
REPO="$ROOT/build/repo/x86_64"
UNITS=(
    robin-boot-smoke.service
)
PACKAGE_UNITS=(
    NetworkManager.service
    greetd.service
    bluetooth.service
    seatd.service
)
ISOS=()

usage() {
    cat <<'EOF'
Usage: build/build.sh [OPTIONS]

Build ro.bin live ISO images (x86_64) with archiso.

Options:
  --edition min|win|gin|all   Edition to build (default: all)
  --out DIR                   Output directory for ISOs and SHA256SUMS (default: ./out)
  --no-localrepo              Skip packages/ and do not use the robin-local repository
  --keep-work                 Keep the archiso work directory after the build
  --version X.Y.Z             ISO version string (default: 0.1.0)
  --help                      Show this help and exit

The build needs root (mkarchiso mounts loop devices), archiso, rsync, git and
cargo. Run it on Arch or inside build/Dockerfile with --privileged.
EOF
}

log() { printf '==> %s\n' "$*"; }
die() {
    printf 'build.sh: %s\n' "$*" >&2
    exit 1
}

while [ $# -gt 0 ]; do
    case "$1" in
        --edition)
            [ $# -ge 2 ] || die "--edition needs a value"
            EDITION=$2
            shift 2
            ;;
        --out)
            [ $# -ge 2 ] || die "--out needs a value"
            OUT=$2
            shift 2
            ;;
        --no-localrepo)
            LOCALREPO=0
            shift
            ;;
        --keep-work)
            KEEP_WORK=1
            shift
            ;;
        --version)
            [ $# -ge 2 ] || die "--version needs a value"
            VERSION=$2
            shift 2
            ;;
        --help | -h)
            usage
            exit 0
            ;;
        *)
            usage >&2
            die "unknown option: $1"
            ;;
    esac
done

case "$EDITION" in
    min | win | gin | all) ;;
    *) die "edition must be min, win, gin or all: $EDITION" ;;
esac
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "version must look like X.Y.Z: $VERSION"
LABEL_VERSION=${VERSION//./_}

[ "$EUID" -eq 0 ] || die "root privileges are required for mkarchiso; run with sudo"
for tool in mkarchiso rsync sha256sum; do
    command -v "$tool" >/dev/null 2>&1 || die "missing required tool: $tool"
done
if [ "$LOCALREPO" -eq 1 ]; then
    for tool in makepkg repo-add git cargo; do
        command -v "$tool" >/dev/null 2>&1 || die "missing required tool: $tool (or use --no-localrepo)"
    done
fi
if ! command -v envsubst >/dev/null 2>&1; then
    log "envsubst not found; using built-in template rendering"
fi

cleanup() {
    if [ "$KEEP_WORK" -eq 0 ]; then
        rm -rf "$WORK" "$ROOT/build/makepkg"
    fi
}
trap cleanup EXIT

mkdir -p "$OUT" "$WORK"
OUT="$(cd "$OUT" && pwd)"

build_edition() {
    local e=$1
    local profile="$WORK/profile-$e"
    local logfile="$WORK/mkarchiso-$e.log"
    local iso
    log "preparing the profile for ro.$e"
    rm -rf "$profile"
    mkdir -p "$profile"
    rsync -a "$ROOT/profiles/base/" "$profile/"
    rsync -a "$ROOT/profiles/$e/" "$profile/"
    merge_packages \
        "$ROOT/profiles/base/packages.base.x86_64" \
        "$ROOT/profiles/$e/packages.edition.x86_64" \
        "$profile/packages.x86_64"
    if [ "$LOCALREPO" -eq 1 ]; then
        render_pacman_conf "$ROOT/profiles/base/pacman.conf" "$profile/pacman.conf" "$REPO"
    else
        render_pacman_conf "$ROOT/profiles/base/pacman.conf" "$profile/pacman.conf"
    fi
    render_template "$ROOT/profiles/base/profiledef.sh.in" "$profile/profiledef.sh" \
        "EDITION=$e" "EDITION_LABEL=${e^^}" "VERSION=$VERSION" "LABEL_VERSION=$LABEL_VERSION"
    chmod 0755 "$profile/profiledef.sh"
    render_template \
        "$ROOT/profiles/base/airootfs/etc/greetd/config.toml.in" \
        "$profile/airootfs/etc/greetd/config.toml" "EDITION=$e"
    rm -f "$profile/profiledef.sh.in" \
        "$profile/packages.base.x86_64" \
        "$profile/packages.edition.x86_64" \
        "$profile/airootfs/etc/greetd/config.toml.in"
    chmod 0755 "$profile/airootfs/usr/lib/robin/boot-smoke.sh"
    enable_units "$profile/airootfs" "${UNITS[@]}"
    enable_package_units "$profile/airootfs" "${PACKAGE_UNITS[@]}"
    log "building the ISO for ro.$e"
    mkarchiso -v -w "$WORK/iso-$e" -o "$OUT" "$profile" 2>&1 | tee "$logfile"
    iso=$(ls -1t "$OUT"/robin-"$e"-[0-9]*.iso 2>/dev/null | head -n 1 || true)
    [ -n "$iso" ] && [ -f "$iso" ] || die "mkarchiso did not produce an ISO for ro.$e"
    local size
    size=$(stat -c %s "$iso")
    if [ "$size" -ge 2147483648 ]; then
        die "ISO exceeds the 2 GiB release asset limit: $iso"
    fi
    ISOS+=("$iso")
}

if [ "$LOCALREPO" -eq 1 ]; then
    log "building the robin-local package repository"
    build_localrepo "$ROOT" "$REPO" "$ROOT/build/makepkg"
fi

if [ "$EDITION" = all ]; then
    for edition in min win gin; do
        build_edition "$edition"
    done
else
    build_edition "$EDITION"
fi

[ "${#ISOS[@]}" -gt 0 ] || die "no ISO was produced"
(
    cd "$OUT" || exit 1
    sha256sum "${ISOS[@]##*/}" >SHA256SUMS.tmp
    mv SHA256SUMS.tmp SHA256SUMS
)
if [ -n "${ROBIN_SIGN_KEY:-}" ]; then
    command -v gpg >/dev/null 2>&1 || die "gpg is required when ROBIN_SIGN_KEY is set"
    gpg --batch --yes --local-user "$ROBIN_SIGN_KEY" --armor --detach-sign "$OUT/SHA256SUMS" ||
        die "signing SHA256SUMS failed"
fi
log "done: ${ISOS[*]}"
