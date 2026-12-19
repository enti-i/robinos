# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tool allowlist, argument validation and tool-call parsing.

The model never gets a free shell. It can only request tools from this
allowlist, and every call is validated against a small argument schema.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

CANDIDATE_MODELS = ("qwen2.5:1.5b", "qwen2.5:3b", "qwen2.5:7b")

NAME_RE = re.compile(r"^[A-Za-z0-9@._+][A-Za-z0-9@._+-]*$")


class ToolError(ValueError):
    """Raised for unknown tools or invalid arguments."""


@dataclass(frozen=True)
class Tool:
    name: str
    confirm: bool
    description: str


@dataclass(frozen=True)
class ToolCall:
    tool: str
    arguments: dict[str, Any]


TOOLS: dict[str, Tool] = {
    "open_app": Tool("open_app", False, "Open an installed application by desktop id."),
    "open_file": Tool("open_file", False, "Open a file with the default application."),
    "search_files": Tool("search_files", False, "Search local file names."),
    "web_search_url": Tool("web_search_url", False, "Open a web search URL in the browser."),
    "set_volume": Tool("set_volume", False, "Set the output volume in percent."),
    "set_brightness": Tool("set_brightness", False, "Set the display brightness in percent."),
    "toggle_wifi": Tool("toggle_wifi", False, "Switch Wi-Fi on or off."),
    "toggle_bluetooth": Tool("toggle_bluetooth", False, "Switch Bluetooth on or off."),
    "set_dark_mode": Tool("set_dark_mode", False, "Switch the appearance between dark and light."),
    "set_wallpaper": Tool("set_wallpaper", False, "Set the wallpaper path."),
    "snapshot_create": Tool("snapshot_create", False, "Create a system snapshot with Snapper."),
    "snapshot_list": Tool("snapshot_list", False, "List system snapshots."),
    "snapshot_rollback": Tool("snapshot_rollback", True, "Roll back the system to a snapshot."),
    "package_install": Tool("package_install", True, "Install a package with pacman."),
    "package_remove": Tool("package_remove", True, "Remove a package with pacman."),
    "service_control": Tool("service_control", True, "Start, stop or enable a system service."),
    "run_shell": Tool("run_shell", True, "Run a shell command."),
}

CONFIRM_REQUIRED = frozenset(name for name, tool in TOOLS.items() if tool.confirm)

DATA_BLOCK = re.compile(r"<data\b[^>]*>.*?</data>", re.IGNORECASE | re.DOTALL)


def strip_data_blocks(text: str) -> str:
    """Remove quoted file and web content so it can never look like a tool call."""
    return DATA_BLOCK.sub(" ", text)


def _require_str(arguments: dict[str, Any], key: str, *, pattern: re.Pattern[str] | None = None,
                 allow_empty: bool = False) -> str:
    value = arguments.get(key)
    if not isinstance(value, str):
        raise ToolError(f"argument {key} must be a string")
    if not allow_empty and not value.strip():
        raise ToolError(f"argument {key} must not be empty")
    if pattern is not None and not pattern.fullmatch(value):
        raise ToolError(f"argument {key} has an invalid format")
    return value


def _require_bool(arguments: dict[str, Any], key: str) -> bool:
    value = arguments.get(key)
    if not isinstance(value, bool):
        raise ToolError(f"argument {key} must be a boolean")
    return value


def _require_int(arguments: dict[str, Any], key: str, low: int, high: int) -> int:
    value = arguments.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolError(f"argument {key} must be an integer")
    if not low <= value <= high:
        raise ToolError(f"argument {key} must be between {low} and {high}")
    return value


def _check_url(arguments: dict[str, Any]) -> None:
    url = _require_str(arguments, "url")
    if not re.match(r"^https?://", url):
        raise ToolError("argument url must use http or https")


VALIDATORS = {
    "open_app": lambda a: _require_str(a, "app", pattern=NAME_RE),
    "open_file": lambda a: _require_str(a, "path"),
    "search_files": lambda a: _require_str(a, "query"),
    "web_search_url": _check_url,
    "set_volume": lambda a: _require_int(a, "level", 0, 100),
    "set_brightness": lambda a: _require_int(a, "level", 0, 100),
    "toggle_wifi": lambda a: _require_bool(a, "enabled"),
    "toggle_bluetooth": lambda a: _require_bool(a, "enabled"),
    "set_dark_mode": lambda a: _require_bool(a, "enabled"),
    "set_wallpaper": lambda a: _require_str(a, "path"),
    "snapshot_create": lambda a: _require_str(a, "description", allow_empty=True) if "description" in a else None,
    "snapshot_list": lambda a: None if not a else _raise("snapshot_list takes no arguments"),
    "snapshot_rollback": lambda a: _require_int(a, "id", 1, 10_000_000),
    "package_install": lambda a: _require_str(a, "package", pattern=NAME_RE),
    "package_remove": lambda a: _require_str(a, "package", pattern=NAME_RE),
    "service_control": lambda a: (
        _require_str(a, "service", pattern=NAME_RE),
        _require_str(a, "action") if a.get("action") in ("start", "stop", "restart", "enable", "disable")
        else _raise("argument action must be start, stop, restart, enable or disable"),
    ),
    "run_shell": lambda a: _require_str(a, "cmd"),
}


def _raise(message: str) -> Any:
    raise ToolError(message)


def validate_call(name: str, arguments: Any) -> ToolCall:
    if name not in TOOLS:
        raise ToolError(f"unknown tool: {name}")
    if not isinstance(arguments, dict):
        raise ToolError("arguments must be an object")
    VALIDATORS[name](arguments)
    return ToolCall(name, dict(arguments))


def parse_tool_call(text: str) -> ToolCall | None:
    """Return the first allowlisted tool call outside data blocks, if any."""
    visible = strip_data_blocks(text)
    decoder = json.JSONDecoder()
    index = 0
    while True:
        start = visible.find("{", index)
        if start < 0:
            return None
        try:
            value, end = decoder.raw_decode(visible, start)
        except json.JSONDecodeError:
            index = start + 1
            continue
        index = end
        if isinstance(value, dict) and "tool" in value:
            name = value.get("tool")
            if not isinstance(name, str):
                raise ToolError("tool name must be a string")
            arguments = value.get("arguments", {})
            return validate_call(name, arguments)


def summarize(call: ToolCall) -> str:
    """Short German summary for the confirmation card."""
    a = call.arguments
    match call.tool:
        case "open_app":
            return f"Anwendung öffnen: {a['app']}"
        case "open_file":
            return f"Datei öffnen: {a['path']}"
        case "search_files":
            return f"Nach Dateien suchen: {a['query']}"
        case "web_search_url":
            return f"Websuche öffnen: {a['url']}"
        case "set_volume":
            return f"Lautstärke auf {a['level']} % setzen"
        case "set_brightness":
            return f"Helligkeit auf {a['level']} % setzen"
        case "toggle_wifi":
            return f"WLAN {'einschalten' if a['enabled'] else 'ausschalten'}"
        case "toggle_bluetooth":
            return f"Bluetooth {'einschalten' if a['enabled'] else 'ausschalten'}"
        case "set_dark_mode":
            return f"Erscheinungsbild: {'Dunkelmodus' if a['enabled'] else 'Hellmodus'}"
        case "set_wallpaper":
            return f"Hintergrundbild setzen: {a['path']}"
        case "snapshot_create":
            return f"Snapshot anlegen: {a.get('description') or 'ohne Beschreibung'}"
        case "snapshot_list":
            return "Snapshots auflisten"
        case "snapshot_rollback":
            return f"System auf Snapshot {a['id']} zurücksetzen"
        case "package_install":
            return f"Paket installieren: {a['package']}"
        case "package_remove":
            return f"Paket entfernen: {a['package']}"
        case "service_control":
            return f"Dienst {a['service']}: {a['action']}"
        case "run_shell":
            return f"Befehl ausführen: {a['cmd']}"
    return call.tool


def tool_prompt() -> str:
    """Description of the allowlist for the system prompt."""
    lines = ["Allowed tools (JSON object with keys \"tool\" and \"arguments\"):"]
    for name, tool in TOOLS.items():
        flag = "needs user confirmation" if tool.confirm else "no confirmation"
        lines.append(f"- {name} ({flag}): {tool.description}")
    return "\n".join(lines)
