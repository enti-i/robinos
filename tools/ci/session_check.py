# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""M5 smoke test: start robin-session for every edition in a nested winit compositor.

Run inside Xvfb and a private D-Bus session, for example:
    dbus-run-session -- xvfb-run -a python3 tools/ci/session_check.py
"""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

EDITIONS = ("min", "win", "gin")
ROOT = Path(__file__).resolve().parents[2]


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def children(pid: int) -> list[int]:
    output = subprocess.run(
        ["ps", "-eo", "pid=,ppid="], capture_output=True, text=True, check=True
    ).stdout
    result = []
    for line in output.splitlines():
        parts = line.split()
        if len(parts) == 2 and int(parts[1]) == pid:
            result.append(int(parts[0]))
    return result


def wait_for(check, timeout: float, what: str):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        time.sleep(0.1)
    raise TimeoutError(what)


def check_edition(edition: str) -> None:
    env = dict(
        os.environ,
        LIBGL_ALWAYS_SOFTWARE="1",
        GSK_RENDERER="cairo",
        GTK_A11Y="none",
        ROBIN_MODE="dark",
        ROBIN_EDITIONS=str(ROOT / "editions"),
    )
    env.pop("WAYLAND_DISPLAY", None)
    with tempfile.TemporaryDirectory() as runtime:
        env["XDG_RUNTIME_DIR"] = runtime
        env["XDG_CONFIG_HOME"] = str(Path(runtime) / "config")
        env["XDG_STATE_HOME"] = str(Path(runtime) / "state")
        session = subprocess.Popen(
            ["target/debug/robin-session", edition],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        try:
            wait_for(
                lambda: Path(runtime, "robin-comp.sock").is_socket(),
                15,
                f"{edition}: compositor socket",
            )
            plan = json.loads(
                subprocess.run(
                    ["target/debug/robin-session", edition, "--plan"],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout
            )
            expected = [entry["program"] for entry in plan["components"]]
            assert "robin-panel" in expected, plan

            def all_running():
                pids = children(session.pid)
                names = set()
                for pid in pids:
                    cmd = Path(f"/proc/{pid}/comm")
                    if cmd.exists():
                        names.add(cmd.read_text().strip())
                return names

            names = wait_for(
                lambda: (lambda found: found if set(expected) <= found else None)(
                    all_running()
                ),
                15,
                f"{edition}: session components {expected}",
            )
            assert "robin-comp" in names, names
            if session.poll() is not None:
                out, err = session.communicate()
                raise RuntimeError(f"session exited early: {out} {err}")
            time.sleep(1.5)
            for name in expected:
                if name not in all_running():
                    raise RuntimeError(f"{name} stopped during the {edition} session")
            print(f"ro.{edition}: compositor and {', '.join(expected)} running")
        finally:
            try:
                os.killpg(session.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                session.wait(timeout=8)
            except subprocess.TimeoutExpired:
                os.killpg(session.pid, signal.SIGKILL)
                session.wait(timeout=5)
            deadline = time.monotonic() + 8
            remaining = children(session.pid)
            while remaining and time.monotonic() < deadline:
                time.sleep(0.2)
                remaining = [pid for pid in remaining if alive(pid)]
            if remaining:
                for pid in remaining:
                    try:
                        os.kill(pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
                raise RuntimeError(f"{edition}: components left running after session end")


if __name__ == "__main__":
    for edition in EDITIONS:
        check_edition(edition)
    print("session check OK")
    sys.exit(0)
