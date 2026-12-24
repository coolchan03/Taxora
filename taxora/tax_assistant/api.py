"""Read-only local HTTP API. Binds to loopback only; GET endpoints only."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from taxora.tax_assistant.answer import Assistant

LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})
MAX_QUESTION = 500


class LoopbackOnlyError(ValueError):
    pass


def make_handler(assistant: Assistant, model_enabled: bool):
    class Handler(BaseHTTPRequestHandler):
        server_version = "TaxoraAssistant"

        def _send(self, status: int, body: dict) -> None:
            data = json.dumps(body, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            parts = urlsplit(self.path)
            if parts.path == "/health":
                self._send(200, {"ok": True, "passages": len(assistant.index), "model_enabled": model_enabled})
                return
            if parts.path == "/ask":
                question = (parse_qs(parts.query).get("q") or [""])[0].strip()
                if not question or len(question) > MAX_QUESTION:
                    self._send(400, {"error": f"q must be 1-{MAX_QUESTION} characters"})
                    return
                result = assistant.answer(question)
                self._send(200, {
                    "status": result.status,
                    "text": result.text,
                    "citations": [c.render() for c in result.citations],
                    "notice": result.notice,
                })
                return
            self._send(404, {"error": "not found"})

        def _read_only(self) -> None:
            self._send(405, {"error": "read-only API: GET only"})

        do_POST = do_PUT = do_DELETE = do_PATCH = _read_only  # noqa: N815

        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

    return Handler


def make_server(assistant: Assistant, host: str = "127.0.0.1", port: int = 0,
                model_enabled: bool = False) -> ThreadingHTTPServer:
    if host not in LOOPBACK:
        raise LoopbackOnlyError(f"API must bind to loopback, not {host!r}")
    return ThreadingHTTPServer((host, port), make_handler(assistant, model_enabled))


def serve_in_thread(server: ThreadingHTTPServer) -> threading.Thread:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return thread
