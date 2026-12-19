# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""ro.bin logo variants as SVG text and as raster PNG images."""
from pathlib import Path

from . import COPYRIGHT, GENERATOR, LICENSE, VERSION
from . import raster

LOGO_PALETTE = {
    "tile_top": "#24485a",
    "tile_bottom": "#112639",
    "mark": "#66e6cf",
    "loop": "#f3f6ea",
    "dot": "#ff865b",
}

# Geometry in a 160 unit square. Stem, shoulder, loop and dot form the mark:
# a stylised r inside a closed loop with an accent dot.
STEM = "M37 121V73a36 36 0 0 1 36-36h22L75 57h-2a16 16 0 0 0-16 16v28z"
LOOP = "M71 121V80l20-20v9a27 27 0 1 1-1 52zm17-26a10 10 0 1 0 20 0 10 10 0 1 0-20 0"
DOT = (115, 45, 10)
TILE = (4, 4, 152, 152, 46)


def _svg(variant: str, body: list[str], title: str = "ro.bin") -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 160" width="160" height="160" role="img">',
        "  <!-- SPDX-" + f"FileCopyrightText: {COPYRIGHT} -->",
        "  <!-- SPDX-" + f"License-Identifier: {LICENSE} -->",
        f"  <title>{title}</title>",
        (
            f"  <metadata>Generator: {GENERATOR} {VERSION}; Variant: {variant}; "
            f"License: {LICENSE}</metadata>"
        ),
        *("  " + element for element in body),
        "</svg>",
    ]
    return "\n".join(lines) + "\n"


def _tile(fill: str) -> str:
    x, y, width, height, radius = TILE
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>'


def _mark(stem: str, loop: str, dot: str) -> list[str]:
    cx, cy, radius = DOT
    return [
        f'<path fill="{stem}" d="{STEM}"/>',
        f'<path fill="{loop}" fill-rule="evenodd" d="{LOOP}"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="{dot}"/>',
    ]


def logo_svgs() -> dict[str, str]:
    """Return the SVG logo variants keyed by file name."""
    full = [_tile("#112639"), *_mark("#66e6cf", "#f3f6ea", "#ff865b")]
    mono = _mark("#f3f6ea", "#f3f6ea", "#f3f6ea")
    inverted = [_tile("#edf7f6"), *_mark("#112639", "#172c36", "#b8502b")]
    favicon = [f'<g transform="scale(0.2)">{"".join([_tile("#112639"), *_mark("#66e6cf", "#f3f6ea", "#ff865b")])}</g>']
    wordmark = [
        '<g transform="scale(0.5)">'
        + "".join([_tile("#112639"), *_mark("#66e6cf", "#f3f6ea", "#ff865b")])
        + "</g>",
        '<text x="96" y="104" font-family="Inter, sans-serif" font-size="64" '
        'font-weight="800" letter-spacing="1" fill="#f3f6ea">ro.bin</text>',
    ]
    return {
        "logo-full.svg": _svg("full", full),
        "logo-mono.svg": _svg("mono", mono),
        "logo-inverted.svg": _svg("inverted", inverted),
        "favicon.svg": _svg("favicon", favicon),
        "app-icon.svg": _svg("app-icon", full),
        "logo-wordmark.svg": _svg("wordmark", wordmark),
    }


def render_mark(canvas: raster.Canvas, cx: float, cy: float, size: float,
                palette: dict[str, str] | None = None) -> None:
    """Draw the square mark into a canvas. ``size`` is the tile width in pixels."""
    colors = palette or LOGO_PALETTE
    scale = size / 160.0

    def point(px: float, py: float) -> tuple[float, float]:
        return cx + (px - 80) * scale, cy + (py - 80) * scale

    half = 76 * scale
    top = raster.hex_rgb(colors["tile_top"])
    bottom = raster.hex_rgb(colors["tile_bottom"])
    tile = raster.squircle_sdf(cx, cy, half)
    x0, y0 = cx - half - 2, cy - half - 2
    x1, y1 = cx + half + 2, cy + half + 2

    def tile_paint(px: float, py: float) -> tuple[int, int, int]:
        amount = min(1.0, max(0.0, (py - (cy - half)) / (2 * half)))
        return raster.mix(top, bottom, amount)

    canvas.shape(tile, tile_paint, (x0, y0, x1, y1))

    stem_cx, stem_cy = point(47, 89)
    stem = raster.box_sdf(stem_cx, stem_cy, 10 * scale, 32 * scale)
    arm_cx, arm_cy = point(84, 47)
    arm = raster.box_sdf(arm_cx, arm_cy, 11 * scale, 10 * scale)
    shoulder_cx, shoulder_cy = point(73, 73)
    shoulder = raster.intersect(
        raster.ring_sdf(shoulder_cx, shoulder_cy, 36 * scale, 16 * scale),
        lambda px, py: px - shoulder_cx,
        lambda px, py: py - shoulder_cy,
    )
    mark = raster.union(stem, arm, shoulder)
    canvas.shape(mark, raster.hex_rgb(colors["mark"]), (x0, y0, x1, y1))

    loop_cx, loop_cy = point(91, 91)
    loop = raster.ring_sdf(loop_cx, loop_cy, 38 * scale, 19 * scale)
    canvas.shape(loop, raster.hex_rgb(colors["loop"]), (x0, y0, x1, y1))

    dot_cx, dot_cy = point(DOT[0], DOT[1])
    dot = raster.circle_sdf(dot_cx, dot_cy, DOT[2] * scale)
    canvas.shape(dot, raster.hex_rgb(colors["dot"]), (x0, y0, x1, y1))


def logo_png(size: int) -> bytes:
    """Render the mark on a transparent background as RGBA pixels."""
    canvas = raster.Canvas(size, size)
    render_mark(canvas, size / 2, size / 2, size * 0.96)
    return canvas.rows()


def write_logos(out: Path) -> None:
    """Write all logo variants below ``out``."""
    out.mkdir(parents=True, exist_ok=True)
    for name, text in logo_svgs().items():
        (out / name).write_bytes(text.encode("utf-8"))
    raster.write_png(out / "favicon-16.png", 16, 16, logo_png(16))
    raster.write_png(out / "favicon-32.png", 32, 32, logo_png(32))
    raster.write_png(out / "app-icon-512.png", 512, 512, logo_png(512))
