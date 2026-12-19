# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Command line interface: python -m robinicons build --edition min|win|gin|all --out DIR"""
import argparse
from pathlib import Path
import sys

from . import GENERATOR, VERSION
from .catalog import ICONS, KINDS
from .style import StyleError, load_style
from .theme import EDITIONS, write_theme

ROOT = Path(__file__).resolve().parents[3]
PRESETS = Path(__file__).resolve().parent / "presets"


def style_paths(edition: str) -> list[tuple[str, Path]]:
    """Return (edition, preset path) pairs. robin-base is always included."""
    if edition == "all":
        selected = list(EDITIONS)
    elif edition in EDITIONS:
        selected = [edition]
    else:
        raise StyleError(f"unknown edition {edition!r}: use min, win, gin or all")
    pairs = [("base", PRESETS / "base.toml")]
    pairs.extend((name, ROOT / "editions" / name / "icon-style.toml") for name in selected)
    return pairs


def build(edition: str, out: Path, cache: bool) -> list[Path]:
    written = []
    for name, path in style_paths(edition):
        written.append(write_theme(load_style(path, name), out, cache=cache))
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="robinicons", description=__doc__)
    parser.add_argument("--version", action="version", version=f"{GENERATOR} {VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)
    build_cmd = commands.add_parser("build", help="generate icon themes")
    build_cmd.add_argument("--edition", default="all", help="min, win, gin or all")
    build_cmd.add_argument("--out", default="target/icons", help="output directory")
    build_cmd.add_argument("--no-cache", action="store_true", help="skip gtk-update-icon-cache")
    commands.add_parser("list", help="list icon names per kind")
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            for target in build(args.edition, Path(args.out), not args.no_cache):
                print(target)
        else:
            for kind in KINDS:
                names = [icon.name for icon in ICONS if icon.kind == kind]
                print(f"{kind}: {' '.join(sorted(names))}")
    except (StyleError, OSError, ValueError) as error:
        print(f"robinicons: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
