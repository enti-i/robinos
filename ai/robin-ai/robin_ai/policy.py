# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Policy engine: allowlisted execution, confirmation gate and audit log.

Actions that require confirmation are never executed before a matching
ConfirmAction(approved=True). Every action result is written to the audit log.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from . import config
from .tools import CONFIRM_REQUIRED, ToolCall, summarize

SHELL_TIMEOUT = 10.0

Runner = Callable[[ToolCall], tuple[bool, str]]


@dataclass
class Action:
    id: str
    request_id: str
    call: ToolCall
    input_text: str
    approved: bool = False
    done: bool = False


def audit(event: dict[str, Any]) -> None:
    path = config.audit_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    record.update(event)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def settings_file() -> Path:
    return config.config_home() / "robin" / "settings.toml"


def _write_setting(key: str, value: str) -> None:
    path = settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    found = False
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith(key + " ") or stripped.startswith(key + "="):
                lines.append(f"{key} = {json.dumps(value)}")
                found = True
            else:
                lines.append(line)
    if not found:
        lines.append(f"{key} = {json.dumps(value)}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _run(argv: list[str], timeout: float = 10.0) -> tuple[bool, str]:
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                                check=False, env=None)
    except FileNotFoundError:
        return False, f"Befehl nicht gefunden: {argv[0]}"
    except subprocess.TimeoutExpired:
        return False, f"Zeitüberschreitung nach {timeout:.0f} s"
    output = (result.stdout + result.stderr).strip()
    return result.returncode == 0, output[:2000]


def command_for(call: ToolCall) -> list[str]:
    """Map a tool call to a fixed argv. Only allowlisted programs are used."""
    a = call.arguments
    name = call.tool
    if name == "open_app":
        return ["gtk-launch", a["app"]]
    if name == "open_file":
        return ["xdg-open", a["path"]]
    if name == "search_files":
        return ["plocate", a["query"]]
    if name == "web_search_url":
        return ["xdg-open", a["url"]]
    if name == "set_volume":
        return ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{a['level'] / 100:.2f}"]
    if name == "set_brightness":
        return ["brightnessctl", "set", f"{a['level']}%"]
    if name == "toggle_wifi":
        return ["nmcli", "radio", "wifi", "on" if a["enabled"] else "off"]
    if name == "toggle_bluetooth":
        return ["rfkill", "unblock" if a["enabled"] else "block", "bluetooth"]
    if name == "snapshot_create":
        argv = ["snapper", "-c", "root", "create"]
        description = a.get("description") or ""
        if description:
            argv += ["-d", description]
        return argv
    if name == "snapshot_list":
        return ["snapper", "-c", "root", "list"]
    if name == "snapshot_rollback":
        return ["pkexec", "robin-rollback", "rollback", str(a["id"]), "--yes"]
    if name == "package_install":
        return ["pkexec", "pacman", "-S", "--noconfirm", "--", a["package"]]
    if name == "package_remove":
        return ["pkexec", "pacman", "-Rns", "--noconfirm", "--", a["package"]]
    if name == "service_control":
        return ["pkexec", "systemctl", a["action"], "--", a["service"]]
    if name == "run_shell":
        cmd = a["cmd"]
        if shutil.which("bwrap"):
            return ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
                    "--tmpfs", "/tmp", "sh", "-c", cmd]
        return ["sh", "-c", cmd]
    raise ValueError(f"no command for tool {name}")


def default_runner(call: ToolCall) -> tuple[bool, str]:
    if call.tool == "set_dark_mode":
        _write_setting("mode", "dark" if call.arguments["enabled"] else "light")
        return True, "Erscheinungsbild gespeichert. Rückgängig: Einstellungen öffnen."
    if call.tool == "set_wallpaper":
        _write_setting("wallpaper", call.arguments["path"])
        return True, "Hintergrundbild gespeichert. Rückgängig: anderes Bild wählen."
    timeout = SHELL_TIMEOUT if call.tool == "run_shell" else 60.0
    return _run(command_for(call), timeout=timeout)


@dataclass
class PolicyEngine:
    runner: Runner = default_runner
    on_proposed: Callable[[str, str, str, str, str], None] | None = None
    on_result: Callable[[str, bool, str], None] | None = None
    pending: dict[str, Action] = field(default_factory=dict)

    def propose(self, request_id: str, input_text: str, call: ToolCall) -> Action:
        action = Action(id=uuid.uuid4().hex[:12], request_id=request_id, call=call, input_text=input_text)
        if call.tool in CONFIRM_REQUIRED:
            self.pending[action.id] = action
            audit({"event": "proposed", "input": input_text, "action": action.id,
                   "tool": call.tool, "arguments": call.arguments})
            if self.on_proposed is not None:
                self.on_proposed(request_id, action.id, call.tool, summarize(call),
                                 json.dumps(call.arguments, ensure_ascii=False))
            return action
        self._execute(action)
        return action

    def confirm(self, action_id: str, approved: bool) -> bool:
        action = self.pending.pop(action_id, None)
        if action is None or action.done:
            return False
        if not approved:
            action.done = True
            audit({"event": "rejected", "input": action.input_text, "action": action.id,
                   "tool": action.call.tool, "arguments": action.call.arguments,
                   "result": "abgelehnt"})
            if self.on_result is not None:
                self.on_result(action.id, False, "Abgebrochen.")
            return True
        action.approved = True
        self._execute(action)
        return True

    def _execute(self, action: Action) -> None:
        if action.call.tool in CONFIRM_REQUIRED and not action.approved:
            raise RuntimeError("confirmation required")
        action.done = True
        ok, output = self.runner(action.call)
        audit({"event": "executed", "input": action.input_text, "action": action.id,
               "tool": action.call.tool, "arguments": action.call.arguments,
               "ok": ok, "result": output[:500]})
        if self.on_result is not None:
            self.on_result(action.id, ok, output)
