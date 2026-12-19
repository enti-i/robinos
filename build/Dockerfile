# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Build container for ro.bin ISO images. Run with --privileged because
# mkarchiso mounts loop devices and needs access to /dev/loop-control.
#
#   docker build -f build/Dockerfile -t robin-iso .
#   docker run --rm --privileged -v "$PWD/out:/src/out" robin-iso --edition min
FROM archlinux:latest

RUN pacman -Syu --noconfirm --needed \
        archiso \
        grub \
        curl \
        cmake \
        ninja \
        extra-cmake-modules \
        libglvnd \
        kcoreaddons \
        kpmcore \
        libpwquality \
        qt6-declarative \
        qt6-svg \
        qt6-tools \
        qt6-translations \
        yaml-cpp \
        base-devel \
        rsync \
        gettext \
        git \
        rust \
        cargo \
        python \
        python-pytest \
        shellcheck \
        sudo \
        pkgconf \
        glib2 \
        cairo \
        pango \
        gdk-pixbuf2 \
        graphene \
        gtk4 \
        gtk4-layer-shell \
        libinput \
        seatd \
        systemd-libs \
        libdrm \
        mesa \
        libxkbcommon \
        wayland \
    && pacman -Scc --noconfirm

WORKDIR /src
VOLUME ["/src/out"]
ENTRYPOINT ["/bin/bash", "/src/build/build.sh"]
