# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""GRUB gfxmenu theme generator with nine-slice selection pixmaps."""
from pathlib import Path
import shutil
import subprocess

from . import raster, wallpapers
from .palette import EDITIONS

FONT_SIZES = {"title": 34, "item": 20, "small": 16}
CAP_WIDTH = 18
ITEM_HEIGHT = 36
CENTER_WIDTH = 8


def pf2_name(data: bytes) -> str | None:
    """Read the font name stored in the NAME chunk of a PFF2 font."""
    if len(data) < 12 or data[:4] != b"FILE":
        return None
    length = int.from_bytes(data[4:8], "big")
    body = data[8:8 + length]
    position = 0
    while position + 8 <= len(body):
        kind = body[position:position + 4]
        size = int.from_bytes(body[position + 4:position + 8], "big")
        chunk = body[position + 8:position + 8 + size]
        if kind == b"NAME":
            return chunk.decode("utf-8", "replace")
        position += 8 + size
    return None


def _cap(color: tuple[int, int, int], left: bool, path: Path) -> None:
    canvas = raster.Canvas(CAP_WIDTH, ITEM_HEIGHT)
    radius = ITEM_HEIGHT / 2
    cx = CAP_WIDTH if left else 0
    canvas.shape(raster.box_sdf(cx, ITEM_HEIGHT / 2, radius, radius, radius), color)
    raster.write_png(path, CAP_WIDTH, ITEM_HEIGHT, canvas.rows())


def _selection_pixmaps(color: tuple[int, int, int], directory: Path) -> None:
    """Write the nine-slice pixmaps used as ``select_*.png``."""
    _cap(color, True, directory / "select_w.png")
    _cap(color, False, directory / "select_e.png")
    center = raster.Canvas(CENTER_WIDTH, ITEM_HEIGHT)
    center.shape(raster.box_sdf(CENTER_WIDTH / 2, ITEM_HEIGHT / 2,
                                CENTER_WIDTH / 2, ITEM_HEIGHT / 2), color)
    raster.write_png(directory / "select_c.png", CENTER_WIDTH, ITEM_HEIGHT, center.rows())
    edge = raster.Canvas(CENTER_WIDTH, 2)
    for side in ("n", "s"):
        raster.write_png(directory / f"select_{side}.png", CENTER_WIDTH, 2, edge.rows())
    corner = raster.Canvas(2, 2)
    for name in ("nw", "ne", "sw", "se"):
        raster.write_png(directory / f"select_{name}.png", 2, 2, corner.rows())


def _fonts(directory: Path, font: Path) -> dict[str, str]:
    tool = shutil.which("grub-mkfont")
    if not tool:
        raise RuntimeError("grub-mkfont is required for the --font option")
    if not font.is_file():
        raise RuntimeError(f"font file not found: {font}")
    names: dict[str, str] = {}
    for role, size in FONT_SIZES.items():
        target = directory / f"robin-{role}.pf2"
        subprocess.run(
            [tool, f"--size={size}", "--output", str(target), str(font)],
            check=True,
            capture_output=True,
        )
        name = pf2_name(target.read_bytes())
        if not name:
            raise RuntimeError(f"cannot read font name from {target}")
        names[role] = name
    return names


def theme_txt(edition: str, fonts: dict[str, str] | None = None) -> str:
    """Return the contents of theme.txt for an edition."""
    colors = EDITIONS[edition]
    lines = [
        "# ro.bin GRUB theme for " + colors["variant"],
        'title-text: ""',
        'desktop-image: "background.png"',
        f'desktop-color: "{colors["background_top"]}"',
    ]
    if fonts:
        lines.append(f'terminal-font: "{fonts["small"]}"')
    lines.extend(
        [
            "",
            "+ label {",
            "    top = 12%",
            "    left = 0",
            "    width = 100%",
            '    align = "center"',
            '    text = "ro.bin"',
            f'    color = "{colors["ink"]}"',
        ]
    )
    if fonts:
        lines.append(f'    font = "{fonts["title"]}"')
    lines.extend(
        [
            "}",
            "+ label {",
            "    top = 21%",
            "    left = 0",
            "    width = 100%",
            '    align = "center"',
            f'    text = "{colors["variant"]}"',
            f'    color = "{colors["accent"]}"',
        ]
    )
    if fonts:
        lines.append(f'    font = "{fonts["small"]}"')
    lines.extend(
        [
            "}",
            "+ label {",
            "    top = 82%",
            "    left = 0",
            "    width = 100%",
            '    align = "center"',
            '    id = "__timeout__"',
            '    text = "Starting in %d seconds"',
            f'    color = "{colors["menu_text"]}"',
        ]
    )
    if fonts:
        lines.append(f'    font = "{fonts["small"]}"')
    lines.extend(
        [
            "}",
            "+ boot_menu {",
            "    left = 25%",
            "    width = 50%",
            "    top = 32%",
            "    height = 44%",
            f'    item_color = "{colors["menu_text"]}"',
            f'    selected_item_color = "{colors["surface"]}"',
            '    selected_item_pixmap_style = "select_*.png"',
            "    icon_width = 28",
            "    icon_height = 28",
            "    item_icon_space = 12",
            "    item_height = 44",
            "    item_padding = 8",
            "    item_spacing = 8",
        ]
    )
    if fonts:
        lines.append(f'    item_font = "{fonts["item"]}"')
    lines.append("}")
    return "\n".join(lines) + "\n"


def write_theme(edition: str, root: Path, font: Path | None = None) -> Path:
    """Write the GRUB theme below ``root`` and return its directory."""
    colors = EDITIONS[edition]
    directory = root / "boot/grub/themes" / f"robin-{edition}"
    directory.mkdir(parents=True, exist_ok=True)
    wallpapers.write_grub_background(edition, directory / "background.png")
    _selection_pixmaps(raster.hex_rgb(colors["accent"]), directory)
    fonts = _fonts(directory, font) if font else None
    (directory / "theme.txt").write_bytes(theme_txt(edition, fonts).encode("utf-8"))
    return directory
