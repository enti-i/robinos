# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Icon style presets loaded from ``icon-style.toml``."""
from dataclasses import dataclass
import re
import tomllib
from pathlib import Path

TILES = ("squircle", "rounded", "circle")
SHADOWS = ("soft", "flat")
START_MOTIFS = ("loop", "pinwheel", "sprout")
FOLDER_MOTIFS = ("curve", "tab", "pill")
PALETTE_ROLES = ("tile_top", "tile_bottom", "ink", "accent", "secondary")
SYMBOLIC_ROLES = ("light", "dark")
HEX = re.compile(r"^#[0-9a-f]{6}$")


class StyleError(ValueError):
    """Raised when an icon style preset is invalid."""


@dataclass(frozen=True)
class Style:
    edition: str
    theme: str
    tile: str
    tile_radius: float
    gradient: bool
    shadow: str
    start_motif: str
    folder_motif: str
    palette: dict[str, str]
    symbolic: dict[str, str]


def _check_hex(where: str, key: str, value: object) -> str:
    if not isinstance(value, str) or not HEX.match(value):
        raise StyleError(f"{where}: {key} must be a lowercase #rrggbb color")
    return value


def load_style(path: Path, edition: str) -> Style:
    """Parse and validate one preset. Unknown keys and bad values fail."""
    where = str(path)
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise StyleError(f"{where}: {error}") from error
    expected = {
        "theme",
        "tile",
        "tile_radius",
        "gradient",
        "shadow",
        "start_motif",
        "folder_motif",
        "palette",
        "symbolic",
    }
    missing = sorted(expected - data.keys())
    extra = sorted(data.keys() - expected)
    if missing:
        raise StyleError(f"{where}: missing keys: {', '.join(missing)}")
    if extra:
        raise StyleError(f"{where}: unknown keys: {', '.join(extra)}")
    for key, allowed in (
        ("tile", TILES),
        ("shadow", SHADOWS),
        ("start_motif", START_MOTIFS),
        ("folder_motif", FOLDER_MOTIFS),
    ):
        if data[key] not in allowed:
            raise StyleError(f"{where}: {key} must be one of {', '.join(allowed)}")
    if not isinstance(data["gradient"], bool):
        raise StyleError(f"{where}: gradient must be true or false")
    radius = data["tile_radius"]
    if not isinstance(radius, (int, float)) or isinstance(radius, bool) or not 0 <= radius <= 58:
        raise StyleError(f"{where}: tile_radius must be a number from 0 to 58")
    if not isinstance(data["theme"], str) or not data["theme"].startswith("robin-"):
        raise StyleError(f"{where}: theme must start with robin-")
    palette = data["palette"]
    if not isinstance(palette, dict) or set(palette) != set(PALETTE_ROLES):
        raise StyleError(f"{where}: palette must define {', '.join(PALETTE_ROLES)}")
    symbolic = data["symbolic"]
    if not isinstance(symbolic, dict) or set(symbolic) != set(SYMBOLIC_ROLES):
        raise StyleError(f"{where}: symbolic must define {', '.join(SYMBOLIC_ROLES)}")
    return Style(
        edition=edition,
        theme=data["theme"],
        tile=data["tile"],
        tile_radius=float(radius),
        gradient=data["gradient"],
        shadow=data["shadow"],
        start_motif=data["start_motif"],
        folder_motif=data["folder_motif"],
        palette={key: _check_hex(where, key, palette[key]) for key in PALETTE_ROLES},
        symbolic={key: _check_hex(where, key, symbolic[key]) for key in SYMBOLIC_ROLES},
    )
