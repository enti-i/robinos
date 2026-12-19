# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""SVG canvas and document builder."""
from . import GENERATOR, LICENSE, VERSION
from . import shapes
from .style import Style

COPYRIGHT = "2026 ro.bin contributors"


class Canvas:
    """Collect SVG elements for one icon. Coordinates use the 128 unit box."""

    def __init__(self, style: Style, symbolic: bool):
        self.style = style
        self.symbolic = symbolic
        self.body: list[str] = []
        self.defs: list[str] = []

    def color(self, role: str) -> str:
        if self.symbolic:
            return "currentColor"
        if role == "cut":
            return self.style.palette["tile_bottom"]
        return self.style.palette[role]

    def fill(self, d: str, role: str = "ink", opacity: float | None = None,
             rule: str | None = None, transform: str | None = None) -> None:
        attrs = f'fill="{self.color(role)}"'
        if opacity is not None:
            attrs += f' opacity="{shapes.num(opacity)}"'
        if rule:
            attrs += f' fill-rule="{rule}"'
        if transform:
            attrs += f' transform="{transform}"'
        self.body.append(f'<path d="{d}" {attrs}/>')

    def stroke(self, d: str, role: str = "ink", width: float = 9,
               transform: str | None = None, cap: str = "round") -> None:
        attrs = (
            f'fill="none" stroke="{self.color(role)}" '
            f'stroke-width="{shapes.num(width)}" '
            f'stroke-linecap="{cap}" stroke-linejoin="round"'
        )
        if transform:
            attrs += f' transform="{transform}"'
        self.body.append(f'<path d="{d}" {attrs}/>')

    def in_group(self, transform: str, draw) -> None:
        child = Canvas(self.style, self.symbolic)
        draw(child)
        if child.body:
            self.body.append(f'<g transform="{transform}">{"".join(child.body)}</g>')

    def tile(self) -> None:
        """Draw the app tile. Symbolic icons stay transparent."""
        if self.symbolic:
            return
        style = self.style
        if style.tile == "circle":
            d = shapes.circle(64, 64, 58)
        elif style.tile == "rounded":
            d = shapes.rounded_rect(6, 6, 116, 116, style.tile_radius)
        else:
            d = shapes.squircle(6, 6, 116, 116)
        if style.shadow == "soft":
            self.body.append(f'<path d="{d}" fill="#000000" opacity="0.1" transform="translate(0 5)"/>')
            self.body.append(f'<path d="{d}" fill="#000000" opacity="0.08" transform="translate(0 2)"/>')
        if style.gradient:
            self.defs.append(
                '<linearGradient id="tile" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0" stop-color="{style.palette["tile_top"]}"/>'
                f'<stop offset="1" stop-color="{style.palette["tile_bottom"]}"/>'
                "</linearGradient>"
            )
            paint = "url(#tile)"
        else:
            paint = style.palette["tile_bottom"]
        self.body.append(f'<path d="{d}" fill="{paint}"/>')


def build_svg(style: Style, name: str, symbolic: bool, draw) -> str:
    """Render one icon to a complete, deterministic SVG document."""
    canvas = Canvas(style, symbolic)
    draw(canvas)
    suffix = "-symbolic" if symbolic else ""
    filename = f"{name}{suffix}"
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128" role="img">',
        "  <!-- SPDX-" + "FileCopyrightText: " + COPYRIGHT + " -->",
        "  <!-- SPDX-" + "License-Identifier: " + LICENSE + " -->",
        f"  <title>ro.bin icon {filename} ({style.theme})</title>",
        (
            f"  <metadata>Generator: {GENERATOR} {VERSION}; Edition: {style.edition}; "
            f"Theme: {style.theme}; Icon: {filename}; License: {LICENSE}</metadata>"
        ),
    ]
    if canvas.defs:
        lines.append("  <defs>" + "".join(canvas.defs) + "</defs>")
    lines.extend("  " + element for element in canvas.body)
    lines.append("</svg>")
    return "\n".join(lines) + "\n"
