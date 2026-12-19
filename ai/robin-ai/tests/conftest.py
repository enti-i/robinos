# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import pytest


@pytest.fixture
def xdg(tmp_path, monkeypatch):
    """Isolate config and state directories for every test."""
    config = tmp_path / "config"
    state = tmp_path / "state"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))
    monkeypatch.setenv("XDG_STATE_HOME", str(state))
    return {"config": config, "state": state, "root": tmp_path}
