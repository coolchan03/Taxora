"""Optional, local-first OCR + small-model extraction.

AI is optional (AGENTS.md). When configured, an OCR engine (PaddleOCR in the
desktop app) turns a document into page text, and a small local model served
by Ollama proposes structured fields. The model's answer is parsed strictly
and then checked deterministically by
:func:`taxora.documents.validate_extraction`; nothing is posted without
review. Only local model endpoints are accepted, so client documents never
leave the machine.
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from typing import Mapping, Protocol
from urllib.parse import urlparse

from .diagnostics import Diagnostic, DiagnosticReport, Severity
from .documents import ExtractedField, validate_extraction

__all__ = ["FieldSpec", "OcrEngine", "LlmClient", "OllamaClient", "ExtractionError", "build_prompt",
           "parse_model_output", "extract"]

KINDS = {"money", "text", "year", "tin_last4"}


class ExtractionError(ValueError):
    pass


@dataclass(frozen=True)
class FieldSpec:
    name: str
    label: str  # how the box is labelled on the form, e.g. "Box 1"
    kind: str = "text"

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ExtractionError(f"unknown field kind {self.kind!r}")


class OcrEngine(Protocol):
    name: str

    def read(self, data: bytes, media_type: str) -> dict[int, str]: ...


class LlmClient(Protocol):
    name: str

    def generate(self, prompt: str) -> str: ...


_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class OllamaClient:
    """Minimal client for a *local* Ollama server (``/api/generate``)."""

    def __init__(self, model: str, base_url: str = "http://127.0.0.1:11434", timeout: int = 120) -> None:
        host = urlparse(base_url).hostname
        if host not in _LOCAL_HOSTS:
            raise ExtractionError("only a local Ollama server may be used for client documents")
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.name = f"ollama:{model}"

    def generate(self, prompt: str) -> str:
        body = json.dumps({"model": self.model, "prompt": prompt, "stream": False, "format": "json",
                           "options": {"temperature": 0, "seed": 0}}).encode()
        req = urllib.request.Request(f"{self.base_url}/api/generate", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310 - local only
            return json.loads(resp.read())["response"]


def build_prompt(doc_type: str, specs: list[FieldSpec], pages: Mapping[int, str]) -> str:
    fields = "\n".join(f'- "{s.name}": {s.label} ({s.kind})' for s in specs)
    text = "\n\n".join(f"=== PAGE {n} ===\n{t}" for n, t in sorted(pages.items()))
    return (
        f"You read a {doc_type}. Copy values exactly as printed; do not calculate, guess or fill gaps.\n"
        "If a value is not printed, omit the field.\n"
        'Answer with JSON only: {"fields": [{"name": str, "value": str, "page": int, "box": str}]}\n'
        f"Fields:\n{fields}\n\nDocument text:\n{text}\n"
    )


def parse_model_output(raw: str, specs: list[FieldSpec], *, extractor: str) -> list[ExtractedField]:
    try:
        data = json.loads(raw, parse_float=lambda s: (_ for _ in ()).throw(ExtractionError("numbers must be strings")))
    except json.JSONDecodeError as exc:
        raise ExtractionError(f"model did not return JSON: {exc}") from exc
    if not isinstance(data, dict) or set(data) != {"fields"} or not isinstance(data["fields"], list):
        raise ExtractionError('model output must be {"fields": [...]}')
    by_name = {s.name: s for s in specs}
    out = []
    for item in data["fields"]:
        if not isinstance(item, dict) or set(item) - {"name", "value", "page", "box"}:
            raise ExtractionError(f"unexpected field object: {item!r}")
        name = item.get("name")
        if name not in by_name:
            raise ExtractionError(f"model returned a field that was not requested: {name!r}")
        value, page, box = item.get("value"), item.get("page"), item.get("box")
        if not isinstance(value, str) or not isinstance(page, int) or isinstance(page, bool) or not isinstance(box, str):
            raise ExtractionError(f"{name}: value and box must be strings and page an integer")
        out.append(ExtractedField(name, value, page, box, by_name[name].kind, "", extractor))
    return out


def extract(data: bytes, media_type: str, doc_type: str, specs: list[FieldSpec], *, ocr: OcrEngine | None,
            llm: LlmClient | None, expected_year: int | None = None,
            tin_last4: str | None = None) -> tuple[dict[int, str], list[ExtractedField], DiagnosticReport]:
    """Run OCR and the model if configured; always validate what comes back."""
    report = DiagnosticReport()
    if ocr is None:
        report.add(Diagnostic("EXTRACT_MANUAL", Severity.INFO, "no OCR engine configured; enter values manually"))
        return {}, [], report
    pages = ocr.read(data, media_type)
    if llm is None:
        report.add(Diagnostic("EXTRACT_MANUAL", Severity.INFO, "no local model configured; OCR text only"))
        return pages, [], report
    try:
        fields = parse_model_output(llm.generate(build_prompt(doc_type, specs, pages)), specs,
                                    extractor=f"{ocr.name}+{llm.name}")
    except ExtractionError as exc:
        report.add(Diagnostic("EXTRACT_BAD_OUTPUT", Severity.ERROR, f"model output rejected: {exc}"))
        return pages, [], report
    report.extend(validate_extraction(fields, pages, expected_year=expected_year, tin_last4=tin_last4).diagnostics)
    return pages, fields, report
