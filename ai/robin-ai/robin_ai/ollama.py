# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Minimal Ollama client. Only talks to the local daemon on 127.0.0.1."""
from __future__ import annotations

import json
import os
import socket
import threading
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Iterable

ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}
DEFAULT_URL = "http://127.0.0.1:11434"


class OllamaError(RuntimeError):
    """Raised when the local Ollama daemon is unreachable or returns an error."""


def base_url() -> str:
    url = os.environ.get("ROBIN_OLLAMA_URL") or DEFAULT_URL
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in ALLOWED_HOSTS:
        raise OllamaError(f"Ollama URL must use http on 127.0.0.1: {url}")
    return url.rstrip("/")


def _request(path: str, payload: dict | None = None, timeout: float = 5.0):
    url = base_url() + path
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as error:
        detail = error.reason
        try:
            detail = json.loads(error.read().decode("utf-8")).get("error", detail)
        except (ValueError, OSError):
            pass
        raise OllamaError(f"Ollama error: {detail}") from error
    except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as error:
        raise OllamaError(f"Ollama not reachable at {url}: {error}") from error


def list_models(timeout: float = 2.0) -> list[str]:
    with _request("/api/tags", timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    names = []
    for entry in data.get("models", []):
        name = entry.get("name") or entry.get("model")
        if isinstance(name, str):
            names.append(name)
    return sorted(names)


def is_running() -> bool:
    try:
        list_models()
        return True
    except OllamaError:
        return False


def pull(model: str, progress: Callable[[str, int | None, int | None], None] | None = None,
         timeout: float = 600.0) -> None:
    """Download a model on explicit user request and report progress."""
    with _request("/api/pull", {"name": model, "stream": True}, timeout=timeout) as response:
        for raw in response:
            line = raw.decode("utf-8").strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "error" in event:
                raise OllamaError(str(event["error"]))
            if progress is not None:
                progress(str(event.get("status", "")), event.get("completed"), event.get("total"))
            if event.get("status") == "success":
                return


def chat(model: str, messages: list[dict], on_token: Callable[[str], None],
         cancel: threading.Event | None = None, timeout: float = 120.0) -> str:
    """Stream a chat completion. Returns the full answer text."""
    payload = {"model": model, "messages": messages, "stream": True}
    answer: list[str] = []
    with _request("/api/chat", payload, timeout=timeout) as response:
        for raw in response:
            if cancel is not None and cancel.is_set():
                break
            line = raw.decode("utf-8").strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "error" in event:
                raise OllamaError(str(event["error"]))
            token = (event.get("message") or {}).get("content", "")
            if token:
                answer.append(token)
                on_token(token)
            if event.get("done"):
                break
    return "".join(answer)


def ram_mb() -> int:
    override = os.environ.get("ROBIN_FAKE_RAM_MB")
    if override:
        return int(override)
    try:
        with open("/proc/meminfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) // 1024
    except OSError:
        pass
    return 0


def vram_mb() -> int:
    override = os.environ.get("ROBIN_FAKE_VRAM_MB")
    if override:
        return int(override)
    return 0


def suggest_model(ram: int | None = None, vram: int | None = None) -> str:
    """Pick a small, permissively licensed model for the available memory."""
    total = (ram_mb() if ram is None else ram) + (vram_mb() if vram is None else vram)
    if total < 8 * 1024:
        return "qwen2.5:1.5b"
    if total < 16 * 1024:
        return "qwen2.5:3b"
    return "qwen2.5:7b"


def installed(models: Iterable[str], candidate: str) -> bool:
    normalized = {name if ":" in name else name + ":latest" for name in models}
    target = candidate if ":" in candidate else candidate + ":latest"
    return target in normalized
