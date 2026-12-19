# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks for the PKGBUILDs and desktop entries of the ro.bin packages (M6)."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = ROOT / "packages"
EDITIONS = ("min", "win", "gin")
BINARIES = (
    "robin-comp",
    "robin-panel",
    "robin-launcher",
    "robin-session",
    "robin-dock",
    "robin-notify",
    "robin-quick",
    "robin-osd",
    "robin-lock",
    "robin-greeter",
    "robin-files",
    "robin-settings",
    "robin-overlay",
)
OWNED = (
    "robin-desktop",
    "robin-branding",
    "robin-edition-min",
    "robin-edition-win",
    "robin-edition-gin",
)


def run(cmd, **kwargs):
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, **kwargs)


def pkgbuild_vars(path):
    script = (
        'source "$1"; '
        'printf "PKGNAME=%s\\n" "$pkgname"; '
        'printf "PKGVER=%s\\n" "$pkgver"; '
        'printf "LICENSE=%s\\n" "${license[*]}"; '
        'printf "ARCH=%s\\n" "${arch[*]}"; '
        'printf "URL=%s\\n" "$url"; '
        'printf "DEPENDS=%s\\n" "${depends[*]:-}"; '
        'printf "PROVIDES=%s\\n" "${provides[*]:-}"; '
        'printf "CONFLICTS=%s\\n" "${conflicts[*]:-}"; '
        'printf "BACKUP=%s\\n" "${backup[*]:-}"'
    )
    result = run(["bash", "-c", script, "_", str(path)])
    assert result.returncode == 0, (path, result.stderr)
    values = {}
    for line in result.stdout.splitlines():
        key, _, value = line.partition("=")
        values[key] = value
    return values


def required_icons():
    text = (ROOT / "crates/robin-ui-kit/src/icons.rs").read_text()
    block = text.split("REQUIRED_ICONS: &[&str] = &[", 1)[1].split("];", 1)[0]
    return set(re.findall(r'"([^"]+)"', block))


def test_pkgbuilds_parse_and_have_required_fields():
    expected_license = {
        "robin-branding": "CC-BY-SA-4.0",
    }
    for name in OWNED:
        path = PACKAGES / name / "PKGBUILD"
        assert path.is_file(), path
        syntax = run(["bash", "-n", str(path)])
        assert syntax.returncode == 0, (path, syntax.stderr)
        values = pkgbuild_vars(path)
        assert values["PKGNAME"] == name
        assert values["PKGVER"] == "0.1.0"
        assert values["LICENSE"] == expected_license.get(name, "GPL-3.0-or-later"), name
        assert values["ARCH"] == "x86_64"
        assert values["URL"] == "https://github.com/enti-i/robinos"
        assert values["DEPENDS"], name
        text = path.read_text()
        assert "_root=\"$startdir/../..\"" in text
        assert "source=()" in text and "sha256sums=()" in text


def test_desktop_package_installs_every_workspace_binary():
    path = PACKAGES / "robin-desktop/PKGBUILD"
    text = path.read_text()
    block = text.split("_bins=(", 1)[1].split(")", 1)[0]
    listed = block.split()
    assert listed == list(BINARIES), listed
    assert 'install -Dm755 "target/release/$bin" "$pkgdir/usr/bin/$bin"' in text
    assert "cargo build --release --locked" in text
    assert "python3 -m robinicons build --edition all" in text
    assert "msgfmt po/de.po" in text
    assert "/usr/share/robin/editions/" in text
    assert "/usr/share/icons" in text
    assert "/usr/share/locale/de/LC_MESSAGES/robin.mo" in text
    assert '"$startdir"/files/*.desktop' in text
    assert "robin-min robin-win robin-gin robin-base" in text
    assert "for edition in min win gin" in text


def test_desktop_entries_are_valid():
    icons = required_icons()
    entries = sorted((PACKAGES / "robin-desktop/files").glob("*.desktop"))
    assert [entry.name for entry in entries] == [
        "robin-ai.desktop",
        "robin-files.desktop",
        "robin-settings.desktop",
    ]
    for entry in entries:
        text = entry.read_text()
        assert text.startswith("# SPDX-FileCopyrightText: 2026 ro.bin contributors\n")
        assert text.endswith("\n")
        lines = dict(
            line.split("=", 1) for line in text.splitlines() if line and not line.startswith("#") and "=" in line
        )
        assert lines["Type"] == "Application"
        assert lines["Name"], entry
        assert lines["Name[de]"], entry
        assert lines["Comment"], entry
        assert lines["Comment[de]"], entry
        assert lines["Exec"] in BINARIES, (entry, lines["Exec"])
        assert lines["Icon"] in icons, (entry, lines["Icon"])
        assert lines["Terminal"] == "false"
        assert lines["Categories"].endswith(";"), entry


def test_branding_package_covers_all_edition_assets():
    text = (PACKAGES / "robin-branding/PKGBUILD").read_text()
    assert "PYTHONPATH=tools/branding python3 -m robinbranding build --edition all" in text
    for needle in (
        "usr/share/robin/branding/logos",
        "usr/share/backgrounds/robin",
        "usr/share/plymouth/themes",
        "boot/grub/themes",
        'wallpaper-$edition.png',
        'target/pkg-branding/$edition/usr/share/plymouth/themes/robin-$edition',
        'target/pkg-branding/$edition/boot/grub/themes/robin-$edition',
        "for edition in min win gin",
    ):
        assert needle in text, needle


def test_edition_packages_are_consistent():
    for edition in EDITIONS:
        path = PACKAGES / f"robin-edition-{edition}/PKGBUILD"
        text = path.read_text()
        values = pkgbuild_vars(path)
        assert f"_{'edition'}={edition}" in text
        assert re.search(rf"^_edition={edition}$", text, re.M)
        depends = set(values["DEPENDS"].split())
        for name in (
            "robin-desktop",
            "robin-branding",
            "robin-ai",
            "robin-base-config",
            "robin-calamares-config",
            "foot",
            "firefox",
        ):
            assert name in depends, (edition, name)
        assert "robin-edition" in values["PROVIDES"].split()
        assert "robin-edition" in values["CONFLICTS"].split()
        backup = set(values["BACKUP"].split())
        assert {"etc/os-release", "etc/issue", "etc/motd", "etc/lsb-release", "etc/greetd/config.toml"} <= backup
        assert "PYTHONPATH=tools/branding python3 -m robinbranding build --edition \"$_edition\"" in text
        assert 'printf \'%s\\n\' "$_edition" >"$pkgdir/etc/robin/edition"' in text
        assert 'for f in os-release issue motd lsb-release; do' in text
        greetd = text.split("config.toml\" <<'EOF'", 1)[1].split("EOF", 1)[0]
        assert 'command = "/usr/bin/robin-comp --backend drm --client /usr/bin/robin-greeter"' in greetd
        assert "robin-greeter" in greetd
        assert "initial_session" not in greetd
        assert "robin-session" not in greetd
        assert 'ln -s /usr/lib/systemd/system/greetd.service "$pkgdir/etc/systemd/system/display-manager.service"' in text


def test_owned_files_have_spdx_headers():
    edition_marker = {f"profiles/{e}/airootfs/etc/robin/edition" for e in EDITIONS}
    paths = []
    for directory in (ROOT / "build", ROOT / "profiles"):
        paths += [p for p in directory.rglob("*") if p.is_file()]
    for name in OWNED:
        paths += [p for p in (PACKAGES / name).rglob("*") if p.is_file()]
    for path in paths:
        relative = path.relative_to(ROOT).as_posix()
        if relative in edition_marker:
            continue
        if path.suffix == ".png" or "__pycache__" in relative:
            continue
        text = path.read_text(errors="replace")
        # REUSE-IgnoreStart
        assert "SPDX-FileCopyrightText: 2026 ro.bin contributors" in text, relative
        assert "SPDX-License-Identifier: GPL-3.0-or-later" in text, relative
        # REUSE-IgnoreEnd
    for edition in EDITIONS:
        marker = ROOT / "profiles" / edition / "airootfs/etc/robin/edition"
        assert marker.read_text().strip() == edition
