# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import json

from robin_ai import config


def test_defaults_without_file(xdg):
    state = config.load_config()
    assert state == {"model": None,
                     "permissions": {"context_window_title": False,
                                     "context_selected_files": False}}
    assert not config.config_path().exists()


def test_save_and_load_roundtrip(xdg):
    path = config.save_config({"model": 'weird "name"',
                               "permissions": {"context_window_title": True,
                                               "context_selected_files": False}})
    assert path == config.config_home() / "robin" / "ai.toml"
    state = config.load_config()
    assert state["model"] == 'weird "name"'
    assert state["permissions"]["context_window_title"] is True
    assert state["permissions"]["context_selected_files"] is False


def test_corrupt_config_falls_back_to_defaults(xdg):
    path = config.config_path()
    path.parent.mkdir(parents=True)
    path.write_text("this is = = not toml", encoding="utf-8")
    assert config.load_config()["model"] is None


def test_set_model_keeps_permissions(xdg):
    config.save_config({"model": "a", "permissions": {"context_window_title": True,
                                                     "context_selected_files": True}})
    config.set_model("qwen2.5:7b")
    state = config.load_config()
    assert state["model"] == "qwen2.5:7b"
    assert all(state["permissions"].values())


def test_history_append_and_clear(xdg):
    config.append_history("eins", "zwei")
    config.append_history("drei", "vier")
    lines = config.history_path().read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert first["user"] == "eins" and first["assistant"] == "zwei" and first["time"].endswith("Z")
    assert config.clear_history() is True
    assert config.clear_history() is False
    assert not config.history_path().exists()
