"""Ollama adapter restricted to localhost.

Off unless ``enabled=True``. Refuses any base URL whose host is not a loopback
address, and does not follow redirects, so no request leaves the machine.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
DEFAULT_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.1"


class NonLocalHostError(ValueError):
    """Raised when the configured Ollama URL is not a loopback address."""


def check_local_url(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "http":
        raise NonLocalHostError(f"Ollama URL must use http on localhost, got scheme {parts.scheme!r}")
    host = (parts.hostname or "").lower()
    if host not in LOOPBACK_HOSTS:
        raise NonLocalHostError(f"Ollama URL host {host!r} is not localhost; refused")
    return url.rstrip("/")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        raise urllib.error.HTTPError(newurl, code, "redirect refused (localhost only)", headers, fp)


class OllamaAdapter:
    def __init__(
        self,
        base_url: str = DEFAULT_URL,
        model: str = DEFAULT_MODEL,
        enabled: bool = False,
        timeout: float = 120.0,
        probe_timeout: float = 2.0,
    ) -> None:
        self.base_url = check_local_url(base_url)
        self.model = model
        self.enabled = enabled
        self.timeout = timeout
        self.probe_timeout = probe_timeout
        self._opener = urllib.request.build_opener(_NoRedirect)

    def _request(self, path: str, payload: dict[str, Any] | None, timeout: float) -> Any:
        url = check_local_url(self.base_url + path)
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"} if data else {},
            method="POST" if data else "GET",
        )
        with self._opener.open(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def available(self) -> bool:
        """True only when enabled and a local Ollama server answers the tags endpoint."""
        if not self.enabled:
            return False
        try:
            self._request("/api/tags", None, self.probe_timeout)
        except (OSError, ValueError):
            return False
        return True

    def generate(self, prompt: str) -> str:
        if not self.enabled:
            raise RuntimeError("local model is disabled")
        body = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0},
        }
        result = self._request("/api/generate", body, self.timeout)
        return str(result.get("response", ""))
