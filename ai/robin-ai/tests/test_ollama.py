# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import threading

import pytest

from mock_ollama import MockOllama
from robin_ai import ollama


def test_url_must_be_local(monkeypatch):
    assert ollama.base_url() == "http://127.0.0.1:11434"
    monkeypatch.setenv("ROBIN_OLLAMA_URL", "http://example.org:11434")
    with pytest.raises(ollama.OllamaError):
        ollama.base_url()


def test_list_models_and_installed(monkeypatch):
    with MockOllama(models=["qwen2.5:3b", "other:latest"]) as mock:
        monkeypatch.setenv("ROBIN_OLLAMA_URL", mock.url)
        assert ollama.list_models() == ["other:latest", "qwen2.5:3b"]
        assert ollama.is_running()
        assert ollama.installed(ollama.list_models(), "qwen2.5:3b")
        assert not ollama.installed(ollama.list_models(), "qwen2.5:7b")


def test_offline_daemon_reports_error(monkeypatch):
    monkeypatch.setenv("ROBIN_OLLAMA_URL", "http://127.0.0.1:9")
    assert ollama.is_running() is False
    with pytest.raises(ollama.OllamaError):
        ollama.list_models(timeout=0.5)


def test_chat_streams_tokens(monkeypatch):
    with MockOllama(tokens=["Eins", " ", "Zwei"]) as mock:
        monkeypatch.setenv("ROBIN_OLLAMA_URL", mock.url)
        tokens = []
        answer = ollama.chat("qwen2.5:3b", [{"role": "user", "content": "hi"}], tokens.append)
        assert answer == "Eins Zwei"
        assert tokens == ["Eins", " ", "Zwei"]
        path, body = mock.requests[-1]
        assert path == "/api/chat" and body["model"] == "qwen2.5:3b" and body["stream"] is True


def test_chat_can_be_cancelled(monkeypatch):
    with MockOllama(tokens=["x"] * 40, delay=0.03) as mock:
        monkeypatch.setenv("ROBIN_OLLAMA_URL", mock.url)
        cancel = threading.Event()
        seen = []

        def on_token(token):
            seen.append(token)
            cancel.set()

        answer = ollama.chat("qwen2.5:3b", [{"role": "user", "content": "hi"}], on_token,
                             cancel=cancel)
        assert 1 <= len(seen) < 10
        assert answer == "".join(seen)


def test_chat_error_event(monkeypatch):
    with MockOllama(chat_error="model not found") as mock:
        monkeypatch.setenv("ROBIN_OLLAMA_URL", mock.url)
        with pytest.raises(ollama.OllamaError):
            ollama.chat("qwen2.5:3b", [], lambda _t: None)


def test_pull_reports_progress(monkeypatch):
    with MockOllama() as mock:
        monkeypatch.setenv("ROBIN_OLLAMA_URL", mock.url)
        events = []
        ollama.pull("qwen2.5:3b", lambda status, done, total: events.append((status, done, total)))
        assert ("downloading", 50, 100) in events
        assert events[-1][0] == "success"
    with MockOllama(pull_error="disk full") as mock:
        monkeypatch.setenv("ROBIN_OLLAMA_URL", mock.url)
        with pytest.raises(ollama.OllamaError):
            ollama.pull("qwen2.5:3b", lambda *_: None)


@pytest.mark.parametrize(
    ("ram", "vram", "expected"),
    [
        (4096, 0, "qwen2.5:1.5b"),
        (8192, 0, "qwen2.5:3b"),
        (12000, 0, "qwen2.5:3b"),
        (16384, 0, "qwen2.5:7b"),
        (8192, 8192, "qwen2.5:7b"),
    ],
)
def test_model_suggestion_scales_with_memory(ram, vram, expected):
    assert ollama.suggest_model(ram=ram, vram=vram) == expected


def test_memory_overrides(monkeypatch):
    monkeypatch.setenv("ROBIN_FAKE_RAM_MB", "12000")
    monkeypatch.setenv("ROBIN_FAKE_VRAM_MB", "6000")
    assert ollama.suggest_model() == "qwen2.5:7b"
