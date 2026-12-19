# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import json

from robin_ai import config, policy
from robin_ai.policy import PolicyEngine, audit, command_for, default_runner
from robin_ai.tools import ToolCall


def make_runner(calls, result=(True, "ok")):
    def runner(call):
        calls.append(call)
        return result

    return runner


def read_audit():
    path = config.audit_path()
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_no_confirmation_tool_runs_immediately(xdg):
    calls = []
    results = []
    engine = PolicyEngine(runner=make_runner(calls), on_result=lambda *a: results.append(a))
    action = engine.propose("r1", "leiser bitte", ToolCall("set_volume", {"level": 20}))
    assert len(calls) == 1 and calls[0].arguments["level"] == 20
    assert action.done
    assert results == [(action.id, True, "ok")]
    entries = read_audit()
    assert entries[-1]["event"] == "executed"
    assert entries[-1]["tool"] == "set_volume"
    assert entries[-1]["input"] == "leiser bitte"
    assert entries[-1]["ok"] is True


def test_confirmation_tool_never_runs_without_approval(xdg):
    calls = []
    proposed = []
    results = []
    engine = PolicyEngine(runner=make_runner(calls),
                          on_proposed=lambda *a: proposed.append(a),
                          on_result=lambda *a: results.append(a))
    action = engine.propose("r1", "raeume auf", ToolCall("run_shell", {"cmd": "rm -rf /tmp/x"}))
    assert calls == []
    assert not action.done
    assert proposed and proposed[0][2] == "run_shell"
    assert "rm -rf /tmp/x" in proposed[0][3]
    assert results == []
    assert read_audit()[-1]["event"] == "proposed"
    assert engine.confirm(action.id, False) is True
    assert calls == []
    assert results and results[0][1] is False
    entries = read_audit()
    assert entries[-1]["event"] == "rejected"
    assert entries[-1]["result"] == "abgelehnt"


def test_approval_runs_command_and_writes_audit(xdg):
    calls = []
    results = []
    engine = PolicyEngine(runner=make_runner(calls, (True, "gestartet")),
                          on_result=lambda *a: results.append(a))
    action = engine.propose("r1", "starte dienst", ToolCall("service_control",
                                                          {"service": "sshd", "action": "restart"}))
    assert engine.confirm(action.id, True) is True
    assert len(calls) == 1
    assert results == [(action.id, True, "gestartet")]
    entry = read_audit()[-1]
    assert entry["event"] == "executed" and entry["arguments"]["service"] == "sshd"
    assert engine.confirm(action.id, True) is False


def test_unknown_action_is_ignored(xdg):
    engine = PolicyEngine(runner=make_runner([]))
    assert engine.confirm("does-not-exist", True) is False


def test_execute_refuses_unapproved_privileged_action(xdg):
    calls = []
    engine = PolicyEngine(runner=make_runner(calls))
    action = engine.propose("r1", "x", ToolCall("package_install", {"package": "nano"}))
    try:
        engine._execute(action)
    except RuntimeError:
        pass
    else:
        raise AssertionError("privileged action ran without approval")
    assert calls == []


def test_audit_lines_have_time_and_roundtrip(xdg):
    audit({"event": "executed", "input": "test", "tool": "snapshot_list", "result": "ok"})
    entry = read_audit()[-1]
    assert entry["time"].endswith("Z")
    assert entry["tool"] == "snapshot_list"


def test_command_for_uses_fixed_argv(monkeypatch):
    assert command_for(ToolCall("set_volume", {"level": 50})) == [
        "wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "0.50"]
    assert command_for(ToolCall("toggle_wifi", {"enabled": False})) == [
        "nmcli", "radio", "wifi", "off"]
    assert command_for(ToolCall("snapshot_rollback", {"id": 7})) == [
        "pkexec", "robin-rollback", "rollback", "7", "--yes"]
    assert command_for(ToolCall("package_install", {"package": "nano"})) == [
        "pkexec", "pacman", "-S", "--noconfirm", "--", "nano"]
    assert command_for(ToolCall("service_control", {"service": "sshd", "action": "stop"})) == [
        "pkexec", "systemctl", "stop", "--", "sshd"]
    monkeypatch.setattr(policy.shutil, "which", lambda _name: None)
    assert command_for(ToolCall("run_shell", {"cmd": "echo hi"})) == ["sh", "-c", "echo hi"]
    monkeypatch.setattr(policy.shutil, "which", lambda _name: "/usr/bin/bwrap")
    sandboxed = command_for(ToolCall("run_shell", {"cmd": "echo hi"}))
    assert sandboxed[0] == "bwrap" and sandboxed[-3:] == ["sh", "-c", "echo hi"]


def test_default_runner_writes_settings_for_appearance(xdg, monkeypatch):
    ok, hint = default_runner(ToolCall("set_dark_mode", {"enabled": True}))
    assert ok and "Rückgängig" in hint
    path = config.config_home() / "robin" / "settings.toml"
    assert 'mode = "dark"' in path.read_text(encoding="utf-8")
    ok, _ = default_runner(ToolCall("set_dark_mode", {"enabled": False}))
    text = path.read_text(encoding="utf-8")
    assert ok and 'mode = "light"' in text and text.count("mode") == 1
    ok, _ = default_runner(ToolCall("set_wallpaper", {"path": "/usr/share/backgrounds/a.png"}))
    assert ok and "/usr/share/backgrounds/a.png" in path.read_text(encoding="utf-8")
