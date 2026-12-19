# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks for the icon generator, theme layout and contrast."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET

import pytest

from robinicons import GENERATOR, LICENSE, VERSION
from robinicons.catalog import ICONS, KINDS
from robinicons.style import StyleError, load_style
from robinicons.theme import EDITIONS, write_theme

ROOT = Path(__file__).resolve().parents[3]
SVG_NS = "{http://www.w3.org/2000/svg}"
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
THEMES = ["base", *EDITIONS]
MAX_SVG_BYTES = 6 * 1024


def style_for(edition: str):
    path = (
        ROOT / "tools/icons/robinicons/presets/base.toml"
        if edition == "base"
        else ROOT / f"editions/{edition}/icon-style.toml"
    )
    return load_style(path, edition)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("icons")
    for edition in THEMES:
        write_theme(style_for(edition), out, cache=False)
    return out


def luminance(color: str) -> float:
    channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    a, b = luminance(first), luminance(second)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def svgs(root: Path):
    return sorted(root.rglob("*.svg"))


def test_svgs_are_valid_and_self_describing(built):
    for edition in THEMES:
        theme = built / f"robin-{edition}"
        files = svgs(theme)
        assert files, theme
        for path in files:
            data = path.read_text(encoding="utf-8")
            assert len(data.encode("utf-8")) <= MAX_SVG_BYTES, path
            tree = ET.fromstring(data)
            assert tree.tag == f"{SVG_NS}svg", path
            assert tree.attrib["viewBox"] == "0 0 128 128", path
            assert tree.attrib["width"] == "128" and tree.attrib["height"] == "128", path
            metadata = tree.find(f"{SVG_NS}metadata")
            assert metadata is not None, path
            text = metadata.text or ""
            assert f"Generator: {GENERATOR} {VERSION}" in text, path
            assert f"License: {LICENSE}" in text, path
            assert f"Theme: robin-{edition}" in text, path
            assert f"Icon: {path.stem}" in text, path
            assert tree.find(f"{SVG_NS}title") is not None, path
            assert "SPDX-" + "License-Identifier: CC-BY-SA-4.0" in data, path


def test_symbolic_and_regular_rendering_rules(built):
    for edition in THEMES:
        for icon in ICONS:
            folder = built / f"robin-{edition}" / "scalable" / icon.kind
            regular = (folder / f"{icon.name}.svg").read_text(encoding="utf-8")
            assert len(ET.fromstring(regular)) > 0
            if icon.kind == "apps":
                assert 'fill="url(#tile)"' in regular or 'fill="#' in regular, icon.name
                assert "currentColor" not in regular, icon.name
            if icon.symbolic:
                symbolic = (folder / f"{icon.name}-symbolic.svg").read_text(encoding="utf-8")
                body = ET.fromstring(symbolic)
                assert len(body) >= 2, icon.name
                assert "currentColor" in symbolic, icon.name
                assert "url(#" not in symbolic, icon.name
                assert not HEX.search(symbolic), icon.name
                assert "opacity=" not in symbolic, icon.name
            else:
                assert not (folder / f"{icon.name}-symbolic.svg").exists(), icon.name


def test_theme_index_lists_all_directories(built):
    for edition in THEMES:
        theme = built / f"robin-{edition}"
        index = (theme / "index.theme").read_text(encoding="utf-8")
        header = index.split("\n\n", 1)[0]
        assert header.startswith("[Icon Theme]\n")
        assert f"Name=robin-{edition}" in header
        assert "Inherits=robin-base,hicolor" in header
        directories = re.search(r"^Directories=(.+)$", header, re.M).group(1).split(",")
        assert directories == [f"scalable/{kind}" for kind in KINDS]
        example = re.search(r"^Example=(.+)$", header, re.M).group(1)
        assert (theme / "scalable/apps" / f"{example}.svg").exists()
        for kind in KINDS:
            section = re.search(rf"^\[scalable/{kind}\]\n((?:.+\n)+)", index, re.M).group(1)
            assert "Type=Scalable" in section and "Size=128" in section
            names = {path.name for path in (theme / "scalable" / kind).glob("*.svg")}
            assert names, kind
        tracked = {path.stem for path in svgs(theme)}
        assert len(tracked) == sum(1 + int(icon.symbolic) for icon in ICONS)


def test_deterministic_output(tmp_path):
    for edition in THEMES:
        write_theme(style_for(edition), tmp_path / "first", cache=False)
        write_theme(style_for(edition), tmp_path / "second", cache=False)
    first = {p.relative_to(tmp_path / "first"): p.read_bytes()
             for p in (tmp_path / "first").rglob("*") if p.is_file()}
    second = {p.relative_to(tmp_path / "second"): p.read_bytes()
              for p in (tmp_path / "second").rglob("*") if p.is_file()}
    assert first.keys() == second.keys()
    assert all(first[key] == second[key] for key in first)


def test_required_icons_match_crates(built):
    source = (ROOT / "crates/robin-ui-kit/src/icons.rs").read_text(encoding="utf-8")
    block = re.search(r"REQUIRED_ICONS[^=]*=\s*&\[(.*?)\];", source, re.S)
    assert block, "REQUIRED_ICONS missing"
    required = set(re.findall(r'"([a-z0-9-]+)"', block.group(1)))
    catalog = {icon.name for icon in ICONS}
    assert required == catalog, sorted(required ^ catalog)
    used = set()
    for crate in (ROOT / "crates").glob("*/src/*.rs"):
        text = crate.read_text(encoding="utf-8")
        used.update(re.findall(r'icon_name\("([a-z0-9-]+)"\)', text))
        used.update(re.findall(r'icon\("([a-z0-9-]+)"\)', text))
    assert used <= catalog, sorted(used - catalog)
    for edition in THEMES:
        available = {path.stem for path in svgs(built / f"robin-{edition}")}
        missing = sorted(name for name in required if name not in available)
        assert not missing, (edition, missing)


def test_symbolic_contrast_against_theme_surfaces():
    for edition in EDITIONS:
        style = style_for(edition)
        theme = tomllib.loads((ROOT / f"editions/{edition}/theme.toml").read_text(encoding="utf-8"))
        assert contrast(style.symbolic["light"], theme["light"]["surface"]) >= 4.5, edition
        assert contrast(style.symbolic["dark"], theme["dark"]["surface"]) >= 4.5, edition
        assert contrast(style.symbolic["dark"], theme["contrast"]["surface"]) >= 4.5, edition
        for role in ("ink", "accent", "secondary"):
            assert contrast(style.palette[role], style.palette["tile_bottom"]) >= 3.0, (edition, role)
        assert contrast(style.palette["tile_bottom"], style.palette["accent"]) >= 3.0, edition
        assert contrast(style.palette["tile_bottom"], style.palette["ink"]) >= 3.0, edition


def test_style_presets_match_schema():
    schema = json.loads((ROOT / "editions/icon-style.schema.json").read_text(encoding="utf-8"))
    properties = schema["properties"]
    for edition in THEMES:
        path = (
            ROOT / "tools/icons/robinicons/presets/base.toml"
            if edition == "base"
            else ROOT / f"editions/{edition}/icon-style.toml"
        )
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        assert set(schema["required"]) <= set(data)
        assert set(data) == set(properties)
        assert data["theme"] == f"robin-{edition}"
        for key, spec in properties.items():
            if "enum" in spec:
                assert data[key] in spec["enum"], (path, key)
            if spec.get("type") == "string" and "pattern" in spec:
                assert re.match(spec["pattern"], data[key]), (path, key)
            if spec.get("type") == "number":
                assert spec["minimum"] <= data[key] <= spec["maximum"], (path, key)
            if spec.get("type") == "object":
                assert set(data[key]) == set(spec["properties"]), (path, key)
                color = spec["properties"][next(iter(spec["properties"]))]["$ref"].split("/")[-1]
                pattern = schema["$defs"][color]["pattern"]
                for value in data[key].values():
                    assert re.match(pattern, value), (path, key, value)


@pytest.mark.parametrize(
    "change, message",
    [
        ({"tile": "hexagon"}, "tile must be one of"),
        ({"gradient": "yes"}, "gradient must be true or false"),
        ({"tile_radius": 99}, "tile_radius"),
        ({"theme": "blue"}, "theme must start with robin-"),
        ({"palette": {"ink": "#123456"}}, "palette must define"),
        ({"palette": {"tile_top": "#ABCDEF", "tile_bottom": "#000000", "ink": "#ffffff",
                      "accent": "#ffffff", "secondary": "#ffffff"}}, "lowercase #rrggbb"),
        ({"unknown": 1}, "unknown keys"),
    ],
)
def test_bad_presets_fail_with_clear_message(tmp_path, change, message):
    base = (ROOT / "tools/icons/robinicons/presets/base.toml").read_text(encoding="utf-8")
    data = tomllib.loads(base)
    if change.get("palette") and len(change["palette"]) == 1 and "must define" in message:
        data["palette"] = change["palette"]
    else:
        data.update(change)

    def scalar(value):
        if isinstance(value, bool):
            return str(value).lower()
        if isinstance(value, str):
            return f'"{value}"'
        return str(value)

    lines = [f"{key} = {scalar(value)}" for key, value in data.items() if not isinstance(value, dict)]
    for key, value in data.items():
        if isinstance(value, dict):
            lines.append(f"[{key}]")
            lines.extend(f"{k} = {scalar(v)}" for k, v in value.items())
    path = tmp_path / "bad.toml"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(StyleError, match=message):
        load_style(path, "test")
    missing = tmp_path / "missing.toml"
    missing.write_text('theme = "robin-x"\n', encoding="utf-8")
    with pytest.raises(StyleError, match="missing keys"):
        load_style(missing, "test")


def test_svgs_have_no_external_content(built):
    for path in svgs(built):
        text = path.read_text(encoding="utf-8")
        for pattern in (r"<image", r"<text", r"<script", r"@import", r"font-family", r"href="):
            assert not re.search(pattern, text), (path, pattern)
        stripped = text.replace("http://www.w3.org/2000/svg", "")
        assert "http://" not in stripped and "https://" not in stripped, path


def test_cli_builds_single_edition(tmp_path):
    out = tmp_path / "out"
    result = subprocess.run(
        [sys.executable, "-m", "robinicons", "build", "--edition", "gin", "--out", str(out), "--no-cache"],
        cwd=ROOT, capture_output=True, text=True, env={"PYTHONPATH": str(ROOT / "tools/icons")},
    )
    assert result.returncode == 0, result.stderr
    assert sorted(path.name for path in out.iterdir()) == ["robin-base", "robin-gin"]
    assert "robin-gin" in result.stdout
    bad = subprocess.run(
        [sys.executable, "-m", "robinicons", "build", "--edition", "kde", "--out", str(out)],
        cwd=ROOT, capture_output=True, text=True, env={"PYTHONPATH": str(ROOT / "tools/icons")},
    )
    assert bad.returncode == 1
    assert "unknown edition" in bad.stderr
