"""Optional local LLM hook. Interface only.

A future adapter (for example a local Ollama model) would implement this
protocol. Its output would have to pass the same deterministic validation as
the extractor before it could become a proposal. No adapter is built yet, and
the pipeline never calls ``propose`` in this version.
"""
from __future__ import annotations

from typing import Protocol


class LocalLlmHook(Protocol):
    name: str

    def available(self) -> bool: ...

    def propose(self, page_text: str, form_kind: str) -> list[dict]: ...


class DisabledLlmHook:
    """Default. The deterministic extractor is used alone."""

    name = "disabled"

    def available(self) -> bool:
        return False

    def propose(self, page_text: str, form_kind: str) -> list[dict]:
        raise RuntimeError("LLM hook is disabled; use the deterministic extractor")
