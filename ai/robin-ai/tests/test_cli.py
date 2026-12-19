# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

from mock_ollama import MockOllama
from robin_ai import config

ROOT = Path(__file__).resolve().parents[1]


def run(*args, env_extra=None, input_text=None, xdg=None):
    env = {key: value for key, value in os.environ.items()
           if key not in ("PYTHONPATH", "ROBIN_OLLAMA_URL")}
    env["PYTHONPATH"] = str(ROOT)
    if xdg is not None:
        env["XDG_CONFIG_HOME"] = str(xdg["config"])
        env["XDG_STATE_HOME"] = str(xdg["state"])
    if env_extra:
        env.update(env_extra)
    return subprocess.run([sys.executable, "-m", "robin_ai", *args], capture_output=True,
                          text=True, env=env, input=input_text, cwd=ROOT, timeout=30)


def test_help_lists_commands(xdg):
    result = run("--help", xdg=xdg)
    assert result.returncode == 0
    for word in ("serve", "status", "models", "set-model", "clear-history", "pull"):
        assert word in result.stdout


def test_unknown_command_fails(xdg):
    result = run("frobnicate", xdg=xdg)
    assert result.returncode == 2
    assert "unknown command" in result.stderr


def test_status_with_running_mock(xdg):
    with MockOllama(models=["qwen2.5:3b"]) as mock:
        result = run("status", xdg=xdg, env_extra={"ROBIN_OLLAMA_URL": mock.url,
                                                  "ROBIN_FAKE_RAM_MB": "10000"})
    assert result.returncode == 0
    lines = dict(line.split("=", 1) for line in result.stdout.strip().splitlines())
    assert lines == {"model": "qwen2.5:3b", "ollama": "running", "installed": "true"}


def test_status_offline(xdg):
    result = run("status", xdg=xdg, env_extra={"ROBIN_OLLAMA_URL": "http://127.0.0.1:9",
                                               "ROBIN_FAKE_RAM_MB": "10000"})
    lines = dict(line.split("=", 1) for line in result.stdout.strip().splitlines())
    assert result.returncode == 0
    assert lines["ollama"] == "stopped" and lines["installed"] == "false"


def test_models_lists_installed_and_available(xdg):
    with MockOllama(models=["qwen2.5:3b", "my-model:latest"]) as mock:
        result = run("models", xdg=xdg, env_extra={"ROBIN_OLLAMA_URL": mock.url})
    assert result.returncode == 0
    rows = dict(line.split("\t") for line in result.stdout.strip().splitlines())
    assert rows["qwen2.5:3b"] == "installed"
    assert rows["my-model:latest"] == "installed"
    assert rows["qwen2.5:7b"] == "available"


def test_models_offline_still_lists_candidates(xdg):
    result = run("models", xdg=xdg, env_extra={"ROBIN_OLLAMA_URL": "http://127.0.0.1:9"})
    assert result.returncode == 0
    rows = dict(line.split("\t") for line in result.stdout.strip().splitlines())
    assert rows["qwen2.5:3b"] == "available"


def test_set_model_validates_and_persists(xdg):
    result = run("set-model", "qwen2.5:7b", xdg=xdg)
    assert result.returncode == 0 and "model=qwen2.5:7b" in result.stdout
    assert config.load_config()["model"] == "qwen2.5:7b"
    bad = run("set-model", "bad name;rm", xdg=xdg)
    assert bad.returncode == 2
    missing = run("set-model", xdg=xdg)
    assert missing.returncode == 2


def test_clear_history(xdg):
    config.append_history("Frage", "Antwort")
    assert config.history_path().exists()
    result = run("clear-history", xdg=xdg)
    assert result.returncode == 0
    assert "gelöscht" in result.stdout
    assert not config.history_path().exists()
    again = run("clear-history", xdg=xdg)
    assert again.returncode == 0 and "Kein Verlauf" in again.stdout


def test_pull_needs_confirmation(xdg):
    with MockOllama() as mock:
        refused = run("pull", "qwen2.5:3b", xdg=xdg, env_extra={"ROBIN_OLLAMA_URL": mock.url},
                      input_text="n\n")
        assert refused.returncode == 1
        assert mock.requests == []
        accepted = run("pull", "qwen2.5:3b", "--yes", xdg=xdg,
                       env_extra={"ROBIN_OLLAMA_URL": mock.url})
        assert accepted.returncode == 0
        assert "ist bereit" in accepted.stdout
        assert mock.requests[-1][0] == "/api/pull"
        assert mock.requests[-1][1]["name"] == "qwen2.5:3b"


def test_pull_error_exit_code(xdg):
    with MockOllama(pull_error="disk full") as mock:
        result = run("pull", "qwen2.5:3b", "--yes", xdg=xdg,
                     env_extra={"ROBIN_OLLAMA_URL": mock.url})
    assert result.returncode == 1 and "disk full" in result.stderr


def test_ask_without_dbus(xdg):
    with MockOllama(tokens=["Hallo", " Welt"]) as mock:
        result = run("ask", "Sag Hallo", xdg=xdg, env_extra={"ROBIN_OLLAMA_URL": mock.url})
    assert result.returncode == 0
    assert "Hallo Welt" in result.stdout


@pytest.mark.skipif(importlib.util.find_spec("gi") is not None, reason="PyGObject installed")
def test_serve_without_pygobject_explains(xdg):
    result = run("serve", xdg=xdg)
    assert result.returncode == 1
    assert "PyGObject" in result.stderr
