# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Color math: sRGB, linear RGB, OKLab, OKLCH and WCAG contrast.

Only the standard library is used so the tonal palette code stays portable.
"""
from __future__ import annotations

import math

Vector = tuple[float, float, float]

_EPSILON = 1e-12


def parse_hex(text: str) -> tuple[int, int, int]:
    """Parse ``#rrggbb`` (or ``rrggbb``) into three 8-bit channels."""
    value = text.strip().lstrip("#")
    if len(value) != 6 or any(c not in "0123456789abcdefABCDEF" for c in value):
        raise ValueError(f"invalid color {text!r}: expected #rrggbb")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def format_hex(rgb: tuple[int, int, int]) -> str:
    """Format three 8-bit channels as lowercase ``#rrggbb``."""
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, round(c))) for c in rgb))


def srgb_to_linear(channel: float) -> float:
    """Convert one sRGB channel in 0..1 to linear light."""
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def linear_to_srgb(channel: float) -> float:
    """Convert one linear-light channel in 0..1 to sRGB."""
    if channel <= 0.0031308:
        return 12.92 * channel
    return 1.055 * (max(channel, 0.0) ** (1 / 2.4)) - 0.055


def rgb_to_oklab(rgb: Vector) -> Vector:
    """Convert sRGB channels in 0..1 to OKLab."""
    r, g, b = (srgb_to_linear(c) for c in rgb)
    ll = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_ = math.copysign(abs(ll) ** (1 / 3), ll)
    m_ = math.copysign(abs(m) ** (1 / 3), m)
    s_ = math.copysign(abs(s) ** (1 / 3), s)
    return (
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_,
    )


def oklab_to_linear(lab: Vector) -> Vector:
    """Convert OKLab to linear-light sRGB channels (unclipped)."""
    lightness, a, b = lab
    l_ = lightness + 0.3963377774 * a + 0.2158037573 * b
    m_ = lightness - 0.1055613458 * a - 0.0638541728 * b
    s_ = lightness - 0.0894841775 * a - 1.2914855480 * b
    ll = l_ * l_ * l_
    m = m_ * m_ * m_
    s = s_ * s_ * s_
    return (
        4.0767416621 * ll - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * ll + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * ll - 0.7034186147 * m + 1.7076147010 * s,
    )


def oklab_to_rgb(lab: Vector) -> Vector:
    """Convert OKLab to gamut-clipped sRGB channels in 0..1."""
    r, g, b = oklab_to_linear(lab)
    return tuple(min(1.0, max(0.0, linear_to_srgb(max(0.0, c)))) for c in (r, g, b))  # type: ignore[return-value]


def in_gamut(lab: Vector) -> bool:
    """Return True when the OKLab color lies inside the sRGB gamut."""
    return all(-1e-6 <= c <= 1.0 + 1e-6 for c in oklab_to_linear(lab))


def lch_to_oklab(lightness: float, chroma: float, hue: float) -> Vector:
    """Convert lightness (0..1), chroma and hue in degrees to OKLab."""
    radians = math.radians(hue)
    return (lightness, chroma * math.cos(radians), chroma * math.sin(radians))


def oklab_to_lch(lab: Vector) -> Vector:
    """Convert OKLab to (lightness, chroma, hue degrees)."""
    lightness, a, b = lab
    chroma = math.hypot(a, b)
    hue = math.degrees(math.atan2(b, a)) % 360.0
    return (lightness, chroma, hue)


def oklch_to_rgb(lightness: float, chroma: float, hue: float) -> tuple[int, int, int]:
    """Convert OKLCH to an 8-bit sRGB color, reducing chroma to fit the gamut."""
    lightness = min(1.0, max(0.0, lightness))
    chroma = max(0.0, chroma)
    lab = lch_to_oklab(lightness, chroma, hue)
    if not in_gamut(lab):
        low, high = 0.0, chroma
        for _ in range(24):
            mid = (low + high) / 2
            if in_gamut(lch_to_oklab(lightness, mid, hue)):
                low = mid
            else:
                high = mid
        lab = lch_to_oklab(lightness, low, hue)
    r, g, b = oklab_to_rgb(lab)
    return (round(r * 255), round(g * 255), round(b * 255))


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    """WCAG relative luminance of an 8-bit sRGB color."""
    channels = []
    for value in rgb:
        linear = srgb_to_linear(value / 255)
        channels.append(linear)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(first: tuple[int, int, int], second: tuple[int, int, int]) -> float:
    """WCAG contrast ratio between two 8-bit sRGB colors (1..21)."""
    a = relative_luminance(first)
    b = relative_luminance(second)
    lighter, darker = max(a, b), min(a, b)
    return (lighter + 0.05) / (darker + 0.05 + _EPSILON)
