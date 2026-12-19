# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Freedesktop icon theme output."""
import shutil
import subprocess
from pathlib import Path

from .catalog import CONTEXTS, ICONS, KINDS
from .style import Style
from .svg import build_svg

EDITIONS = ("min", "win", "gin")
SIZE = 128
MIN_SIZE = 16
MAX_SIZE = 512


def theme_files(style: Style) -> dict[str, str]:
    """Return relative paths and SVG text for one theme."""
    files: dict[str, str] = {}
    for icon in ICONS:
        variants = [(icon.name, False)]
        if icon.symbolic:
            variants.append((f"{icon.name}-symbolic", True))
        for filename, symbolic in variants:
            relative = f"scalable/{icon.kind}/{filename}.svg"
            files[relative] = build_svg(style, icon.name, symbolic, icon.draw)
    files["index.theme"] = index_theme(style)
    return files


def index_theme(style: Style) -> str:
    """Build the index.theme descriptor for a theme."""
    directories = ",".join(f"scalable/{kind}" for kind in KINDS)
    lines = [
        "[Icon Theme]",
        f"Name={style.theme}",
        f"Comment=ro.bin original icons, theme {style.theme}",
        "Inherits=robin-base,hicolor",
        f"Example=robin-files",
        f"Directories={directories}",
    ]
    for kind in KINDS:
        lines.extend(
            [
                "",
                f"[scalable/{kind}]",
                f"Size={SIZE}",
                "Scale=1",
                f"Context={CONTEXTS[kind]}",
                "Type=Scalable",
                f"MinSize={MIN_SIZE}",
                f"MaxSize={MAX_SIZE}",
            ]
        )
    return "\n".join(lines) + "\n"


def write_theme(style: Style, out: Path, cache: bool = True) -> Path:
    """Write one theme below ``out`` and refresh the icon cache if possible."""
    target = out / style.theme
    if target.exists():
        shutil.rmtree(target)
    files = theme_files(style)
    for relative, content in sorted(files.items()):
        path = target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
    tool = shutil.which("gtk-update-icon-cache")
    if cache and tool:
        subprocess.run(
            [tool, "--force", "--ignore-theme-index", str(target)],
            check=True,
            capture_output=True,
        )
    return target
