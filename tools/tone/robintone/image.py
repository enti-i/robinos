# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Load wallpaper pixels for the palette extractor.

PPM (P3/P6) works with the standard library. PNG and JPEG files go through
Pillow when it is importable; the CLI reports a clear error otherwise.
"""
from __future__ import annotations

from pathlib import Path

MAX_SAMPLE = 64
_WHITESPACE = b" \t\r\n"


def _ppm_tokens(data: bytes) -> list[bytes]:
    tokens: list[bytes] = []
    index = 0
    while index < len(data):
        byte = data[index : index + 1]
        if byte in _WHITESPACE:
            index += 1
        elif byte == b"#":
            while index < len(data) and data[index : index + 1] not in b"\r\n":
                index += 1
        else:
            start = index
            while index < len(data) and data[index : index + 1] not in b" \t\r\n#":
                index += 1
            tokens.append(data[start:index])
    return tokens


def _ppm_header(path: Path, data: bytes) -> tuple[int, int, int, int]:
    """Return width, height, maxval and the byte offset of the pixel data."""
    index = 2
    tokens: list[bytes] = []
    while len(tokens) < 3:
        while index < len(data) and data[index : index + 1] in _WHITESPACE:
            index += 1
        if index >= len(data):
            raise ValueError(f"{path}: truncated PPM header")
        if data[index : index + 1] == b"#":
            while index < len(data) and data[index : index + 1] not in b"\r\n":
                index += 1
            continue
        start = index
        while index < len(data) and data[index : index + 1] not in b" \t\r\n#":
            index += 1
        tokens.append(data[start:index])
    try:
        width, height, maximum = (int(token) for token in tokens)
    except ValueError as error:
        raise ValueError(f"{path}: invalid PPM header") from error
    if width <= 0 or height <= 0:
        raise ValueError(f"{path}: invalid PPM dimensions")
    if maximum != 255:
        raise ValueError(f"{path}: only 8-bit PPM files are supported")
    return width, height, maximum, index


def read_ppm(path: Path) -> tuple[int, int, list[tuple[int, int, int]]]:
    """Read a binary (P6) or ASCII (P3) PPM image."""
    data = path.read_bytes()
    magic = data[:2]
    if magic not in (b"P6", b"P3"):
        raise ValueError(f"{path}: not a PPM file")
    width, height, _, index = _ppm_header(path, data)
    count = width * height * 3
    if magic == b"P6":
        raw = data[index + 1 :]
        if len(raw) < count:
            raise ValueError(f"{path}: truncated PPM pixel data")
        pixels = [(raw[i], raw[i + 1], raw[i + 2]) for i in range(0, count, 3)]
        return width, height, pixels
    try:
        values = [int(token) for token in _ppm_tokens(data[index:])]
    except ValueError as error:
        raise ValueError(f"{path}: invalid PPM pixel value") from error
    if len(values) < count:
        raise ValueError(f"{path}: truncated PPM pixel data")
    pixels = [tuple(values[i : i + 3]) for i in range(0, count, 3)]
    return width, height, pixels  # type: ignore[return-value]


def read_pillow(path: Path) -> tuple[int, int, list[tuple[int, int, int]]]:
    """Read any Pillow-supported image."""
    try:
        from PIL import Image  # type: ignore[import-not-found]
    except ImportError as error:
        raise ValueError(
            f"{path}: PNG/JPEG input needs Pillow; use a PPM file or install pillow"
        ) from error
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        width, height = rgb.size
        pixels = list(rgb.getdata())
    return width, height, [(int(r), int(g), int(b)) for r, g, b in pixels]


def load_pixels(path: Path, limit: int = MAX_SAMPLE) -> list[tuple[int, int, int]]:
    """Load an image and sample at most ``limit`` columns and rows."""
    if not path.is_file():
        raise ValueError(f"wallpaper not found: {path}")
    magic = path.read_bytes()[:2]
    if magic in (b"P6", b"P3"):
        width, height, pixels = read_ppm(path)
    else:
        width, height, pixels = read_pillow(path)
    step_x = max(1, (width + limit - 1) // limit)
    step_y = max(1, (height + limit - 1) // limit)
    sampled: list[tuple[int, int, int]] = []
    for y in range(0, height, step_y):
        row = y * width
        for x in range(0, width, step_x):
            sampled.append(pixels[row + x])
    return sampled
