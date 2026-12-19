# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks for the M7 deliverables: snapshot CLI, post-install script and Calamares configuration."""
import os
import re
import shutil
import stat
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "packages" / "robin-base-config"
CALAMARES = ROOT / "packages" / "robin-calamares-config"
POSTINSTALL = BASE / "files" / "postinstall.sh"
ROLLBACK = BASE / "files" / "robin-rollback"
INSTALL_DOC = ROOT / "docs" / "INSTALL.md"

FORBIDDEN = re.compile(
    "enti" + "14"
    + r"|\b("
    + "|".join(
        [
            "ap" + "ple",
            "mac" + "os",
            "fin" + "der",
            "micro" + "soft",
            "(?<!list-)win" + "dows",
            "goo" + "gle",
            "chrome" + "os",
            "andro" + "id",
            "flu" + "ent",
        ]
    )
    + r")\b",
    re.IGNORECASE,
)

SNAPPER = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$FAKE_LOG"
case "$*" in
  "-c root list")
    cat <<'OUT'
 # | Type   | Pre # | Date                          | User | Cleanup | Description                | Userdata
---+--------+-------+-------------------------------+------+---------+----------------------------+---------
 0 | single |       |                               | root |         | current                    |
 1 | single |       | Sat 19 Dec 2026 10:00:00 +0000 | root | number  | Fresh install              |
 10 | single |      | Mon 21 Dec 2026 10:00:00 +0000 | root | number  | Vor Update                 |
 2 | single |       | Sun 20 Dec 2026 10:00:00 +0000 | root | number  | Nach Update                |
OUT
    ;;
  "-c root rollback "*) exit "${FAKE_ROLLBACK_EXIT:-0}" ;;
  "-c root create "*) exit "${FAKE_CREATE_EXIT:-0}" ;;
  *) exit 0 ;;
esac
"""

POST_TOOLS = {
    "systemctl": 'printf "systemctl %s\\n" "$*" >> "$FAKE_LOG"\n',
    "snapper": 'printf "snapper %s\\n" "$*" >> "$FAKE_LOG"\nexit "${FAKE_SNAPPER_EXIT:-0}"\n',
    "grub-mkconfig": 'printf "grub-mkconfig %s\\n" "$*" >> "$FAKE_LOG"\n',
    "plymouth-set-default-theme": 'printf "plymouth-set-default-theme %s\\n" "$*" >> "$FAKE_LOG"\n',
    "mkinitcpio": 'printf "mkinitcpio %s\\n" "$*" >> "$FAKE_LOG"\n',
    "userdel": 'printf "userdel %s\\n" "$*" >> "$FAKE_LOG"\n',
}


def make_exe(path, text):
    path.write_text("#!/usr/bin/env bash\nset -euo pipefail\n" + text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def run_rollback(tmp_path, *args, stdin="", extra=None):
    fakebin = tmp_path / "bin"
    fakebin.mkdir(exist_ok=True)
    make_exe(fakebin / "snapper", SNAPPER)
    log = tmp_path / "snapper.log"
    if log.exists():
        log.unlink()
    env = dict(os.environ, PATH=f"{fakebin}:{os.environ['PATH']}", FAKE_LOG=str(log))
    if extra:
        env.update(extra)
    proc = subprocess.run(
        [str(ROLLBACK), *args], input=stdin, capture_output=True, text=True, env=env
    )
    calls = log.read_text().splitlines() if log.exists() else []
    return proc, calls


def setup_target(tmp_path, edition="win"):
    root = tmp_path / "target"
    for rel in [
        "etc/sudoers.d/10-robin-live",
        "etc/xdg/autostart/robin-installer.desktop",
        "usr/share/applications/robin-installer.desktop",
    ]:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("live\n")
    (root / "etc/robin").mkdir(parents=True, exist_ok=True)
    (root / "etc/robin/edition").write_text(edition + "\n")
    (root / "etc/passwd").write_text(
        "root:x:0:0::/root:/bin/bash\n"
        "live:x:1000:1000::/home/live:/bin/bash\n"
        "anna:x:1001:1001::/home/anna:/bin/bash\n"
    )
    for name in ["group", "shadow", "gshadow"]:
        (root / f"etc/{name}").write_text("root:!::\nlive:!::\nanna:!::\n")
    template = root / "usr/lib/robin/snapper.conf"
    template.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BASE / "files" / "snapper.conf", template)
    fakebin = tmp_path / "bin"
    fakebin.mkdir(exist_ok=True)
    for name, body in POST_TOOLS.items():
        make_exe(fakebin / name, body)
    return root, fakebin


def run_postinstall(tmp_path, root, fakebin, *args, extra=None):
    log = tmp_path / "post.log"
    if log.exists():
        log.unlink()
    env = dict(
        os.environ,
        ROBIN_ROOT=str(root),
        PATH=f"{fakebin}:{os.environ['PATH']}",
        FAKE_LOG=str(log),
    )
    if extra:
        env.update(extra)
    proc = subprocess.run(
        ["bash", str(POSTINSTALL), *args], capture_output=True, text=True, env=env
    )
    calls = log.read_text().splitlines() if log.exists() else []
    return proc, calls


def source_pkgbuild(path):
    script = 'source "$1"; printf "%s\\n" "$pkgname" "${license[*]}" "${depends[*]}"'
    result = subprocess.run(
        ["bash", "-c", script, "bash", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    lines = result.stdout.splitlines()
    return lines[0], lines[1].split(), lines[2].split()


def test_scripts_have_valid_syntax():
    for script in [POSTINSTALL, ROLLBACK]:
        result = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert script.read_text().splitlines()[0] == "#!/usr/bin/env bash"


def test_rollback_list_prints_sorted_tab_separated_rows(tmp_path):
    proc, calls = run_rollback(tmp_path, "list")
    assert proc.returncode == 0, proc.stderr
    rows = proc.stdout.splitlines()
    assert rows == [
        "1\tSat 19 Dec 2026 10:00:00 +0000\tsingle\tFresh install",
        "2\tSun 20 Dec 2026 10:00:00 +0000\tsingle\tNach Update",
        "10\tMon 21 Dec 2026 10:00:00 +0000\tsingle\tVor Update",
    ]
    assert all(len(row.split("\t")) == 4 for row in rows)
    assert calls == ["-c root list"]


def test_rollback_with_yes_calls_snapper_and_prints_reboot_hint(tmp_path):
    proc, calls = run_rollback(tmp_path, "rollback", "2", "--yes")
    assert proc.returncode == 0, proc.stderr
    assert "-c root rollback 2" in calls
    assert "Snapshot 2" in proc.stdout
    assert "Nach Update" in proc.stdout
    assert "Neustart" in proc.stdout


def test_rollback_asks_for_confirmation(tmp_path):
    accepted, calls = run_rollback(tmp_path, "rollback", "1", stdin="j\n")
    assert accepted.returncode == 0, accepted.stderr
    assert "-c root rollback 1" in calls
    rejected, calls = run_rollback(tmp_path, "rollback", "1", stdin="n\n")
    assert rejected.returncode == 1
    assert "-c root rollback 1" not in calls
    assert "Abgebrochen" in rejected.stdout


def test_rollback_refuses_non_interactive_without_yes(tmp_path):
    proc, calls = run_rollback(tmp_path, "rollback", "1", stdin="")
    assert proc.returncode == 2
    assert "Keine interaktive Eingabe" in proc.stderr
    assert not any("rollback" in call for call in calls)


def test_rollback_rejects_bad_ids_and_reports_failure(tmp_path):
    proc, calls = run_rollback(tmp_path, "rollback", "99", "--yes")
    assert proc.returncode == 1
    assert "existiert nicht" in proc.stderr
    assert not any("rollback" in call for call in calls)
    proc, _ = run_rollback(tmp_path, "rollback", "abc", "--yes")
    assert proc.returncode == 2
    proc, calls = run_rollback(
        tmp_path, "rollback", "1", "--yes", extra={"FAKE_ROLLBACK_EXIT": "1"}
    )
    assert proc.returncode == 1
    assert "fehlgeschlagen" in proc.stderr
    assert "-c root rollback 1" in calls


def test_rollback_usage(tmp_path):
    for args in [("--help",), ("-h",)]:
        proc, _ = run_rollback(tmp_path, *args)
        assert proc.returncode == 0
        assert "Verwendung" in proc.stdout
    for args in [(), ("unknown",), ("rollback",), ("list", "extra")]:
        proc, _ = run_rollback(tmp_path, *args)
        assert proc.returncode == 2, args


def test_postinstall_configures_installed_system(tmp_path):
    root, fakebin = setup_target(tmp_path, edition="win")
    proc, calls = run_postinstall(tmp_path, root, fakebin)
    assert proc.returncode == 0, proc.stdout + proc.stderr

    for rel in [
        "etc/sudoers.d/10-robin-live",
        "etc/xdg/autostart/robin-installer.desktop",
        "usr/share/applications/robin-installer.desktop",
    ]:
        assert not (root / rel).exists(), rel
    for name in ["passwd", "group", "shadow", "gshadow"]:
        entries = (root / f"etc/{name}").read_text().splitlines()
        assert not any(line.startswith("live:") for line in entries), name
        assert any(line.startswith("anna:") for line in entries), name

    assert (root / "etc/robin/edition").read_text().strip() == "win"
    greetd = tomllib.loads((root / "etc/greetd/config.toml").read_text())
    assert "initial_session" not in greetd
    assert greetd["terminal"]["vt"] == 1
    assert (
        greetd["default_session"]["command"]
        == "/usr/bin/robin-comp --backend drm --client /usr/bin/robin-greeter"
    )
    assert greetd["default_session"]["user"] == "greeter"

    limits = {
        "NUMBER_LIMIT": "10",
        "TIMELINE_LIMIT_HOURLY": "5",
        "TIMELINE_LIMIT_DAILY": "7",
        "TIMELINE_LIMIT_WEEKLY": "2",
        "TIMELINE_LIMIT_MONTHLY": "1",
        "TIMELINE_LIMIT_YEARLY": "0",
    }
    for name, subvolume in [("root", "/"), ("home", "/home")]:
        config = (root / f"etc/snapper/configs/{name}").read_text()
        assert f'SUBVOLUME="{subvolume}"' in config
        for key, value in limits.items():
            assert f'{key}="{value}"' in config, (name, key)
        assert "@SUBVOLUME@" not in config
    assert (root / "etc/conf.d/snapper").read_text().strip() == 'SNAPPER_CONFIGS="root home"'

    units = [call.split()[2] for call in calls if call.startswith("systemctl enable ")]
    assert units == [
        "snapper-timeline.timer",
        "snapper-cleanup.timer",
        "grub-btrfsd.service",
        "ollama.service",
        "NetworkManager.service",
        "firewalld.service",
        "bluetooth.service",
    ]
    assert "plymouth-set-default-theme robin" in calls
    assert "mkinitcpio -P" in calls
    assert f"grub-mkconfig -o {root}/boot/grub/grub.cfg" in calls
    assert "snapper -c root create -d Fresh install" in calls


def test_postinstall_accepts_edition_argument_and_rejects_unknown(tmp_path):
    root, fakebin = setup_target(tmp_path, edition="win")
    proc, calls = run_postinstall(tmp_path, root, fakebin, "gin")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (root / "etc/robin/edition").read_text().strip() == "gin"
    assert "snapper -c root create -d Fresh install" in calls

    root, fakebin = setup_target(tmp_path / "second", edition="win")
    proc, calls = run_postinstall(tmp_path / "second", root, fakebin, "foo")
    assert proc.returncode != 0
    assert "edition must be min, win or gin" in proc.stderr
    assert not any("create" in call for call in calls)


def test_postinstall_fails_when_first_snapshot_fails(tmp_path):
    root, fakebin = setup_target(tmp_path)
    proc, _ = run_postinstall(tmp_path, root, fakebin, extra={"FAKE_SNAPPER_EXIT": "1"})
    assert proc.returncode != 0


def test_calamares_instances_and_sequence():
    text = (CALAMARES / "etc/calamares/settings.conf").read_text()
    instances = re.findall(r"^- id: (\S+)\n  module: (\S+)\n  config: (\S+)$", text, re.M)
    ids = [item[0] for item in instances]
    assert len(instances) == len(set(ids))
    assert ids[0] == "welcome" and ids[-1] == "finished"
    for _, _, config in instances:
        assert (CALAMARES / "etc/calamares" / config).is_file(), config
    assert (
        "shellprocess-robin-postinstall",
        "shellprocess",
        "shellprocess-robin-postinstall.conf",
    ) in instances

    show_block = text.split("sequence:", 1)[1].split("- show:", 1)[1].split("- exec:", 1)[0]
    exec_block = text.split("- exec:", 1)[1].split("branding:", 1)[0]
    show = re.findall(r"^\s+- (\S+)$", show_block, re.M)
    execute = re.findall(r"^\s+- (\S+)$", exec_block, re.M)
    assert show == ["welcome", "locale", "keyboard", "partition", "users", "summary"]
    assert execute == [
        "partition",
        "mount",
        "unpackfs",
        "users",
        "bootloader",
        "shellprocess-robin-postinstall",
        "finished",
    ]
    assert set(show + execute) == set(ids)
    assert re.search(r"^branding:\s*robin\s*$", text, re.M)


def test_calamares_mount_and_unpack_configuration():
    mount = (CALAMARES / "etc/calamares/mount.conf").read_text()
    pairs = re.findall(r'- subvolume: "([^"]+)"\n\s+mountPoint: "([^"]+)"', mount)
    assert pairs == [
        ("@", "/"),
        ("@home", "/home"),
        ("@var_log", "/var/log"),
        ("@var_cache", "/var/cache"),
        ("@snapshots", "/.snapshots"),
    ]
    assert (
        'btrfsMountOptions: "noatime,compress=zstd:1,space_cache=v2,discard=async"' in mount
    )
    unpack = (CALAMARES / "etc/calamares/unpackfs.conf").read_text()
    assert 'source: "/run/archiso/bootmnt/arch/x86_64/airootfs.sfs"' in unpack
    assert 'sourcefs: "squashfs"' in unpack


def test_calamares_partition_bootloader_users_and_postinstall_hook():
    partition = (CALAMARES / "etc/calamares/partition.conf").read_text()
    assert 'defaultFileSystemType: "btrfs"' in partition
    for fs in ["btrfs", "ext4", "xfs"]:
        assert f'"{fs}"' in partition
    assert "swapFileSize" in partition
    assert "enableLuksAutomatedPartitioning: true" in partition
    assert "luksGeneration: luks2" in partition
    assert "  - file\n" in partition

    bootloader = (CALAMARES / "etc/calamares/bootloader.conf").read_text()
    assert 'efiBootLoader: "grub"' in bootloader
    assert 'kernel: "/vmlinuz-linux"' in bootloader
    assert "installEFIFallback: true" in bootloader

    users = (CALAMARES / "etc/calamares/users.conf").read_text()
    assert "sudoersGroup: wheel" in users
    assert "autologin: false" in users

    shell = (CALAMARES / "etc/calamares/shellprocess-robin-postinstall.conf").read_text()
    assert "dontChroot: false" in shell
    assert 'command: "/usr/lib/robin/postinstall.sh"' in shell
    timeout = re.search(r"^timeout: (\d+)$", shell, re.M)
    assert timeout and int(timeout.group(1)) >= 300


def test_calamares_branding_matches_edition_tokens():
    brandings = {
        "robin": ROOT / "editions/min/theme.toml",
        "robin-min": ROOT / "editions/min/theme.toml",
        "robin-win": ROOT / "editions/win/theme.toml",
        "robin-gin": ROOT / "editions/gin/theme.toml",
    }
    for brand, theme_path in brandings.items():
        directory = CALAMARES / "etc/calamares/branding" / brand
        desc = (directory / "branding.desc").read_text()
        qml = (directory / "show.qml").read_text()
        tokens = tomllib.loads(theme_path.read_text())["dark"]
        assert f"componentName: {brand}" in desc
        assert 'bootloaderEntryName: "ro.bin"' in desc
        assert "https://github.com/enti-i/robinos" in desc
        assert re.search(rf'sidebarBackground:\s*"{re.escape(tokens["surface"])}"', desc)
        assert re.search(rf'sidebarTextHighlight:\s*"{re.escape(tokens["accent"])}"', desc)
        assert re.search(rf'sidebarText:\s*"{re.escape(tokens["text"])}"', desc)
        assert re.search(rf'sidebarTextSelect:\s*"{re.escape(tokens["on_accent"])}"', desc)
        assert 'slideshow:               "show.qml"' in desc
        assert re.search(r"^slideshowAPI:\s*1\s*$", desc, re.M)
        assert all(
            key in desc
            for key in ["productName:", "shortProductName:", "version:", "versionedName:"]
        )

        lines = qml.splitlines()
        assert lines[0].startswith("// SPDX-FileCopyrightText: 2026 ro.bin contributors")
        assert lines[1].startswith("// SPDX-License-Identifier: GPL-3.0-or-later")
        assert "import QtQuick 2.0" in qml
        assert "import calamares.slideshow 1.0" in qml
        assert "Presentation {" in qml and "Slide {" in qml and "Timer {" in qml
        assert "presentation.goToCurrentSlide" not in qml
        assert "presentation.goToNextSlide()" in qml
        assert "qsTr(" in qml
        assert "source:" not in qml
        assert ".png" not in qml and ".svg" not in qml
        assert qml.count("{") == qml.count("}"), brand
        assert qml.count("(") == qml.count(")"), brand


def test_pkgbuilds_are_complete():
    name, licenses, depends = source_pkgbuild(BASE / "PKGBUILD")
    assert name == "robin-base-config"
    assert licenses == ["GPL-3.0-or-later"]
    for dependency in ["bash", "snapper", "systemd", "grub"]:
        assert dependency in depends
    base_text = (BASE / "PKGBUILD").read_text()
    for target in [
        "/usr/lib/robin/postinstall.sh",
        "/usr/bin/robin-rollback",
        "/etc/pam.d/robin-lock",
        "/usr/lib/systemd/user/robin-session.target",
        "/etc/snapper/config-templates/robin",
        "/usr/lib/robin/snapper.conf",
        "/usr/share/applications/robin-installer.desktop",
    ]:
        assert target in base_text, target

    name, licenses, depends = source_pkgbuild(CALAMARES / "PKGBUILD")
    assert name == "robin-calamares-config"
    assert licenses == ["GPL-3.0-or-later"]
    assert "calamares" in depends and "robin-base-config" in depends
    calamares_text = (CALAMARES / "PKGBUILD").read_text()
    for module in [
        "welcome",
        "locale",
        "keyboard",
        "partition",
        "mount",
        "unpackfs",
        "bootloader",
        "users",
        "summary",
        "finished",
        "shellprocess-robin-postinstall",
    ]:
        assert f'"{module}"' in calamares_text or module in calamares_text
    for brand in ["robin", "robin-min", "robin-win", "robin-gin"]:
        assert (CALAMARES / "etc/calamares/branding" / brand / "branding.desc").is_file()

    for package in [BASE, CALAMARES]:
        text = (package / "PKGBUILD").read_text()
        result = subprocess.run(["bash", "-n", str(package / "PKGBUILD")])
        assert result.returncode == 0
        for match in re.findall(r"\$startdir/([A-Za-z0-9_./-]+)", text):
            assert (package / match).exists(), (package.name, match)


def test_static_units_and_desktop_files():
    pam = (BASE / "files/robin-lock.pam").read_text()
    assert "auth include system-auth" in pam
    assert "account include system-auth" in pam
    target = (BASE / "files/robin-session.target").read_text()
    assert "[Unit]" in target and "Wants=robin-ai.service" in target
    assert "WantedBy=graphical-session.target" in target
    desktop = (BASE / "files/robin-installer.desktop").read_text()
    assert "[Desktop Entry]" in desktop
    assert "Exec=pkexec calamares" in desktop
    assert "Icon=robin-installer" in desktop
    assert "Name[de]=" in desktop
    assert "Type=Application" in desktop


def test_no_forbidden_terms_in_package_files():
    paths = [p for package in [BASE, CALAMARES] for p in package.rglob("*") if p.is_file()]
    paths += [Path(__file__), INSTALL_DOC]
    for path in paths:
        if not path.exists():
            continue
        text = path.read_text(errors="replace")
        match = FORBIDDEN.search(text)
        assert match is None, (path, match.group(0) if match else None)
