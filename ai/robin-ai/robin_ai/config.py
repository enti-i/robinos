# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Configuration, history and audit locations for robin-ai."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

DEFAULT_PERMISSIONS = {
    "context_window_title": False,
    "context_selected_files": False,
}


def config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def state_home() -> Path:
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")


def config_path() -> Path:
    return config_home() / "robin" / "ai.toml"


def state_dir() -> Path:
    return state_home() / "robin-ai"


def history_path() -> Path:
    return state_dir() / "history.jsonl"


def audit_path() -> Path:
    return state_dir() / "audit.log"


def load_config() -> dict[str, Any]:
    """Return {"model": str | None, "permissions": {...}}."""
    config: dict[str, Any] = {"model": None, "permissions": dict(DEFAULT_PERMISSIONS)}
    path = config_path()
    try:
        import tomllib

        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except FileNotFoundError:
        return config
    except (OSError, ValueError):
        return config
    model = data.get("model")
    if isinstance(model, str) and model.strip():
        config["model"] = model.strip()
    permissions = data.get("permissions")
    if isinstance(permissions, dict):
        for key in DEFAULT_PERMISSIONS:
            value = permissions.get(key)
            if isinstance(value, bool):
                config["permissions"][key] = value
    return config


def _toml_string(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
    return f'"{escaped}"'


def save_config(config: dict[str, Any]) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# ro.bin AI configuration. Written by robin-ai."]
    model = config.get("model")
    if isinstance(model, str) and model:
        lines.append(f"model = {_toml_string(model)}")
    lines.append("")
    lines.append("[permissions]")
    permissions = config.get("permissions") or {}
    for key, default in DEFAULT_PERMISSIONS.items():
        value = permissions.get(key, default)
        lines.append(f"{key} = {'true' if value else 'false'}")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def set_model(model: str) -> Path:
    config = load_config()
    config["model"] = model
    return save_config(config)


def append_history(user: str, assistant: str) -> Path:
    import json
    import time

    path = history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "user": user,
        "assistant": assistant,
    }
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return path


def clear_history() -> bool:
    path = history_path()
    try:
        path.unlink()
        return True
    except FileNotFoundError:
        return False
