"""Streamable HTTP transport with JSON responses (no server-sent events). Loopback only, bearer token required."""
from __future__ import annotations

import hmac
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from taxora.mcp_server.protocol import PROTOCOL_VERSIONS, Protocol

BIND = "127.0.0.1"
PATH = "/mcp"
MAX_BODY = 256 * 1024
MIN_TOKEN = 32


def make_server(protocol: Protocol, token: str, port: int = 0, allowed_origins=()) -> ThreadingHTTPServer:
    if len(token or "") < MIN_TOKEN or not token.isascii():
        raise ValueError(f"The token must be at least {MIN_TOKEN} random characters.")
    origins = frozenset(allowed_origins)
    if any(o in ("*", "null") for o in origins):
        raise ValueError("Name each allowed origin; '*' and 'null' are refused.")
    expected = f"Bearer {token}".encode()

    class Handler(BaseHTTPRequestHandler):
        server_version = "TaxoraMCP"
        sys_version = ""
        timeout = 15

        def log_message(self, format, *args):  # noqa: A002
            return

        def _send(self, status, body=None, extra=()):
            data = b"" if body is None else json.dumps(body).encode("utf-8")
            self.send_response(status)
            if body is not None:
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            origin = self.headers.get("Origin")
            if origin in origins:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
            for name, value in extra:
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(data)

        def _refuse(self, status, reason, extra=()):
            self.close_connection = True  # an unread body must not be parsed as the next request
            self._send(status, {"error": reason}, extra)

        def _source_ok(self):
            """Host stops DNS rebinding; Origin stops other web pages (browsers always send it on a cross-site POST)."""
            port = self.server.server_address[1]
            hosts = self.headers.get_all("Host") or []
            if len(hosts) != 1 or hosts[0].lower() not in (f"127.0.0.1:{port}", f"localhost:{port}"):
                self._refuse(403, "host not allowed")
                return False
            origin = self.headers.get_all("Origin") or []
            if origin and (len(origin) != 1 or origin[0] not in origins):
                self._refuse(403, "origin not allowed")
                return False
            if self.path != PATH:
                self._refuse(404, "not found")
                return False
            return True

        def _authorized(self):
            given = (self.headers.get("Authorization") or "").encode("utf-8", "replace")
            if not hmac.compare_digest(given, expected):
                self._refuse(401, "missing or wrong token", (("WWW-Authenticate", "Bearer"),))
                return False
            return True

        def do_OPTIONS(self):  # noqa: N802 - CORS preflight, only for an allowed origin
            if not self._source_ok():
                return
            if not self.headers.get("Origin"):
                self._refuse(405, "method not allowed")
                return
            self._send(204, extra=(("Access-Control-Allow-Methods", "POST"),
                                   ("Access-Control-Allow-Headers",
                                    "Authorization, Content-Type, Accept, MCP-Protocol-Version, Mcp-Session-Id")))

        def do_POST(self):  # noqa: N802
            if not (self._source_ok() and self._authorized()):
                return
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                self._refuse(415, "send application/json")
                return
            version = self.headers.get("MCP-Protocol-Version")
            if version and version not in PROTOCOL_VERSIONS:
                self._refuse(400, "unsupported protocol version")
                return
            length = self.headers.get("Content-Length") or ""
            if not length.isdigit() or self.headers.get("Transfer-Encoding"):
                self._refuse(411, "Content-Length required")
                return
            if int(length) > MAX_BODY:
                self._refuse(413, "request too large")
                return
            response = protocol.handle_text(self.rfile.read(int(length)).decode("utf-8", "replace"))
            if response is None:
                self._send(202)
            else:
                self._send(200, response)

        def _not_allowed(self):
            if self._source_ok() and self._authorized():
                self._refuse(405, "POST only", (("Allow", "POST"),))

        do_GET = do_DELETE = do_PUT = do_PATCH = do_HEAD = _not_allowed  # noqa: N815

    return ThreadingHTTPServer((BIND, port), Handler)
