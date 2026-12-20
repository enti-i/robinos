# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks for the archiso build scripts and profiles (M6)."""
import os
import re
import stat
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"
PROFILES = ROOT / "profiles"
EDITIONS = ("min", "win", "gin")


def run(cmd, **kwargs):
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, **kwargs)


def source_merge(script):
    return run(["bash", "-c", f'source "{BUILD}/lib/merge.sh"; {script}'])


def render_profiledef(edition, tmp_path, version="0.1.0"):
    out = tmp_path / "profiledef.sh"
    result = source_merge(
        f'render_template "{PROFILES}/base/profiledef.sh.in" "{out}" '
        f"EDITION={edition} EDITION_LABEL={edition.upper()} VERSION={version} LABEL_VERSION={version.replace('.', '_')}"
    )
    assert result.returncode == 0, result.stderr
    return out


def test_shell_scripts_parse():
    scripts = list(BUILD.glob("*.sh")) + list((BUILD / "lib").glob("*.sh"))
    scripts += [ROOT / "profiles/base/airootfs/usr/lib/robin/boot-smoke.sh"]
    for script in scripts:
        result = run(["bash", "-n", str(script)])
        assert result.returncode == 0, (script, result.stderr)


def test_merge_packages_dedupes_sorts_and_skips_comments(tmp_path):
    base = tmp_path / "base.list"
    edition = tmp_path / "edition.list"
    out = tmp_path / "merged.list"
    base.write_text("# comment\nbase\nlinux\n  linux-firmware  \n\nsnapper\n")
    edition.write_text("robin-edition-min\nlinux\n# tail\n")
    result = source_merge(f'merge_packages "{base}" "{edition}" "{out}"')
    assert result.returncode == 0, result.stderr
    assert out.read_text().splitlines() == [
        "base",
        "linux",
        "linux-firmware",
        "robin-edition-min",
        "snapper",
    ]
    missing = source_merge(f'merge_packages "{base}" "{tmp_path}/nope" "{out}"')
    assert missing.returncode != 0
    assert "missing package list" in missing.stderr


def test_profiledef_renders_valid_shell_and_label(tmp_path):
    for edition in EDITIONS:
        out = render_profiledef(edition, tmp_path)
        text = out.read_text()
        assert f'iso_name="robin-{edition}"' in text
        assert "robin-@EDITION@" not in text and "@VERSION@" not in text
        assert "@EDITION_LABEL@" not in text and "@LABEL_VERSION@" not in text
        assert "https://github.com/enti-i/robinos" in text
        assert "bootmodes=('bios.syslinux' 'uefi.grub')" in text
        assert 'airootfs_image_type="squashfs"' in text
        assert run(["bash", "-n", str(out)]).returncode == 0
        label = re.search(r'^iso_label="([^"]+)"$', text, re.M).group(1)
        assert re.fullmatch(r"[A-Z0-9_]+", label), label
        assert len(label) <= 32
        assert label == f"ROBIN_{edition.upper()}_0_1_0"
        for path in re.findall(r'\["([^"]+)"\]="\d+:\d+:\d+"', text):
            source = PROFILES / "base/airootfs" / path.lstrip("/")
            assert source.is_file() or Path(str(source) + ".in").is_file(), path


def test_pacman_conf_rendering_with_and_without_local_repo(tmp_path):
    template = PROFILES / "base/pacman.conf"
    with_repo = tmp_path / "with.conf"
    result = source_merge(f'render_pacman_conf "{template}" "{with_repo}" /srv/repo')
    assert result.returncode == 0, result.stderr
    text = with_repo.read_text()
    assert "[robin-local]" in text
    assert "Server = file:///srv/repo" in text
    assert "@LOCALREPO@" not in text
    assert "[core]" in text and "[extra]" in text
    without = tmp_path / "without.conf"
    result = source_merge(f'render_pacman_conf "{template}" "{without}"')
    assert result.returncode == 0, result.stderr
    text = without.read_text()
    assert "[robin-local]" not in text
    assert "file://" not in text
    assert "@LOCALREPO@" not in text
    assert "[core]" in text and "[extra]" in text and "[options]" in text


def test_enable_units_creates_wants_symlinks(tmp_path):
    root = tmp_path / "airootfs"
    units = ["greetd.service", "NetworkManager.service"]
    for unit in units:
        unit_file = root / "etc/systemd/system" / unit
        unit_file.parent.mkdir(parents=True, exist_ok=True)
        unit_file.write_text("[Unit]\n")
    script = f'source "{BUILD}/lib/units.sh"; enable_units "{root}" {" ".join(units)}'
    result = run(["bash", "-c", script])
    assert result.returncode == 0, result.stderr
    wants = root / "etc/systemd/system/multi-user.target.wants"
    for unit in units:
        link = wants / unit
        assert link.is_symlink()
        assert os.readlink(link) == f"/etc/systemd/system/{unit}"
    missing = run(["bash", "-c", f'source "{BUILD}/lib/units.sh"; enable_units "{root}" missing.service'])
    assert missing.returncode != 0
    assert "missing" in missing.stderr


def test_enable_package_units_links_usr_lib(tmp_path):
    root = tmp_path / "airootfs"
    script = (
        f'source "{BUILD}/lib/units.sh"; '
        f'enable_package_units "{root}" greetd.service NetworkManager.service'
    )
    result = run(["bash", "-c", script])
    assert result.returncode == 0, result.stderr
    wants = root / "etc/systemd/system/multi-user.target.wants"
    for unit in ("greetd.service", "NetworkManager.service"):
        link = wants / unit
        assert link.is_symlink()
        assert os.readlink(link) == f"/usr/lib/systemd/system/{unit}"
    bad = run(["bash", "-c", f'source "{BUILD}/lib/units.sh"; enable_package_units "{root}" not-a-unit'])
    assert bad.returncode != 0
    assert "not-a-unit" in bad.stderr


def test_profile_layout_and_package_lists(tmp_path):
    base_list = PROFILES / "base/packages.base.x86_64"
    assert base_list.is_file()
    base_text = base_list.read_text()
    for name in [
        "base",
        "linux",
        "linux-firmware",
        "mkinitcpio",
        "mkinitcpio-archiso",
        "archiso",
        "syslinux",
        "btrfs-progs",
        "snapper",
        "snap-pac",
        "grub",
        "grub-btrfs",
        "greetd",
        "plymouth",
        "ollama",
        "gtk4",
        "gtk4-layer-shell",
        "inter-font",
        "ttf-jetbrains-mono",
        "foot",
        "firefox",
        "calamares",
        "robin-desktop",
        "robin-branding",
        "robin-ai",
        "robin-base-config",
        "robin-calamares-config",
    ]:
        assert name in base_text.splitlines(), name
    entries = [line.strip() for line in base_text.splitlines() if line.strip() and not line.startswith("#")]
    assert len(entries) == len(set(entries)), "duplicate entries in packages.base.x86_64"
    for banned in ("gnome", "gnome-shell", "plasma", "plasma-desktop", "kde-applications", "budgie"):
        assert banned not in entries
    for edition in EDITIONS:
        merged = tmp_path / f"{edition}.list"
        result = source_merge(
            f'merge_packages "{base_list}" "{PROFILES}/{edition}/packages.edition.x86_64" "{merged}"'
        )
        assert result.returncode == 0, result.stderr
        lines = merged.read_text().splitlines()
        assert lines == sorted(set(lines))
        assert lines.count(f"robin-edition-{edition}") == 1
        assert [line for line in lines if line.startswith("robin-edition")] == [f"robin-edition-{edition}"]
        edition_file = PROFILES / edition / "airootfs/etc/robin/edition"
        assert edition_file.read_text().strip() == edition
        assert f"robin-edition-{edition}" in (PROFILES / edition / "packages.edition.x86_64").read_text()


def test_live_profile_configuration():
    greetd = (PROFILES / "base/airootfs/etc/greetd/config.toml.in").read_text()
    assert 'command = "/usr/bin/systemd-cat -t robin-session /usr/bin/robin-session @EDITION@"' in greetd
    assert (
        'command = "/usr/bin/systemd-cat -t robin-greeter /usr/bin/robin-comp --backend drm --client /usr/bin/robin-greeter"'
        in greetd
    )
    assert 'user = "live"' in greetd
    sudoers = (PROFILES / "base/airootfs/etc/sudoers.d/10-robin-live").read_text()
    assert "live ALL=(ALL) NOPASSWD: ALL" in sudoers
    autostart = (PROFILES / "base/airootfs/etc/xdg/autostart/robin-installer.desktop").read_text()
    for line in ("Type=Application", "Exec=pkexec calamares", "Icon=robin-installer", "Name[de]=ro.bin installieren"):
        assert line in autostart.splitlines(), line
    unit = (PROFILES / "base/airootfs/etc/systemd/system/robin-boot-smoke.service").read_text()
    for line in ("After=greetd.service", "ExecStart=/usr/lib/robin/boot-smoke.sh", "WantedBy=multi-user.target"):
        assert line in unit.splitlines(), line
    sysusers = (PROFILES / "base/airootfs/usr/lib/sysusers.d/robin-live.conf").read_text()
    assert "u live -" in sysusers and "m live video" in sysusers
    tmpfiles = (PROFILES / "base/airootfs/usr/lib/tmpfiles.d/robin-live.conf").read_text()
    assert "d /home/live 0700 live live -" in tmpfiles


def fake_pgrep(directory, exit_code):
    directory.mkdir(parents=True, exist_ok=True)
    script = directory / "pgrep"
    script.write_text(f"#!/bin/sh\nexit {exit_code}\n")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    return directory


def test_boot_smoke_writes_marker_and_times_out(tmp_path):
    script = PROFILES / "base/airootfs/usr/lib/robin/boot-smoke.sh"
    tty = tmp_path / "ttyS0"
    fake = fake_pgrep(tmp_path / "ok-bin", 0)
    env = dict(os.environ, PATH=f"{fake}:/usr/bin:/bin", ROBIN_SMOKE_TTY=str(tty), ROBIN_SMOKE_TIMEOUT="5")
    result = run(["bash", str(script), "gin"], env=env)
    assert result.returncode == 0, result.stderr
    assert tty.read_text().strip() == "ROBIN-BOOT-OK gin"

    tty.unlink()
    missing = fake_pgrep(tmp_path / "missing-bin", 1)
    env = dict(os.environ, PATH=f"{missing}:/usr/bin:/bin", ROBIN_SMOKE_TTY=str(tty), ROBIN_SMOKE_TIMEOUT="1")
    started = time.monotonic()
    result = run(["bash", str(script), "min"], env=env)
    assert result.returncode != 0
    assert "did not start" in result.stderr
    assert not tty.exists()
    assert time.monotonic() - started < 8


def test_build_script_cli_and_guards():
    text = (BUILD / "build.sh").read_text()
    assert text.startswith("#!/usr/bin/env bash\n")
    assert "set -euo pipefail" in text
    assert "trap cleanup EXIT" in text
    help_result = run(["bash", str(BUILD / "build.sh"), "--help"])
    assert help_result.returncode == 0
    for flag in ("--edition min|win|gin|all", "--out", "--no-localrepo", "--keep-work", "--version X.Y.Z"):
        assert flag in help_result.stdout, flag
    bad = run(["bash", str(BUILD / "build.sh"), "--edition", "bogus"])
    assert bad.returncode != 0 and "edition must be" in bad.stderr
    bad = run(["bash", str(BUILD / "build.sh"), "--version", "v1"])
    assert bad.returncode != 0 and "version must look" in bad.stderr
    bad = run(["bash", str(BUILD / "build.sh"), "--nope"])
    assert bad.returncode != 0 and "unknown option" in bad.stderr
    if os.geteuid() != 0:
        root = run(["bash", str(BUILD / "build.sh"), "--edition", "min"])
        assert root.returncode != 0
        assert "root" in root.stderr


def test_localrepo_script_contract():
    text = (BUILD / "lib/localrepo.sh").read_text()
    for needle in ("build_localrepo", "makepkg", "repo-add", "robin-local.db.tar.zst", "SUDO_USER", "PKGBUILD"):
        assert needle in text, needle


def test_qemu_test_script_contract():
    script = BUILD / "qemu-test.sh"
    assert run(["bash", "-n", str(script)]).returncode == 0
    text = script.read_text()
    for needle in (
        "ROBIN-BOOT-OK",
        "--timeout",
        "ROBIN_QEMU_TIMEOUT",
        "-enable-kvm",
        "/dev/kvm",
        "OVMF_CODE",
        "-serial",
        "qemu-system-x86_64",
        "bios",
        "uefi",
    ):
        assert needle in text, needle
    empty = run(["bash", str(script)])
    assert empty.returncode == 2
    assert "Usage:" in empty.stderr
    missing = run(["bash", str(script), str(BUILD / "nope.iso"), "min"])
    assert missing.returncode != 0 and "ISO not found" in missing.stderr
    bad = run(["bash", str(script), str(BUILD / "nope.iso"), "other"])
    assert bad.returncode != 0


def test_dockerfile_is_complete():
    text = (BUILD / "Dockerfile").read_text()
    assert text.startswith("# SPDX-FileCopyrightText: 2026 ro.bin contributors\n")
    assert "FROM archlinux:latest" in text
    for package in ("archiso", "base-devel", "rsync", "gettext", "git", "rust", "python"):
        assert re.search(rf"^\s+{re.escape(package)}\s*\\?$", text, re.M), package
    assert 'ENTRYPOINT ["/bin/bash", "/src/build/build.sh"]' in text


def test_iso_docs_exist_bilingually():
    doc = ROOT / "docs/ISO.md"
    assert doc.is_file()
    text = doc.read_text()
    assert "## Deutsch" in text and "## English" in text
    for needle in ("build/build.sh", "--no-localrepo", "build/qemu-test.sh", "ROBIN-BOOT-OK"):
        assert needle in text, needle
