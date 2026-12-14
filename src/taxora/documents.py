"""Client documents with evidence, and review-before-posting extraction.

Documents (source forms, prior returns, statements) are kept inside the
client's ``.taxora`` file as encrypted, content-addressed blobs. Adding the
same bytes twice is detected as a duplicate.

Extraction (OCR plus a small local model, see :mod:`taxora.extraction`)
produces *proposed* fields. Each field must carry page and box evidence and
must actually appear in the OCR text of that page; nothing is posted to a
return until a person has reviewed every field. Posted values enter the
calculation graph with a document :class:`~taxora.graph.Source`.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Mapping

from .clients import new_client_id
from .diagnostics import Diagnostic, DiagnosticReport, Severity
from .graph import Source
from .money import Money, MoneyError
from .years import validate_tax_year

__all__ = ["DocStatus", "DocumentInfo", "ExtractedField", "FieldDecision", "DocumentStore", "DocumentError",
           "validate_extraction", "normalize_text"]


class DocumentError(ValueError):
    pass


class DocStatus(str, Enum):
    RECEIVED = "received"
    EXTRACTED = "extracted"
    REVIEWED = "reviewed"
    POSTED = "posted"
    REJECTED = "rejected"


@dataclass
class DocumentInfo:
    doc_id: str
    sha256: str
    filename: str
    media_type: str
    size: int
    doc_type: str  # e.g. "W-2", "1099-NEC", "K-1", "prior_return", "statement", "other"
    tax_year: int | None
    received_at: str
    status: str = DocStatus.RECEIVED.value
    pages: int | None = None


@dataclass(frozen=True)
class ExtractedField:
    name: str  # e.g. "box1_wages"
    value: str  # raw text as read from the document
    page: int
    box: str
    kind: str = "text"  # "money" | "text" | "year" | "tin_last4"
    confidence: str = ""  # decimal string 0-1, from the extractor
    extractor: str = ""  # e.g. "paddleocr@x+ollama:model@y"


@dataclass(frozen=True)
class FieldDecision:
    name: str
    action: str  # "accept" | "correct" | "reject"
    reviewer: str
    corrected_value: str | None = None
    reason: str = ""

    def __post_init__(self) -> None:
        if self.action not in {"accept", "correct", "reject"}:
            raise DocumentError("action must be accept, correct or reject")
        if not self.reviewer.strip():
            raise DocumentError("reviewer required")
        if self.action == "correct" and (self.corrected_value is None or len(self.reason.strip()) < 5):
            raise DocumentError("a correction needs the corrected value and a reason")


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"[\s,$]", "", text)


def _amount_forms(value: str) -> set[str]:
    """Ways an amount might be printed: 1234.5 → 1234.50, 1,234.50, 1234."""
    forms = {normalize_text(value)}
    try:
        m = Money(value)
    except MoneyError:
        return forms
    forms.add(normalize_text(format(m.round_cents().amount, "f")))
    if m.amount == m.amount.to_integral_value():
        forms.add(normalize_text(str(int(m.amount))))
    return forms


def validate_extraction(fields: list[ExtractedField], pages_text: Mapping[int, str], *, expected_year: int | None = None,
                        tin_last4: str | None = None) -> DiagnosticReport:
    """Deterministic checks of extractor output (the model is never trusted)."""
    r = DiagnosticReport()
    seen = set()
    for f in fields:
        t = f"fields/{f.name}"
        if f.name in seen:
            r.add(Diagnostic("EXTRACT_DUPLICATE_FIELD", Severity.ERROR, f"{f.name} extracted twice", t))
        seen.add(f.name)
        if f.page not in pages_text or not f.box:
            r.add(Diagnostic("EXTRACT_NO_EVIDENCE", Severity.CRITICAL, f"{f.name} lacks page/box evidence", t))
            continue
        page = normalize_text(pages_text[f.page])
        forms = _amount_forms(f.value) if f.kind == "money" else {normalize_text(f.value)}
        if not any(form and form in page for form in forms):
            r.add(Diagnostic("EXTRACT_NOT_IN_SOURCE", Severity.CRITICAL,
                             f"{f.name}={f.value!r} does not appear on page {f.page}; possible invented value", t))
        if f.kind == "money":
            try:
                Money(f.value)
            except MoneyError:
                r.add(Diagnostic("EXTRACT_NOT_AMOUNT", Severity.ERROR, f"{f.name}={f.value!r} is not an amount", t))
        if f.kind == "year" and expected_year is not None and f.value.strip() != str(expected_year):
            r.add(Diagnostic("EXTRACT_WRONG_YEAR", Severity.ERROR, f"document is for {f.value}, return is {expected_year}", t))
        if f.kind == "tin_last4" and tin_last4 is not None and f.value.strip()[-4:] != tin_last4:
            r.add(Diagnostic("EXTRACT_WRONG_TAXPAYER", Severity.CRITICAL, "document TIN does not match this client", t))
        if f.confidence:
            try:
                low = Decimal(f.confidence) < Decimal("0.8")
            except InvalidOperation:
                low = False
            if low:
                r.add(Diagnostic("EXTRACT_LOW_CONFIDENCE", Severity.WARNING, f"{f.name} read with low confidence", t))
    return r


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DocumentStore:
    """Documents and their extraction/review state inside a TaxoraFile."""

    KIND = "document"

    def __init__(self, store) -> None:
        self.store = store

    # ----------------------------------------------------------- documents
    def add(self, data: bytes, *, filename: str, media_type: str, doc_type: str, tax_year: int | None,
            author: str) -> tuple[DocumentInfo, list[Diagnostic]]:
        if tax_year is not None:
            validate_tax_year(tax_year)
        digest, created = self.store.put_blob(data)
        diags = []
        if not created:
            for existing in self.list():
                if existing.sha256 == digest:
                    diags.append(Diagnostic("DOC_DUPLICATE", Severity.WARNING,
                                            f"{filename} is identical to {existing.filename}", f"documents/{existing.doc_id}"))
                    return existing, diags
        info = DocumentInfo(new_client_id(), digest, filename, media_type, len(data), doc_type, tax_year, _now())
        self._save(info, {"info": asdict(info), "fields": [], "pages_text": {}, "decisions": []}, author, "received")
        return info, diags

    def list(self) -> list[DocumentInfo]:
        return [DocumentInfo(**self.store.load(self.KIND, k)["info"]) for k in self.store.keys(self.KIND)]

    def get(self, doc_id: str) -> dict:
        return self.store.load(self.KIND, doc_id)

    def content(self, doc_id: str) -> bytes:
        return self.store.get_blob(self.get(doc_id)["info"]["sha256"])

    def _save(self, info: DocumentInfo, record: dict, author: str, note: str) -> None:
        record["info"] = asdict(info)
        self.store.save(self.KIND, info.doc_id, record, author=author, note=note)

    # ---------------------------------------------------------- extraction
    def record_extraction(self, doc_id: str, pages_text: Mapping[int, str], fields: list[ExtractedField],
                          *, author: str, tin_last4: str | None = None) -> DiagnosticReport:
        rec = self.get(doc_id)
        info = DocumentInfo(**rec["info"])
        report = validate_extraction(fields, pages_text, expected_year=info.tax_year, tin_last4=tin_last4)
        info.status = DocStatus.EXTRACTED.value
        info.pages = len(pages_text)
        rec["pages_text"] = {str(k): v for k, v in pages_text.items()}
        rec["fields"] = [asdict(f) for f in fields]
        rec["decisions"] = []
        rec["diagnostics"] = [d.to_json() for d in report.diagnostics]
        self._save(info, rec, author, "extraction proposed")
        return report

    def review(self, doc_id: str, decisions: list[FieldDecision], *, author: str) -> None:
        rec = self.get(doc_id)
        info = DocumentInfo(**rec["info"])
        if info.status not in (DocStatus.EXTRACTED.value, DocStatus.REVIEWED.value):
            raise DocumentError("nothing to review")
        names = {f["name"] for f in rec["fields"]}
        by_name = {d["name"]: d for d in rec["decisions"]}
        for d in decisions:
            if d.name not in names:
                raise DocumentError(f"no extracted field {d.name}")
            by_name[d.name] = asdict(d) | {"at": _now()}
        rec["decisions"] = list(by_name.values())
        if set(by_name) == names:
            info.status = DocStatus.REVIEWED.value
        self._save(info, rec, author, "review")

    def post(self, doc_id: str, field_map: Mapping[str, str], *, author: str) -> dict[str, tuple[Any, Source]]:
        """Return graph inputs for every accepted/corrected field in ``field_map``.

        Refuses while any field is unreviewed, or while a critical extraction
        diagnostic stands on a field that was accepted as read.
        """
        rec = self.get(doc_id)
        info = DocumentInfo(**rec["info"])
        if info.status != DocStatus.REVIEWED.value:
            raise DocumentError("every extracted field must be reviewed before posting")
        decisions = {d["name"]: d for d in rec["decisions"]}
        critical = {d["target"].split("/", 1)[1] for d in rec.get("diagnostics", []) if d["severity"] == "CRITICAL"}
        inputs: dict[str, tuple[Any, Source]] = {}
        for f in rec["fields"]:
            dec = decisions[f["name"]]
            if dec["action"] == "reject" or f["name"] not in field_map:
                continue
            if dec["action"] == "accept" and f["name"] in critical:
                raise DocumentError(f"{f['name']} has a critical extraction problem; correct or reject it")
            raw = dec["corrected_value"] if dec["action"] == "correct" else f["value"]
            value = Money(raw) if f["kind"] == "money" else raw
            inputs[field_map[f["name"]]] = (value, Source("document", doc_id, page=f["page"], box=f["box"]))
        info.status = DocStatus.POSTED.value
        rec["posted"] = {"at": _now(), "by": author, "nodes": sorted(inputs)}
        self._save(info, rec, author, "posted")
        return inputs
