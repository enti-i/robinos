# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Command line entry point: python3 -m robin_ai <command>."""
from __future__ import annotations

import re
import sys

from . import config, ollama
from .tools import CANDIDATE_MODELS

HELP = """robin-ai - local AI daemon for ro.bin

Usage: robin-ai <command> [options]

Commands:
  serve                 Run the D-Bus service org.robin.AI on the session bus
  status                Show model and Ollama state as key=value lines
  models                List installed and suggested models
  set-model <name>      Store the model name in ~/.config/robin/ai.toml
  pull [model] [--yes]  Download a model with Ollama after confirmation
  clear-history         Delete the local chat history
  ask <text>            Ask once without D-Bus and stream the answer
  --help                Show this help
"""

MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")


def cmd_status() -> int:
    state = config.load_config()
    model = state.get("model") or ollama.suggest_model()
    running = ollama.is_running()
    available = ollama.list_models() if running else []
    print(f"model={model}")
    print(f"ollama={'running' if running else 'stopped'}")
    print(f"installed={'true' if ollama.installed(available, model) else 'false'}")
    return 0


def cmd_models() -> int:
    try:
        available = ollama.list_models()
    except ollama.OllamaError:
        available = []
    names: dict[str, bool] = {}
    for candidate in CANDIDATE_MODELS:
        names[candidate] = ollama.installed(available, candidate)
    for name in available:
        names.setdefault(name, True)
    for name in sorted(names):
        print(f"{name}\t{'installed' if names[name] else 'available'}")
    return 0


def cmd_set_model(model: str) -> int:
    if not MODEL_RE.fullmatch(model):
        print(f"invalid model name: {model}", file=sys.stderr)
        return 2
    config.set_model(model)
    print(f"model={model}")
    return 0


def cmd_pull(args: list[str]) -> int:
    assume_yes = "--yes" in args
    positional = [a for a in args if a != "--yes"]
    model = positional[0] if positional else (config.load_config().get("model") or ollama.suggest_model())
    if not MODEL_RE.fullmatch(model):
        print(f"invalid model name: {model}", file=sys.stderr)
        return 2
    if not assume_yes:
        answer = input(f"Modell {model} von Ollama herunterladen? [j/N] ").strip().lower()
        if answer not in ("j", "ja", "y", "yes"):
            print("Abgebrochen.")
            return 1
    last = [-1]

    def progress(status: str, completed, total) -> None:
        if isinstance(completed, int) and isinstance(total, int) and total > 0:
            percent = int(completed * 100 / total)
            if percent != last[0]:
                last[0] = percent
                print(f"\r{status} {percent}%", end="", flush=True)
        elif status:
            print(status)

    try:
        ollama.pull(model, progress)
    except ollama.OllamaError as error:
        print(f"\n{error}", file=sys.stderr)
        return 1
    print(f"\n{model} ist bereit.")
    return 0


def cmd_clear_history() -> int:
    removed = config.clear_history()
    print("Verlauf gelöscht." if removed else "Kein Verlauf vorhanden.")
    return 0


def cmd_ask(text: str) -> int:
    from .service import Service

    service = Service()
    service.on_token = lambda _rid, token: print(token, end="", flush=True)
    status: list[str] = []
    service.on_done = lambda _rid, result: status.append(result)
    service.ask(" ".join(text.split()) if text else "")
    if not text.strip():
        print("usage: robin-ai ask <text>", file=sys.stderr)
        return 2
    service.wait(timeout=180)
    print()
    return 0 if status and status[-1] == "ok" else 1


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help", "help"):
        print(HELP, end="")
        return 0
    command, rest = args[0], args[1:]
    if command == "serve":
        try:
            from .dbus_service import run_dbus

            run_dbus()
        except RuntimeError as error:
            print(f"robin-ai: {error}", file=sys.stderr)
            return 1
        return 0
    if command == "status":
        return cmd_status()
    if command == "models":
        return cmd_models()
    if command == "set-model":
        if len(rest) != 1:
            print("usage: robin-ai set-model <name>", file=sys.stderr)
            return 2
        return cmd_set_model(rest[0])
    if command == "pull":
        return cmd_pull(rest)
    if command == "clear-history":
        return cmd_clear_history()
    if command == "ask":
        return cmd_ask(" ".join(rest))
    print(f"unknown command: {command}", file=sys.stderr)
    print(HELP, end="", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
