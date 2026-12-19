# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Small pure-Python rasterizer with signed distance shapes and a PNG writer."""
import math
from pathlib import Path
import struct
import zlib


def hex_rgb(text: str) -> tuple[int, int, int]:
    """Convert ``#rrggbb`` to an RGB tuple."""
    return int(text[1:3], 16), int(text[3:5], 16), int(text[5:7], 16)


def mix(first: tuple[int, int, int], second: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    """Linear blend between two RGB colors."""
    return tuple(int(round(a + (b - a) * amount)) for a, b in zip(first, second))


def write_png(path: Path, width: int, height: int, pixels: bytes) -> None:
    """Write RGBA8 pixels top-down as a PNG file."""
    stride = width * 4
    if len(pixels) != stride * height:
        raise ValueError("pixel buffer does not match image size")
    raw = bytearray()
    for row in range(height):
        raw.append(0)
        raw += pixels[row * stride:(row + 1) * stride]

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    Path(path).write_bytes(data)


class Canvas:
    """RGBA canvas with anti-aliased SDF painting."""

    def __init__(self, width: int, height: int, fill: tuple[int, int, int, int] = (0, 0, 0, 0)):
        self.width = width
        self.height = height
        self.pixels = bytearray(bytes(fill) * (width * height))

    def blend(self, x: int, y: int, rgb: tuple[int, int, int], alpha: float) -> None:
        """Source-over blend of one pixel."""
        if alpha <= 0:
            return
        index = (y * self.width + x) * 4
        pixels = self.pixels
        da = pixels[index + 3] / 255.0
        oa = alpha + da * (1 - alpha)
        if oa <= 0:
            return
        for channel in range(3):
            dst = pixels[index + channel] / 255.0
            value = (rgb[channel] / 255.0 * alpha + dst * da * (1 - alpha)) / oa
            pixels[index + channel] = int(round(value * 255))
        pixels[index + 3] = int(round(oa * 255))

    def shape(self, sdf, paint, bbox=None, alpha: float = 1.0, feather: float = 1.0) -> None:
        """Paint a signed distance shape. Negative distances are inside."""
        if bbox is None:
            bbox = (0, 0, self.width, self.height)
        x0, y0, x1, y1 = (int(round(value)) for value in bbox)
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(self.width, x1), min(self.height, y1)
        flat = not callable(paint)
        for y in range(y0, y1):
            py = y + 0.5
            for x in range(x0, x1):
                px = x + 0.5
                coverage = 0.5 - sdf(px, py) / feather
                if coverage <= 0:
                    continue
                if coverage > 1:
                    coverage = 1
                self.blend(x, y, paint if flat else paint(px, py), coverage * alpha)

    def rows(self) -> bytes:
        """Return the pixel buffer."""
        return bytes(self.pixels)


def circle_sdf(cx: float, cy: float, radius: float):
    def sdf(x: float, y: float) -> float:
        return math.hypot(x - cx, y - cy) - radius

    return sdf


def ring_sdf(cx: float, cy: float, outer: float, inner: float):
    middle = (outer + inner) / 2
    half = (outer - inner) / 2

    def sdf(x: float, y: float) -> float:
        return abs(math.hypot(x - cx, y - cy) - middle) - half

    return sdf


def box_sdf(cx: float, cy: float, half_w: float, half_h: float, radius: float = 0):
    inner_w = max(half_w - radius, 0)
    inner_h = max(half_h - radius, 0)

    def sdf(x: float, y: float) -> float:
        dx = abs(x - cx) - inner_w
        dy = abs(y - cy) - inner_h
        outside = math.hypot(max(dx, 0), max(dy, 0))
        inside = min(max(dx, dy), 0)
        return outside + inside - radius

    return sdf


def squircle_sdf(cx: float, cy: float, half: float, exponent: float = 4.0):
    def sdf(x: float, y: float) -> float:
        u = abs(x - cx) / half
        v = abs(y - cy) / half
        return ((u ** exponent + v ** exponent) ** (1.0 / exponent) - 1.0) * half

    return sdf


def union(*shapes):
    def sdf(x: float, y: float) -> float:
        return min(shape(x, y) for shape in shapes)

    return sdf


def intersect(*shapes):
    def sdf(x: float, y: float) -> float:
        return max(shape(x, y) for shape in shapes)

    return sdf
