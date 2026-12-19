# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Small mock Ollama server for tests. Binds to 127.0.0.1 only."""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        return

    def _json(self, payload, status=200):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        mock = self.server.mock
        if self.path == "/api/tags":
            self._json({"models": [{"name": name} for name in mock.models]})
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        mock = self.server.mock
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        mock.requests.append((self.path, body))
        if self.path == "/api/chat":
            if mock.chat_error:
                self._json({"error": mock.chat_error}, 500)
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()
            for index, token in enumerate(mock.tokens):
                if mock.delay and index > 0:
                    time.sleep(mock.delay)
                line = json.dumps({"message": {"role": "assistant", "content": token},
                                   "done": False})
                self.wfile.write((line + "\n").encode("utf-8"))
                self.wfile.flush()
            self.wfile.write((json.dumps({"done": True}) + "\n").encode("utf-8"))
            self.wfile.flush()
            return
        if self.path == "/api/pull":
            if mock.pull_error:
                self._json({"error": mock.pull_error}, 500)
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()
            events = [
                {"status": "pulling manifest"},
                {"status": "downloading", "completed": 50, "total": 100},
                {"status": "downloading", "completed": 100, "total": 100},
                {"status": "success"},
            ]
            for event in events:
                self.wfile.write((json.dumps(event) + "\n").encode("utf-8"))
                self.wfile.flush()
            return
        self._json({"error": "not found"}, 404)


class MockOllama:
    def __init__(self, models=("qwen2.5:3b",), tokens=("Hallo", ", ", "Welt"), delay=0.0,
                 chat_error=None, pull_error=None):
        self.models = list(models)
        self.tokens = list(tokens)
        self.delay = delay
        self.chat_error = chat_error
        self.pull_error = pull_error
        self.requests: list[tuple[str, dict]] = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.server.mock = self  # type: ignore[attr-defined]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        host, port = self.server.server_address[:2]
        return f"http://{host}:{port}"

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_exc):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
