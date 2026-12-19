# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Parametric SVG path helpers. Each function returns SVG path data."""
import math

# Cubic Bezier fit of a quarter superellipse |x|^n + |y|^n = 1 for n = 4.
# A quarter is split at the diagonal point (m, m). Each half uses one cubic
# with tangents that match the superellipse at the axis and at the diagonal.
SQUIRCLE = {"m": 0.8409, "c": 0.46, "k": 0.155}


def num(value: float) -> str:
    """Format a number with two decimals and no trailing zeros."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def circle(cx: float, cy: float, r: float) -> str:
    """Closed circle path using two arcs."""
    return (
        f"M {num(cx - r)} {num(cy)} "
        f"a {num(r)} {num(r)} 0 1 0 {num(2 * r)} 0 "
        f"a {num(r)} {num(r)} 0 1 0 {num(-2 * r)} 0 Z"
    )


def rounded_rect(x: float, y: float, w: float, h: float, r: float = 0) -> str:
    """Rounded rectangle path. The radius is clamped to half the short side."""
    r = max(0.0, min(r, w / 2, h / 2))
    if r == 0:
        return (
            f"M {num(x)} {num(y)} H {num(x + w)} V {num(y + h)} "
            f"H {num(x)} Z"
        )
    return (
        f"M {num(x + r)} {num(y)} H {num(x + w - r)} "
        f"A {num(r)} {num(r)} 0 0 1 {num(x + w)} {num(y + r)} "
        f"V {num(y + h - r)} A {num(r)} {num(r)} 0 0 1 {num(x + w - r)} {num(y + h)} "
        f"H {num(x + r)} A {num(r)} {num(r)} 0 0 1 {num(x)} {num(y + h - r)} "
        f"V {num(y + r)} A {num(r)} {num(r)} 0 0 1 {num(x + r)} {num(y)} Z"
    )


def pill(x: float, y: float, w: float, h: float) -> str:
    """Rectangle with fully rounded ends."""
    return rounded_rect(x, y, w, h, min(w, h) / 2)


def squircle(x: float, y: float, w: float, h: float) -> str:
    """Superellipse with exponent four, approximated by eight cubic Beziers."""
    cx, cy = x + w / 2, y + h / 2
    a, b = w / 2, h / 2
    m, c, k = SQUIRCLE["m"], SQUIRCLE["c"], SQUIRCLE["k"]

    def point(u: float, v: float) -> str:
        return f"{num(cx + u * a)} {num(cy + v * b)}"

    parts = [f"M {point(1, 0)}"]
    for quarter in range(4):
        angle = quarter * math.pi / 2
        cos, sin = math.cos(angle), math.sin(angle)

        def turn(u: float, v: float) -> str:
            return point(u * cos - v * sin, u * sin + v * cos)

        parts.append(
            "C "
            + turn(1, c) + " "
            + turn(m + k, m - k) + " "
            + turn(m, m)
        )
    parts.append("Z")
    return " ".join(parts)


def ring(cx: float, cy: float, r_out: float, r_in: float) -> str:
    """Ring path. Fill it with fill-rule evenodd."""
    return circle(cx, cy, r_out) + " " + circle(cx, cy, r_in)


def arc(cx: float, cy: float, r: float, start: float, end: float) -> str:
    """Open circular arc for stroked drawing. Angles are degrees, clockwise."""
    sweep = end - start
    a0 = math.radians(start)
    a1 = math.radians(end)
    x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
    x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
    large = 1 if abs(sweep) > 180 else 0
    direction = 1 if sweep >= 0 else 0
    return f"M {num(x0)} {num(y0)} A {num(r)} {num(r)} 0 {large} {direction} {num(x1)} {num(y1)}"


def polyline(*points: tuple[float, float], close: bool = False) -> str:
    """Straight segments through the given points."""
    head, *tail = points
    data = f"M {num(head[0])} {num(head[1])} " + " ".join(
        f"L {num(x)} {num(y)}" for x, y in tail
    )
    return data + (" Z" if close else "")


def polygon(*points: tuple[float, float]) -> str:
    """Closed polygon through the given points."""
    return polyline(*points, close=True)


def ellipse(cx: float, cy: float, rx: float, ry: float) -> str:
    """Closed ellipse path using two arcs."""
    return (
        f"M {num(cx - rx)} {num(cy)} "
        f"a {num(rx)} {num(ry)} 0 1 0 {num(2 * rx)} 0 "
        f"a {num(rx)} {num(ry)} 0 1 0 {num(-2 * rx)} 0 Z"
    )


def spokes(cx: float, cy: float, r1: float, r2: float, count: int, offset: float = 0) -> str:
    """Open path with radial line segments, used for sun rays."""
    parts = []
    for index in range(count):
        angle = math.radians(offset + index * 360 / count)
        cos, sin = math.cos(angle), math.sin(angle)
        parts.append(
            f"M {num(cx + r1 * cos)} {num(cy + r1 * sin)} "
            f"L {num(cx + r2 * cos)} {num(cy + r2 * sin)}"
        )
    return " ".join(parts)


def gear(cx: float, cy: float, r_out: float, r_in: float, teeth: int) -> str:
    """Closed gear outline with trapezoid teeth."""
    pitch = 2 * math.pi / teeth
    points: list[tuple[float, float]] = []
    for index in range(teeth):
        base = index * pitch
        for radius, offset in (
            (r_in, 0.0),
            (r_out, 0.15),
            (r_out, 0.35),
            (r_in, 0.50),
        ):
            angle = base + offset * pitch
            points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return polygon(*points)


def leaf(length: float, width: float) -> str:
    """Teardrop leaf in local coordinates. Tip at the origin, body on +x."""
    w = width / 2
    return (
        f"M 0 0 C {num(length * 0.24)} {num(-w)} {num(length * 0.78)} {num(-w)} "
        f"{num(length)} 0 C {num(length * 0.78)} {num(w)} {num(length * 0.24)} {num(w)} 0 0 Z"
    )


def folder(x: float, y: float, w: float, h: float, motif: str = "tab") -> str:
    """Abstract folder outline in the given box. Motifs: tab, curve, pill."""
    def px(u: float) -> float:
        return x + u * w

    def py(v: float) -> float:
        return y + v * h

    if motif == "curve":
        return (
            f"M {num(px(0))} {num(py(0.16))} "
            f"Q {num(px(0))} {num(py(0.04))} {num(px(0.12))} {num(py(0.04))} "
            f"H {num(px(0.40))} Q {num(px(0.48))} {num(py(0.04))} {num(px(0.54))} {num(py(0.16))} "
            f"L {num(px(0.60))} {num(py(0.26))} "
            f"C {num(px(0.68))} {num(py(0.20))} {num(px(0.76))} {num(py(0.22))} {num(px(0.84))} {num(py(0.26))} "
            f"Q {num(px(1.0))} {num(py(0.30))} {num(px(1.0))} {num(py(0.46))} "
            f"V {num(py(0.84))} Q {num(px(1.0))} {num(py(0.96))} {num(px(0.88))} {num(py(0.96))} "
            f"H {num(px(0.12))} Q {num(px(0))} {num(py(0.96))} {num(px(0))} {num(py(0.84))} Z"
        )
    if motif == "pill":
        return (
            f"M {num(px(0.10))} {num(py(0.10))} H {num(px(0.44))} "
            f"Q {num(px(0.56))} {num(py(0.10))} {num(px(0.62))} {num(py(0.22))} "
            f"L {num(px(0.68))} {num(py(0.34))} H {num(px(0.90))} "
            f"Q {num(px(1.0))} {num(py(0.34))} {num(px(1.0))} {num(py(0.48))} "
            f"V {num(py(0.82))} Q {num(px(1.0))} {num(py(0.96))} {num(px(0.86))} {num(py(0.96))} "
            f"H {num(px(0.14))} Q {num(px(0))} {num(py(0.96))} {num(px(0))} {num(py(0.82))} "
            f"V {num(py(0.24))} Q {num(px(0))} {num(py(0.10))} {num(px(0.10))} {num(py(0.10))} Z"
        )
    return (
        f"M {num(px(0.02))} {num(py(0.14))} "
        f"Q {num(px(0.02))} {num(py(0.04))} {num(px(0.12))} {num(py(0.04))} "
        f"H {num(px(0.36))} Q {num(px(0.44))} {num(py(0.04))} {num(px(0.49))} {num(py(0.14))} "
        f"L {num(px(0.53))} {num(py(0.22))} H {num(px(0.90))} "
        f"Q {num(px(0.98))} {num(py(0.22))} {num(px(0.98))} {num(py(0.32))} "
        f"V {num(py(0.84))} Q {num(px(0.98))} {num(py(0.96))} {num(px(0.86))} {num(py(0.96))} "
        f"H {num(px(0.12))} Q {num(px(0.02))} {num(py(0.96))} {num(px(0.02))} {num(py(0.84))} Z"
    )
