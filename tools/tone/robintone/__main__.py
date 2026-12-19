# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Command line interface for robin-tone dynamic colors."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import GENERATOR, VERSION
from .cluster import auto_mode, seed_from_pixels
from .image import load_pixels
from .palette import css, seeded_palettes


def build(wallpaper: Path, out: Path, mode: str, seed: str | None) -> Path:
    """Extract or use a seed color and write GTK4 palette CSS."""
    pixels = load_pixels(wallpaper)
    chosen = seed or seed_from_pixels(pixels)
    palette_mode = auto_mode(pixels) if mode == "auto" else mode
    palettes = seeded_palettes(chosen)
    css_text = css(palettes, palette_mode, chosen, VERSION)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(css_text)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog=GENERATOR, description=__doc__)
    parser.add_argument("--version", action="version", version=f"{GENERATOR} {VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)
    build_cmd = commands.add_parser("build", help="write palette CSS for a wallpaper")
    build_cmd.add_argument("--wallpaper", required=True, help="PPM, PNG or JPEG image")
    build_cmd.add_argument("--out", required=True, help="output CSS file")
    build_cmd.add_argument("--mode", choices=("dark", "light", "auto"), default="dark")
    build_cmd.add_argument("--seed", help="override the extracted seed color (#rrggbb)")
    extract_cmd = commands.add_parser("extract", help="print the extracted seed color")
    extract_cmd.add_argument("--wallpaper", required=True, help="PPM, PNG or JPEG image")
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            print(build(Path(args.wallpaper), Path(args.out), args.mode, args.seed))
        else:
            print(seed_from_pixels(load_pixels(Path(args.wallpaper))))
    except (ValueError, OSError, KeyError) as error:
        print(f"{GENERATOR}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
