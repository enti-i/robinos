# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Procedural wallpapers and GRUB backgrounds. Pure Python, deterministic."""
import math
from pathlib import Path

from . import raster
from .palette import EDITIONS

WIDTH = 1920
HEIGHT = 1080

# Each edition uses its own composition. Blobs are (center x, center y, radius,
# color key, strength). ``bands`` adds soft diagonal light bands.
LAYOUTS = {
    "min": {
        "blobs": [(0.16, 0.20, 0.55, "accent", 0.30), (0.86, 0.82, 0.42, "secondary", 0.16)],
        "bands": 0,
        "vignette": 0.35,
    },
    "win": {
        "blobs": [(0.78, 0.22, 0.50, "accent", 0.26), (0.20, 0.84, 0.38, "secondary", 0.12)],
        "bands": 3,
        "vignette": 0.30,
    },
    "gin": {
        "blobs": [
            (0.24, 0.30, 0.30, "accent", 0.34),
            (0.68, 0.58, 0.24, "secondary", 0.28),
            (0.86, 0.18, 0.14, "accent", 0.30),
        ],
        "bands": 0,
        "vignette": 0.38,
    },
}


def _render(edition: str, width: int, height: int, dim: float = 1.0) -> bytes:
    colors = EDITIONS[edition]
    top = raster.hex_rgb(colors["background_top"])
    bottom = raster.hex_rgb(colors["background_bottom"])
    accent = raster.hex_rgb(colors["accent"])
    secondary = raster.hex_rgb(colors["secondary"])
    layout = LAYOUTS[edition]
    blobs = []
    for cx, cy, radius, key, strength in layout["blobs"]:
        color = accent if key == "accent" else secondary
        blobs.append((cx * width, cy * height, radius * width, color, strength * dim))
    bands = layout["bands"]
    vignette = layout["vignette"]
    out = bytearray(width * height * 4)

    for y in range(height):
        ty = y / (height - 1)
        row_base = raster.mix(top, bottom, ty)
        row_offset = y * width * 4
        for x in range(width):
            r, g, b = row_base
            for bx, by, radius, color, strength in blobs:
                dx = x - bx
                dy = y - by
                distance = math.hypot(dx, dy)
                if distance < radius:
                    falloff = 1.0 - distance / radius
                    amount = strength * falloff * falloff
                    r += (color[0] - r) * amount
                    g += (color[1] - g) * amount
                    b += (color[2] - b) * amount
            if bands:
                band = (x * 0.55 + y) / (height * 2.2) * bands
                glow = 0.5 + 0.5 * math.sin(band)
                amount = 0.07 * glow
                r += (accent[0] - r) * amount
                g += (accent[1] - g) * amount
                b += (accent[2] - b) * amount
            vx = (x - width / 2) / (width / 2)
            vy = (y - height / 2) / (height / 2)
            vignette_factor = 1.0 - vignette * min(1.0, (vx * vx + vy * vy) * 0.55)
            factor = vignette_factor * dim
            index = row_offset + x * 4
            out[index] = max(0, min(255, int(r * factor)))
            out[index + 1] = max(0, min(255, int(g * factor)))
            out[index + 2] = max(0, min(255, int(b * factor)))
            out[index + 3] = 255
    return bytes(out)


def write_wallpaper(edition: str, path: Path) -> None:
    """Write the 1920x1080 wallpaper PNG for an edition."""
    raster.write_png(path, WIDTH, HEIGHT, _render(edition, WIDTH, HEIGHT))


def write_grub_background(edition: str, path: Path) -> None:
    """Write the darker GRUB background PNG for an edition."""
    raster.write_png(path, WIDTH, HEIGHT, _render(edition, WIDTH, HEIGHT, dim=0.72))
