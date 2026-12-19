# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Parametric icon generator for the ro.bin icon themes.

The package uses only the Python standard library. Every icon is built from
parametric paths in a 128 by 128 view box. The edition presets in
``editions/<edition>/icon-style.toml`` select tile shape, palette and motion
motifs. Output is deterministic: equal input gives equal bytes.
"""

GENERATOR = "robinicons"
VERSION = "0.1.0"
LICENSE = "CC-BY-SA-4.0"
