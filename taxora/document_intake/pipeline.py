"""Document intake pipeline. Produces proposals for review; never writes to a return."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from .checks import ReturnContext, duplicate_issue, identity_and_year_issues
from .extractor import Candidate, Issue, extract_document
from .llm_hook import DisabledLlmHook, LocalLlmHook
from .text_source import DEFAULT_BACKENDS, OcrBackend, PageText, read_pages, sha256_file
from .vision import VISION_FLAG, VisionClient

# (form, box) -> (existing Taxora form key, printed line key). Only keys present in
# the reviewed field-source map (taxora/field_sources.py) are used. Others say
# "no mapped line yet".
TARGET_LINES: dict[tuple[str, str], tuple[str, str]] = {
    ("W-2", "1"): ("1040", "1a"),
    ("W-2", "2"): ("1040", "25a"),
    ("1099-INT", "1"): ("1040", "2b"),
    ("1099-DIV", "1a"): ("1040", "3b"),
    ("1099-NEC", "1"): ("1040sc", "1"),
}
NO_MAPPED_LINE = "no mapped line yet"

FLAG_CODES = frozenset({
    "tax_year_mismatch", "tax_year_missing", "identity_mismatch", "recipient_id_missing",
    "payer_mismatch", "payer_id_missing", "duplicate_document",
})


def target_for(form: str, box: str) -> tuple[str | None, str]:
    from taxora import field_sources  # reviewed JSON map; no return is touched

    key = TARGET_LINES.get((form, box))
    if key is None or field_sources.source_for(*key) is None:
        return None, NO_MAPPED_LINE
    return f"{key[0]}:{key[1]}", f"form {key[0]} line {key[1]}"


@dataclass(frozen=True)
class Proposal:
    form: str
    box: str
    value: str
    page: int
    source_line: str
    confidence: str
    target: str | None
    target_label: str
    flags: tuple[str, ...] = ()
    status: str = "needs_review"

    def to_dict(self) -> dict:
        return {
            "form": self.form, "box": self.box, "value": self.value, "page": self.page,
            "source_line": self.source_line, "confidence": self.confidence, "status": self.status,
            "target": self.target, "target_label": self.target_label, "flags": list(self.flags),
        }


@dataclass
class IntakeReport:
    file_name: str
    sha256: str
    form_kinds: list[str]
    page_status: list[dict]
    candidates: list[Candidate]
    issues: list[Issue]
    proposals: list[Proposal]
    llm_status: str
    written: bool = False  # always False: intake has no write path into a return

    def to_dict(self) -> dict:
        return {
            "file_name": self.file_name, "sha256": self.sha256, "form_kinds": self.form_kinds,
            "pages": self.page_status, "issues": [i.to_dict() for i in self.issues],
            "proposals": [p.to_dict() for p in self.proposals], "llm_status": self.llm_status,
            "written": self.written,
        }


def run_intake(
    path: str | Path,
    *,
    ctx: ReturnContext,
    known_sha256: Iterable[str] = (),
    backends: Sequence[OcrBackend] = DEFAULT_BACKENDS,
    llm_hook: LocalLlmHook | None = None,
    vision: VisionClient | None = None,
) -> IntakeReport:
    path = Path(path)
    sha = sha256_file(path)
    pages: list[PageText] = read_pages(path, backends, vision)
    extraction = extract_document(pages)

    doc_issues = identity_and_year_issues(pages, ctx)
    dup = duplicate_issue(sha, known_sha256)
    if dup is not None:
        doc_issues.append(dup)
    doc_flags = tuple(sorted({i.code for i in doc_issues if i.code in FLAG_CODES}))

    vision_pages = {p.page for p in pages if p.source == "vision"}
    proposals = []
    for cand in extraction.candidates:
        target, label = target_for(cand.form, cand.box)
        proposals.append(Proposal(
            form=cand.form, box=cand.box, value=cand.value, page=cand.page,
            source_line=cand.source_line, confidence=cand.confidence,
            target=target, target_label=label,
            # A model reading always carries a warning, so approval needs explicit acceptance.
            flags=tuple(sorted({*doc_flags, VISION_FLAG})) if cand.page in vision_pages else doc_flags,
        ))

    hook = llm_hook or DisabledLlmHook()
    llm_status = "disabled" if not hook.available() else "available; not consumed in this version"

    return IntakeReport(
        file_name=path.name,
        sha256=sha,
        form_kinds=extraction.form_kinds,
        page_status=[{"page": p.page, "source": p.source, "refusal": p.refusal} for p in pages],
        candidates=extraction.candidates,
        issues=extraction.issues + doc_issues,
        proposals=proposals,
        llm_status=llm_status,
    )
