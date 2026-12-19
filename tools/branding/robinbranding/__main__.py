# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Command line interface for the ro.bin branding generator."""
import argparse
from pathlib import Path
import sys

from . import EDITIONS, GENERATOR, VERSION, grub, logos, plymouth, text, wallpapers
from .palette import EDITIONS as PALETTES


def build(edition: str, out: Path, font: Path | None) -> Path:
    """Generate every branding asset for one edition below ``out``."""
    root = out / edition
    root.mkdir(parents=True, exist_ok=True)
    text.write_texts(edition, root)
    logos.write_logos(root / "usr/share/robin/branding/logos")
    background = root / "usr/share/backgrounds/robin"
    background.mkdir(parents=True, exist_ok=True)
    wallpapers.write_wallpaper(edition, background / f"wallpaper-{edition}.png")
    plymouth.write_theme(edition, root)
    grub.write_theme(edition, root, font)
    return root


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog=GENERATOR, description=__doc__)
    parser.add_argument("--version", action="version", version=f"{GENERATOR} {VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)
    build_cmd = commands.add_parser("build", help="generate branding assets")
    build_cmd.add_argument("--edition", default="all", help="min, win, gin or all")
    build_cmd.add_argument("--out", default="target/branding", help="output directory")
    build_cmd.add_argument("--font", help="TTF file for GRUB PF2 fonts via grub-mkfont")
    commands.add_parser("list", help="list edition palettes")
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            names = list(EDITIONS) if args.edition == "all" else [args.edition]
            for name in names:
                if name not in EDITIONS:
                    raise ValueError(f"unknown edition {name!r}: use min, win, gin or all")
                font = Path(args.font) if args.font else None
                print(build(name, Path(args.out), font))
        else:
            for name, colors in PALETTES.items():
                print(f"{name}: {colors['variant']} accent={colors['accent']}")
    except (ValueError, OSError, RuntimeError, KeyError) as error:
        print(f"{GENERATOR}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
