# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks for generated logos, wallpapers, Plymouth, GRUB and release texts."""
import os
from pathlib import Path
import re
import shlex
import struct
import subprocess
import sys
import zlib
import xml.etree.ElementTree as ET

import pytest

from robinbranding import EDITIONS, GENERATOR, VERSION, grub, logos, plymouth, raster, wallpapers
from robinbranding.palette import EDITIONS as PALETTES

ROOT = Path(__file__).resolve().parents[3]
SVG_NS = "{http://www.w3.org/2000/svg}"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("branding")
    env = dict(os.environ, PYTHONPATH=str(ROOT / "tools/branding"))
    result = subprocess.run(
        [sys.executable, "-m", "robinbranding", "build", "--edition", "all", "--out", str(out)],
        cwd=ROOT, capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, result.stderr
    return out


def parse_png(path: Path) -> tuple[int, int, int, int, bytes]:
    """Validate PNG chunks and return width, height, bit depth, color type, data."""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    position = 8
    info = None
    payload = b""
    seen_end = False
    while position < len(data):
        length = struct.unpack(">I", data[position:position + 4])[0]
        kind = data[position + 4:position + 8]
        body = data[position + 8:position + 8 + length]
        crc = struct.unpack(">I", data[position + 8 + length:position + 12 + length])[0]
        assert crc == zlib.crc32(kind + body) & 0xFFFFFFFF, (path, kind)
        if kind == b"IHDR":
            info = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            payload += body
        elif kind == b"IEND":
            seen_end = True
        position += 12 + length
    assert seen_end and info, path
    width, height, depth, color, _, _, _ = info
    assert depth == 8 and color == 6, path
    return width, height, depth, color, zlib.decompress(payload)


def test_os_release_fields(built):
    for edition in EDITIONS:
        text = (built / edition / "etc/os-release").read_text(encoding="utf-8")
        values = {}
        for line in text.strip().splitlines():
            key, value = line.split("=", 1)
            values[key] = shlex.split(value)[0]
        assert values["NAME"] == "ro.bin"
        assert values["ID"] == "robin"
        assert values["ID_LIKE"] == "arch"
        assert values["VARIANT"] == f"ro.{edition}"
        assert values["VARIANT_ID"] == edition
        assert values["HOME_URL"] == "https://github.com/enti-i/robinos"
        assert values["BUG_REPORT_URL"] == "https://github.com/enti-i/robinos/issues"
        assert values["PRETTY_NAME"] == f"ro.bin (ro.{edition})"
        assert values["LOGO"] == "robin-start"


def test_issue_motd_and_lsb(built):
    for edition in EDITIONS:
        variant = f"ro.{edition}"
        assert (built / edition / "etc/issue").read_text() == f"ro.bin ({variant}) \\n \\l\n"
        motd = (built / edition / "etc/motd").read_text(encoding="utf-8")
        assert variant in motd and "Arch-based" in motd and "Arch-basiertes" in motd
        lsb = (built / edition / "etc/lsb-release").read_text(encoding="utf-8")
        assert "DISTRIB_ID=robin" in lsb
        assert f"DISTRIB_CODENAME={edition}" in lsb
        assert f'DISTRIB_DESCRIPTION="ro.bin ({variant})"' in lsb


def test_logo_svgs_are_valid_originals(built):
    folder = built / "min/usr/share/robin/branding/logos"
    expected = {"logo-full.svg", "logo-mono.svg", "logo-inverted.svg", "favicon.svg",
                "app-icon.svg", "logo-wordmark.svg"}
    assert {path.name for path in folder.glob("*.svg")} == expected
    for name in expected:
        text = (folder / name).read_text(encoding="utf-8")
        tree = ET.fromstring(text)
        assert tree.tag == f"{SVG_NS}svg"
        assert tree.attrib["viewBox"] == "0 0 160 160"
        metadata = tree.find(f"{SVG_NS}metadata")
        assert metadata is not None
        assert f"Generator: {GENERATOR} {VERSION}" in metadata.text
        assert "License: CC-BY-SA-4.0" in metadata.text
        assert "SPDX-" + "License-Identifier: CC-BY-SA-4.0" in text
        assert "<image" not in text and "href=" not in text
        without_namespace = text.replace("http://www.w3.org/2000/svg", "")
        assert "http://" not in without_namespace and "https://" not in without_namespace
    assert "ro.bin" in (folder / "logo-wordmark.svg").read_text(encoding="utf-8")
    full = (folder / "logo-full.svg").read_text(encoding="utf-8")
    assert full == (ROOT / "assets/robin.svg").read_text(encoding="utf-8")


def test_favicon_and_app_icon_png(built):
    folder = built / "min/usr/share/robin/branding/logos"
    for name, size in (("favicon-16.png", 16), ("favicon-32.png", 32), ("app-icon-512.png", 512)):
        width, height, _, _, _ = parse_png(folder / name)
        assert width == size and height == size
    pixels = logos.logo_png(32)
    assert pixels == logos.logo_png(32)
    assert pixels[3] == 0, "corner must stay transparent"
    center = (16 * 32 + 16) * 4
    assert pixels[center + 3] == 255, "mark center must be opaque"
    raw = open(folder / "favicon-32.png", "rb").read()
    assert raw == open(folder / "favicon-32.png", "rb").read()


def test_wallpapers(built):
    for edition in EDITIONS:
        path = built / edition / f"usr/share/backgrounds/robin/wallpaper-{edition}.png"
        width, height, _, _, raw = parse_png(path)
        assert width == wallpapers.WIDTH and height == wallpapers.HEIGHT
        assert len(raw) == height * (1 + width * 4)
        stride = 1 + width * 4
        assert all(raw[row * stride] == 0 for row in range(height)), "filter byte is 0"
        assert raw[4] == 255, "wallpaper must be opaque"
    small = wallpapers._render("min", 96, 54)
    assert small == wallpapers._render("min", 96, 54)
    assert wallpapers._render("min", 32, 18) != wallpapers._render("win", 32, 18)


def test_plymouth_theme(built):
    for edition in EDITIONS:
        name = f"robin-{edition}"
        folder = built / edition / "usr/share/plymouth/themes" / name
        descriptor = (folder / f"{name}.plymouth").read_text(encoding="utf-8")
        assert descriptor.startswith("[Plymouth Theme]\n")
        assert "ModuleName=script" in descriptor
        assert f"ImageDir=/usr/share/plymouth/themes/{name}" in descriptor
        assert f"ScriptFile=/usr/share/plymouth/themes/{name}/{name}.script" in descriptor
        script = (folder / f"{name}.script").read_text(encoding="utf-8")
        assert "Window.SetBackgroundTopColor(" in script
        assert "Plymouth.SetRefreshFunction(" in script
        frames = sorted((folder / "frames").glob("frame-*.png"))
        assert len(frames) == plymouth.FRAMES
        for index, frame in enumerate(frames):
            assert f'Image("frames/frame-{index:02d}.png")' in script
            width, height, _, _, payload = parse_png(frame)
            assert width == plymouth.FRAME_SIZE and height == plymouth.FRAME_SIZE
            assert payload[4] == 255, "frames must be opaque"
            assert frame.stat().st_size <= 30 * 1024
        assert frames[0].read_bytes() != frames[plymouth.FRAMES // 2].read_bytes()
    assert plymouth.frame_pixels("min", 5) == plymouth.frame_pixels("min", 5)
    assert plymouth.frame_pixels("min", 0) != plymouth.frame_pixels("min", plymouth.FRAMES // 2)


def test_grub_theme(built):
    for edition in EDITIONS:
        colors = PALETTES[edition]
        folder = built / edition / "boot/grub/themes" / f"robin-{edition}"
        theme = (folder / "theme.txt").read_text(encoding="utf-8")
        assert 'desktop-image: "background.png"' in theme
        assert 'text = "ro.bin"' in theme
        assert f'text = "{colors["variant"]}"' in theme
        assert 'id = "__timeout__"' in theme
        assert 'selected_item_pixmap_style = "select_*.png"' in theme
        assert f'selected_item_color = "{colors["surface"]}"' in theme
        assert "font =" not in theme
        width, height, _, _, _ = parse_png(folder / "background.png")
        assert width == wallpapers.WIDTH and height == wallpapers.HEIGHT
        for part in ("c", "n", "s", "e", "w", "nw", "ne", "sw", "se"):
            path = folder / f"select_{part}.png"
            assert path.exists(), path
            parse_png(path)
        assert parse_png(folder / "select_c.png")[:2] == (grub.CENTER_WIDTH, grub.ITEM_HEIGHT)
        assert parse_png(folder / "select_w.png")[:2] == (grub.CAP_WIDTH, grub.ITEM_HEIGHT)


def test_pf2_font_name_parser(tmp_path):
    def chunk(kind: bytes, body: bytes) -> bytes:
        return kind + struct.pack(">I", len(body)) + body

    body = chunk(b"NAME", b"Inter Regular 20") + chunk(b"PTSZ", struct.pack(">I", 20))
    data = b"FILE" + struct.pack(">I", len(body)) + body
    assert grub.pf2_name(data) == "Inter Regular 20"
    assert grub.pf2_name(b"XXXX") is None
    assert grub.pf2_name(b"FILE\x00\x00\x00\x04") is None
    theme = grub.theme_txt("min", {"title": "Inter Bold 34", "item": "Inter Regular 20",
                                   "small": "Inter Regular 16"})
    assert 'font = "Inter Bold 34"' in theme
    assert 'item_font = "Inter Regular 20"' in theme
    assert 'terminal-font: "Inter Regular 16"' in theme


def test_missing_font_tool_is_reported(tmp_path):
    if not __import__("shutil").which("grub-mkfont"):
        with pytest.raises(RuntimeError, match="grub-mkfont"):
            grub.write_theme("min", tmp_path, tmp_path / "missing.ttf")


def test_cli_rejects_unknown_edition():
    env = dict(os.environ, PYTHONPATH=str(ROOT / "tools/branding"))
    result = subprocess.run(
        [sys.executable, "-m", "robinbranding", "build", "--edition", "kde"],
        cwd=ROOT, capture_output=True, text=True, env=env,
    )
    assert result.returncode == 1
    assert "unknown edition" in result.stderr
    listing = subprocess.run(
        [sys.executable, "-m", "robinbranding", "list"],
        cwd=ROOT, capture_output=True, text=True, env=env,
    )
    assert listing.returncode == 0
    assert all(f"{edition}:" in listing.stdout for edition in EDITIONS)


def test_png_writer_is_deterministic(tmp_path):
    pixels = raster.Canvas(4, 4, (10, 20, 30, 255)).rows()
    first, second = tmp_path / "a.png", tmp_path / "b.png"
    raster.write_png(first, 4, 4, pixels)
    raster.write_png(second, 4, 4, pixels)
    assert first.read_bytes() == second.read_bytes()
    with pytest.raises(ValueError):
        raster.write_png(first, 4, 4, b"\x00" * 8)
