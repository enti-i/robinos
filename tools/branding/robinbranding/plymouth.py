# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Plymouth script theme with a pulsing mark built from PNG frames."""
import math
from pathlib import Path

from . import logos, raster
from .palette import EDITIONS

FRAMES = 20
FRAME_SIZE = 160
LOGO_MIN = 86.0
LOGO_MAX = 106.0
THEME_DIR = "/usr/share/plymouth/themes"


def frame_pixels(edition: str, index: int) -> bytes:
    """Render one opaque frame of the pulse animation."""
    colors = EDITIONS[edition]
    surface = raster.hex_rgb(colors["surface"])
    accent = raster.hex_rgb(colors["accent"])
    canvas = raster.Canvas(FRAME_SIZE, FRAME_SIZE, (*surface, 255))
    phase = index / FRAMES
    pulse = 0.5 - 0.5 * math.cos(2 * math.pi * phase)
    glow = raster.circle_sdf(FRAME_SIZE / 2, FRAME_SIZE / 2, 44 + 16 * pulse)
    canvas.shape(glow, accent, alpha=0.12 + 0.16 * pulse, feather=26)
    size = LOGO_MIN + (LOGO_MAX - LOGO_MIN) * pulse
    logos.render_mark(canvas, FRAME_SIZE / 2, FRAME_SIZE / 2, size)
    return canvas.rows()


def _channel(value: int) -> str:
    return f"{value / 255:.3f}"


def plymouth_file(edition: str) -> str:
    """Return the .plymouth descriptor."""
    name = f"robin-{edition}"
    return "\n".join(
        [
            "[Plymouth Theme]",
            f"Name=ro.bin {EDITIONS[edition]['variant']}",
            f"Description=ro.bin boot splash for {EDITIONS[edition]['variant']}",
            "ModuleName=script",
            "",
            "[script.plymouth]",
            f"ImageDir={THEME_DIR}/{name}",
            f"ScriptFile={THEME_DIR}/{name}/{name}.script",
        ]
    ) + "\n"


def script_file(edition: str) -> str:
    """Return the Plymouth script that animates the frames."""
    colors = EDITIONS[edition]
    surface = raster.hex_rgb(colors["surface"])
    r, g, b = (_channel(value) for value in surface)
    half = FRAME_SIZE // 2
    lines = [
        f"# ro.bin Plymouth script theme for {colors['variant']}",
        f"Window.SetBackgroundTopColor({r}, {g}, {b});",
        f"Window.SetBackgroundBottomColor({r}, {g}, {b});",
        "frames = [];",
        "sprites = [];",
    ]
    for index in range(FRAMES):
        lines.append(f'frames[{index}] = Image("frames/frame-{index:02d}.png");')
        lines.append(f"sprites[{index}] = Sprite(frames[{index}]);")
        lines.append(f"sprites[{index}].SetZ(10);")
    lines.extend(
        [
            "clock = 0.0;",
            "refresh_callback = function () {",
            f"    index = Math.Int(clock) % {FRAMES};",
            f"    for (i = 0; i < {FRAMES}; i++) {{",
            "        if (i == index) {",
            f"            sprites[i].SetPosition(Window.GetWidth() / 2 - {half}, Window.GetHeight() / 2 - {half});",
            "        } else {",
            "            sprites[i].SetPosition(-1000, -1000);",
            "        }",
            "    }",
            "    clock = clock + 0.5;",
            "};",
            "Plymouth.SetRefreshFunction(refresh_callback);",
        ]
    )
    return "\n".join(lines) + "\n"


def write_theme(edition: str, root: Path) -> Path:
    """Write the Plymouth theme below ``root`` and return its directory."""
    name = f"robin-{edition}"
    directory = root / "usr/share/plymouth/themes" / name
    frames = directory / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    (directory / f"{name}.plymouth").write_bytes(plymouth_file(edition).encode("utf-8"))
    (directory / f"{name}.script").write_bytes(script_file(edition).encode("utf-8"))
    for index in range(FRAMES):
        raster.write_png(frames / f"frame-{index:02d}.png", FRAME_SIZE, FRAME_SIZE,
                         frame_pixels(edition, index))
    return directory
