# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks for the bootloader configuration files of the live profiles."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "profiles/base"
PLACEHOLDERS = (
    "%INSTALL_DIR%",
    "%ARCH%",
    "%ARCHISO_UUID%",
    "%ARCHISO_LABEL%",
    "%KERNEL_PARAMS%",
)


def _check_config(path):
    text = path.read_text()
    assert "SPDX-License-Identifier" + ": GPL-3.0-or-later" in text
    assert "vmlinuz-linux" in text, path
    assert "initramfs-linux.img" in text, path
    assert "archisobasedir=%INSTALL_DIR%" in text, path
    assert "archisosearchuuid=%ARCHISO_UUID%" in text, path
    assert "console=ttyS0,115200" in text, path
    for name in re.findall(r"%[A-Z_]+%", text):
        assert name in PLACEHOLDERS, (path.name, name)
    return text


def test_syslinux_config_boots_the_live_image():
    text = _check_config(BASE / "syslinux/syslinux.cfg")
    assert "LABEL arch" in text
    assert "LINUX /%INSTALL_DIR%/boot/%ARCH%/vmlinuz-linux" in text
    assert "INITRD /%INSTALL_DIR%/boot/%ARCH%/initramfs-linux.img" in text


def test_grub_config_boots_the_live_image():
    text = _check_config(BASE / "grub/grub.cfg")
    assert "insmod iso9660" in text
    assert "serial --unit=0 --speed=115200" in text
    assert "linux /%INSTALL_DIR%/boot/%ARCH%/vmlinuz-linux" in text
    assert "initrd /%INSTALL_DIR%/boot/%ARCH%/initramfs-linux.img" in text


def test_systemd_boot_entry_boots_the_live_image():
    text = _check_config(BASE / "efiboot/loader/entries/01-robin-linux.conf")
    assert "linux    /%INSTALL_DIR%/boot/%ARCH%/vmlinuz-linux" in text
    assert "initrd   /%INSTALL_DIR%/boot/%ARCH%/initramfs-linux.img" in text
    assert "systemd.firstboot=off" in text
    loader = (BASE / "efiboot/loader/loader.conf").read_text()
    assert "SPDX-License-Identifier" + ": GPL-3.0-or-later" in loader
    assert "default 01-robin-linux.conf" in loader
