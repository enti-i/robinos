# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Text branding files: os-release, issue, motd and lsb-release."""
from pathlib import Path

from .palette import EDITIONS

HOME_URL = "https://github.com/enti-i/robinos"
ISSUES_URL = f"{HOME_URL}/issues"
DOCS_URL = f"{HOME_URL}/tree/main/docs"


def os_release(edition: str) -> str:
    """Return the contents of /etc/os-release for an edition."""
    colors = EDITIONS[edition]
    variant = colors["variant"]
    return "\n".join(
        [
            'NAME="ro.bin"',
            f'PRETTY_NAME="ro.bin ({variant})"',
            'ID=robin',
            'ID_LIKE=arch',
            'BUILD_ID=rolling',
            f'VARIANT="{variant}"',
            f'VARIANT_ID="{edition}"',
            f'HOME_URL="{HOME_URL}"',
            f'BUG_REPORT_URL="{ISSUES_URL}"',
            f'DOCUMENTATION_URL="{DOCS_URL}"',
            'LOGO=robin-start',
            'ANSI_COLOR="0;36"',
        ]
    ) + "\n"


def issue(edition: str) -> str:
    """Return the contents of /etc/issue for an edition."""
    variant = EDITIONS[edition]["variant"]
    return f"ro.bin ({variant}) \\n \\l\n"


def motd(edition: str) -> str:
    """Return the contents of /etc/motd for an edition."""
    variant = EDITIONS[edition]["variant"]
    return (
        f"ro.bin ({variant})\n"
        "Arch-based live system. Start the installer from the desktop menu.\n"
        "Arch-basiertes Live-System. Starte die Installation aus dem Desktop-Menue.\n"
    )


def lsb_release(edition: str) -> str:
    """Return the contents of /etc/lsb-release for an edition."""
    variant = EDITIONS[edition]["variant"]
    return "\n".join(
        [
            "DISTRIB_ID=robin",
            "DISTRIB_RELEASE=rolling",
            f"DISTRIB_CODENAME={edition}",
            f'DISTRIB_DESCRIPTION="ro.bin ({variant})"',
        ]
    ) + "\n"


def write_texts(edition: str, root: Path) -> None:
    """Write the etc files below ``root``."""
    etc = root / "etc"
    etc.mkdir(parents=True, exist_ok=True)
    (etc / "os-release").write_bytes(os_release(edition).encode("utf-8"))
    (etc / "issue").write_bytes(issue(edition).encode("utf-8"))
    (etc / "motd").write_bytes(motd(edition).encode("utf-8"))
    (etc / "lsb-release").write_bytes(lsb_release(edition).encode("utf-8"))
