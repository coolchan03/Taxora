"""Deterministic field extractor for four form kinds and their named boxes.

Supported: W-2 boxes 1 and 2; 1099-INT box 1; 1099-DIV box 1a; 1099-NEC box 1.
A value is proposed only when exactly one amount is found on the box, the box
label appears on the same or the immediately preceding line, and no other
line gives a different amount for the same box. Otherwise no value is produced.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from .text_source import PageText

FORM_RE = re.compile(r"\bForm\s+(W-2|1099-INT|1099-DIV|1099-NEC)(?![\w-])", re.IGNORECASE)
BOX_RE = re.compile(r"\bbox\s*(\d+[a-z]?)(?![\w])", re.IGNORECASE)
AMOUNT_RE = re.compile(r"\(?-?\$?\d{1,3}(?:,\d{3})*\.\d{2}\)?|\(?-?\$?\d+\.\d{2}\)?")


@dataclass(frozen=True)
class FieldSpec:
    form: str
    box: str
    label_keywords: tuple[str, ...]


SPECS: tuple[FieldSpec, ...] = (
    FieldSpec("W-2", "1", ("wages",)),
    FieldSpec("W-2", "2", ("federal income tax withheld", "income tax withheld")),
    FieldSpec("1099-INT", "1", ("interest income",)),
    FieldSpec("1099-DIV", "1a", ("ordinary dividends",)),
    FieldSpec("1099-NEC", "1", ("nonemployee compensation",)),
)


@dataclass(frozen=True)
class Candidate:
    form: str
    box: str
    value: str  # Decimal string, two places
    page: int
    source_line: str
    confidence: str  # "high" | "medium"
    status: str = "needs_review"

    def to_dict(self) -> dict:
        return {
            "form": self.form, "box": self.box, "value": self.value, "page": self.page,
            "source_line": self.source_line, "confidence": self.confidence, "status": self.status,
        }


@dataclass(frozen=True)
class Issue:
    code: str  # field_missing | field_ambiguous | form_not_recognized | multiple_form_types | ocr_backend_unavailable | vision_failed | vision_low_confidence
    message: str
    form: str | None = None
    box: str | None = None
    page: int | None = None

    def to_dict(self) -> dict:
        return {"code": self.code, "message": self.message, "form": self.form,
                "box": self.box, "page": self.page}


@dataclass
class ExtractionResult:
    form_kinds: list[str] = field(default_factory=list)
    candidates: list[Candidate] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)


def parse_amount(text: str) -> Decimal | None:
    raw = text.strip()
    negative = raw.startswith("(") or raw.startswith("-") or raw.endswith(")")
    cleaned = re.sub(r"[()$,\-\s]", "", raw)
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        return None
    return -value if negative else value


def _segments(line: str) -> list[tuple[str, str]]:
    """Split a line at each 'Box X' marker: returns (box, text up to the next marker)."""
    marks = list(BOX_RE.finditer(line))
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(line)
        out.append((m.group(1).lower(), line[m.end():end]))
    return out


def page_kinds(text: str) -> list[str]:
    seen: list[str] = []
    for match in FORM_RE.finditer(text):
        kind = match.group(1).upper()
        if kind not in seen:
            seen.append(kind)
    return seen


def extract_page(page: PageText, kind: str) -> tuple[list[Candidate], list[Issue]]:
    candidates: list[Candidate] = []
    issues: list[Issue] = []
    lines = [ln.strip() for ln in page.text.splitlines() if ln.strip()]
    for spec in (s for s in SPECS if s.form == kind):
        hits = []  # (line_text, amount_text_list, label_here, label_prev)
        for idx, line in enumerate(lines):
            for box, seg in _segments(line):
                if box != spec.box:
                    continue
                amounts = AMOUNT_RE.findall(seg)
                seg_low = seg.lower()
                label_here = any(k in seg_low for k in spec.label_keywords)
                prev_low = lines[idx - 1].lower() if idx > 0 else ""
                label_prev = any(k in prev_low for k in spec.label_keywords)
                hits.append((line, amounts, label_here, label_prev))
        if not hits:
            issues.append(Issue("field_missing", f"{kind} box {spec.box}: not found on page {page.page}",
                                kind, spec.box, page.page))
            continue
        if any(len(h[1]) == 0 for h in hits):
            issues.append(Issue("field_missing", f"{kind} box {spec.box}: no amount on the box line",
                                kind, spec.box, page.page))
            continue
        if any(len(h[1]) > 1 for h in hits):
            issues.append(Issue("field_ambiguous",
                                f"{kind} box {spec.box}: more than one amount on the box line; no value proposed",
                                kind, spec.box, page.page))
            continue
        values = [parse_amount(h[1][0]) for h in hits]
        if None in values:
            issues.append(Issue("field_missing", f"{kind} box {spec.box}: amount unreadable",
                                kind, spec.box, page.page))
            continue
        if len(set(values)) > 1:
            issues.append(Issue("field_ambiguous",
                                f"{kind} box {spec.box}: different amounts on page {page.page}; no value proposed",
                                kind, spec.box, page.page))
            continue
        line, _, label_here, label_prev = hits[0]
        if not (label_here or label_prev):
            issues.append(Issue("field_missing",
                                f"{kind} box {spec.box}: box label not found; no value proposed",
                                kind, spec.box, page.page))
            continue
        confidence = "high" if label_here else "medium"
        if page.source == "ocr" and confidence == "high":
            confidence = "medium"
        candidates.append(Candidate(kind, spec.box, f"{values[0]:.2f}", page.page, line, confidence))
    return candidates, issues


def extract_document(pages: list[PageText]) -> ExtractionResult:
    result = ExtractionResult()
    for page in pages:
        if page.source == "refused":
            result.issues.append(Issue(page.refusal_code, page.refusal or "OCR backend unavailable",
                                       page=page.page))
            continue
        kinds = [page.vision.form] if page.source == "vision" else page_kinds(page.text)
        if not kinds:
            result.issues.append(Issue("form_not_recognized",
                                       f"page {page.page}: no supported form (W-2, 1099-INT, 1099-DIV, 1099-NEC)",
                                       page=page.page))
            continue
        if len(kinds) > 1:
            result.issues.append(Issue("multiple_form_types",
                                       f"page {page.page}: more than one form type ({', '.join(kinds)}); page skipped",
                                       page=page.page))
            continue
        for k in kinds:
            if k not in result.form_kinds:
                result.form_kinds.append(k)
        if page.source == "vision":
            cands, issues = list(page.vision.candidates), list(page.vision.issues)
        else:
            cands, issues = extract_page(page, kinds[0])
        result.candidates.extend(cands)
        result.issues.extend(issues)
    if len(result.form_kinds) > 1:
        result.issues.append(Issue("multiple_form_types",
                                   f"file mixes form types ({', '.join(result.form_kinds)}); split before intake"))
        result.candidates = []
    return result
