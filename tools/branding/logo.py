# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path

logo = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 160" width="160" height="160" role="img">
  <!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
  <!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
  <title>ro.bin</title>
  <metadata>Generator: tools/branding/logo.py</metadata>
  <rect x="4" y="4" width="152" height="152" rx="46" fill="#112639"/>
  <path fill="#66e6cf" d="M37 121V73a36 36 0 0 1 36-36h22L75 57h-2a16 16 0 0 0-16 16v28z"/>
  <path fill="#f3f6ea" fill-rule="evenodd" d="M71 121V80l20-20v9a27 27 0 1 1-1 52zm17-26a10 10 0 1 0 20 0 10 10 0 1 0-20 0"/>
  <circle cx="115" cy="45" r="10" fill="#ff865b"/>
</svg>
"""
(Path(__file__).resolve().parents[2] / "assets/robin.svg").write_text(logo)
