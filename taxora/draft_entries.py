"""Draft staging for document-intake proposals.

Intake proposals are written as DRAFT entries into a JSON file per return. Drafts
live apart from finalized values, so no calculation reads a draft as final:
nothing in ``taxora`` imports this module except tests and callers that ask for it
explicitly. Finalizing is a separate call that needs a named human reviewer and an
approve flag for each entry; nothing finalizes automatically.

File layout (``taxora/draft-entries-1``), one file per return::

    {"schema": ..., "return_id": ..., "drafts": [entry, ...], "finalized": [entry, ...]}

Each entry has: entry_id, line_key ("1040:1a"), value (Decimal string), source_document_id
(SHA-256 of the file), page, matched_text, confidence, flags, form, box, status ("draft"
or "final"), reviewer ("none" until finalized).

A re-import replaces only the drafts whose source_document_id equals the new document's
hash. Finalized entries are never changed by an import. reject() and revoke() move entries to a
"rejected" list. Only taxora.approved_inputs moves finalized values into a client's return.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

import functools
import hashlib
import json
import os
import re
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Mapping, Protocol, Sequence, runtime_checkable

from taxora.document_intake.pipeline import IntakeReport, Proposal

SCHEMA = "taxora/draft-entries-1"
DRAFT_DIR_NAME = "draft_entries"
DRAFT = "draft"
FINAL = "final"
NO_REVIEWER = "none"
REJECTED = "rejected"
AERA_FORM = "aera"
NO_APPROVABLE_LINE = "no approvable return line"
ASSISTANT_FORM = "assistant"          # entries proposed by an AI assistant through taxora.mcp_server
ASSISTANT_FLAG = "from_assistant"     # makes approval require an explicit acceptance of the warning
LOCK_WAIT_SECONDS = 5.0
LOCK_STALE_SECONDS = 30.0
_RETURN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class DraftError(DiagnosticError):
    """Refusal: the requested draft operation is not allowed. Nothing is written."""
    default_form = 'Draft entries'
    default_fix = 'Supply a draft directory and plain draft values as named in the message, then retry.'


@dataclass(frozen=True)
class DraftEntry:
    entry_id: str
    line_key: str
    value: str
    source_document_id: str
    page: int
    matched_text: str
    confidence: str
    flags: tuple[str, ...]
    form: str
    box: str
    status: str = DRAFT
    reviewer: str = NO_REVIEWER

    def to_dict(self) -> dict:
        out = dict(self.__dict__)
        out["flags"] = list(self.flags)
        return out

    @classmethod
    def from_dict(cls, data: dict) -> "DraftEntry":
        return cls(**{**data, "flags": tuple(data.get("flags", ()))})


@dataclass(frozen=True)
class StageResult:
    return_id: str
    source_document_id: str
    written: tuple[DraftEntry, ...]
    skipped_unmapped: tuple[str, ...]
    replaced: int


def draft_directory(*, data_path: str | Path | None = None, explicit: str | Path | None = None) -> Path:
    """Explicit directory wins. Otherwise use ``<data_path>/draft_entries`` when the data path exists."""
    if explicit is not None:
        return Path(explicit)
    if data_path is not None and Path(data_path).is_dir():
        return Path(data_path) / DRAFT_DIR_NAME
    raise DraftError("no return data path exists; pass an explicit draft directory")


def _entry_id(source_document_id: str, page: int, form: str, box: str) -> str:
    return f"{source_document_id[:16]}:{page}:{form}:{box}"


def _clean_value(value: str) -> str:
    try:
        dec = Decimal(value)
    except (InvalidOperation, TypeError):
        raise DraftError(f"value is not a decimal: {value!r}")
    if not dec.is_finite():
        raise DraftError(f"value is not finite: {value!r}")
    return str(dec)


class DraftStore:
    """JSON store for one return. Every write is atomic (temp file, then replace)."""

    def __init__(self, directory: str | Path, return_id: str):
        if not _RETURN_ID_RE.match(return_id or ""):
            raise DraftError("return_id must be letters, digits, dots, dashes or underscores")
        self.return_id = return_id
        self.directory = Path(directory)
        self.path = self.directory / f"{return_id}.drafts.json"

    def _empty(self) -> dict:
        return {"schema": SCHEMA, "return_id": self.return_id, "drafts": [], "finalized": []}

    def _load(self) -> dict:
        if not self.path.exists():
            return self._empty()
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if data.get("schema") != SCHEMA or data.get("return_id") != self.return_id:
            raise DraftError(f"{self.path.name} is not a draft file for this return")
        return data

    def _save(self, data: dict) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, sort_keys=True)
                fh.write("\n")
            os.replace(tmp, self.path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    @contextmanager
    def locked(self):
        """Hold the file's lock across a read-modify-write, so the window and the assistant server cannot lose each other's changes."""
        self.directory.mkdir(parents=True, exist_ok=True)
        lock = self.directory / f"{self.return_id}.lock"
        deadline = time.monotonic() + LOCK_WAIT_SECONDS
        while True:
            try:
                os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                break
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - lock.stat().st_mtime > LOCK_STALE_SECONDS:
                        lock.unlink(missing_ok=True)  # left behind by a process that died
                        continue
                except OSError:
                    pass
                if time.monotonic() > deadline:
                    raise DraftError("the draft file is in use by another Taxora process; try again")
                time.sleep(0.02)
        try:
            yield
        finally:
            lock.unlink(missing_ok=True)

    def rejected(self) -> list[DraftEntry]:
        return [DraftEntry.from_dict(d) for d in self._load().get("rejected", [])]

    def drafts(self) -> list[DraftEntry]:
        return [DraftEntry.from_dict(d) for d in self._load()["drafts"]]

    def finalized(self) -> list[DraftEntry]:
        return [DraftEntry.from_dict(d) for d in self._load()["finalized"]]


def _exclusive(func):
    @functools.wraps(func)
    def wrapper(store, *args, **kwargs):
        with store.locked():
            return func(store, *args, **kwargs)
    return wrapper


@_exclusive
def stage_report(store: DraftStore, report: IntakeReport) -> StageResult:
    """Write the report's mapped proposals as drafts, replacing this document's earlier drafts only."""
    if not report.sha256:
        raise DraftError("report has no source document id")
    data = store._load()
    done = {d["entry_id"] for d in data["finalized"]}
    kept = [d for d in data["drafts"] if d["source_document_id"] != report.sha256]
    replaced = len(data["drafts"]) - len(kept)

    written: list[DraftEntry] = []
    skipped: list[str] = []
    for prop in report.proposals:
        if prop.target is None:
            skipped.append(f"{prop.form} box {prop.box}: {prop.target_label}")
            continue
        entry = _draft_from(prop, report.sha256)
        # Two candidates with the same page and box on one document get distinct ids, never a silent overwrite.
        base, n = entry.entry_id, 1
        while any(w.entry_id == entry.entry_id for w in written):
            n += 1
            entry = replace(entry, entry_id=f"{base}#{n}")
        if entry.entry_id in done:  # already approved: staging it again would count it twice
            skipped.append(f"{prop.form} box {prop.box}: already approved ({entry.entry_id})")
            continue
        written.append(entry)

    data["drafts"] = kept + [e.to_dict() for e in written]
    store._save(data)
    return StageResult(store.return_id, report.sha256, tuple(written), tuple(skipped), replaced)


def _draft_from(prop: Proposal, source_document_id: str) -> DraftEntry:
    return DraftEntry(
        entry_id=_entry_id(source_document_id, prop.page, prop.form, prop.box),
        line_key=prop.target,
        value=_clean_value(prop.value),
        source_document_id=source_document_id,
        page=prop.page,
        matched_text=prop.source_line,
        confidence=prop.confidence,
        flags=tuple(prop.flags),
        form=prop.form,
        box=prop.box,
    )


@_exclusive
def finalize(store: DraftStore, *, reviewer: str, approvals: Mapping[str, bool]) -> list[DraftEntry]:
    """Finalize the draft entries whose approve flag is True. Entries set to False stay drafts.

    Refuses, with nothing written, when the reviewer is blank or "none", when no approvals are
    given, when an approval flag is not a bool, or when an id is not a current draft.
    """
    name = (reviewer or "").strip()
    if not name or name.lower() == NO_REVIEWER:
        raise DraftError("finalize needs a named human reviewer")
    if not approvals:
        raise DraftError("finalize needs an approve flag for each entry")
    for entry_id, flag in approvals.items():
        if not isinstance(flag, bool):
            raise DraftError(f"approve flag for {entry_id} must be true or false")

    data = store._load()
    by_id = {d["entry_id"]: d for d in data["drafts"]}
    unknown = sorted(set(approvals) - set(by_id))
    if unknown:
        raise DraftError(f"not current drafts: {', '.join(unknown)}")

    approved = [by_id[i] for i, ok in approvals.items() if ok]
    approved_ids = {d["entry_id"] for d in approved}
    # An assistant value is the whole amount for its line. Summing it with any other approved entry would count twice.
    for d in approved:
        others = [o for o in data["finalized"] + approved if o["line_key"] == d["line_key"] and o["entry_id"] != d["entry_id"]]
        clash = [o for o in others if ASSISTANT_FORM in (d["form"], o["form"])]
        if clash:
            raise DraftError(
                f"{d['line_key']}: an AI assistant value is the full amount for the line and cannot be added to other "
                f"approved values. Approve only one, or withdraw/reject the others first: "
                + ", ".join(sorted({o["entry_id"] for o in clash})))
    final_entries = []
    for d in approved:
        final = dict(d, status=FINAL, reviewer=name)
        final_entries.append(final)
    data["drafts"] = [d for d in data["drafts"] if d["entry_id"] not in approved_ids]
    data["finalized"] = data["finalized"] + final_entries
    store._save(data)
    return [DraftEntry.from_dict(d) for d in final_entries]


@_exclusive
def stage_aera(store: DraftStore, proposal: dict, lines: Mapping[str, str]) -> StageResult:
    """Stage a taxora.aera_line_mapping proposal's target totals as drafts.

    ``lines`` maps the proposal's target field to a return line key. A field not in it is reported
    as skipped. Earlier Aera drafts are replaced; approved entries are never changed.
    """
    source = proposal.get("fingerprint")
    if not source or proposal.get("posted") is not False:
        raise DraftError("not an Aera line-mapping proposal")
    data = store._load()
    done = {d["entry_id"] for d in data["finalized"]}
    kept = [d for d in data["drafts"] if d["form"] != AERA_FORM]
    replaced = len(data["drafts"]) - len(kept)
    written: list[DraftEntry] = []
    skipped: list[str] = []
    for target in proposal["target_totals"]:
        field = target["field"]
        line_key = lines.get(field)
        if line_key is None:
            skipped.append(f"{target['form']} {field}: {NO_APPROVABLE_LINE}")
            continue
        entry_id = _entry_id(source, 0, AERA_FORM, field)
        if entry_id in done:
            skipped.append(f"{target['form']} {field}: already approved ({entry_id})")
            continue
        written.append(DraftEntry(
            entry_id=entry_id, line_key=line_key, value=_clean_value(str(target["amount"])),
            source_document_id=source, page=0,
            matched_text="Aera accounts " + ", ".join(map(str, target["account_ids"])),
            confidence="mapped", flags=(), form=AERA_FORM, box=field))
    data["drafts"] = kept + [e.to_dict() for e in written]
    store._save(data)
    return StageResult(store.return_id, source, tuple(written), tuple(skipped), replaced)


@_exclusive
def stage_assistant(store: DraftStore, items: Sequence[Mapping[str, str]]) -> StageResult:
    """Stage an AI assistant's proposed line amounts as drafts. ``items`` are {"line_key", "value", "note"}.

    A new proposal for a line replaces the assistant's earlier draft for it. Nothing approved is changed.
    Which lines and amounts are allowed is the caller's check (taxora.mcp_server.tools).
    """
    if not items:
        raise DraftError("nothing to stage")
    data = store._load()
    done = {d["entry_id"] for d in data["finalized"]}
    written: list[DraftEntry] = []
    skipped: list[str] = []
    for item in items:
        line_key, value = item["line_key"], _clean_value(item["value"])
        source = hashlib.sha256("|".join(("assistant", store.return_id, line_key, value, item["note"])).encode()).hexdigest()
        entry_id = _entry_id(source, 0, ASSISTANT_FORM, line_key)
        if entry_id in done:
            skipped.append(f"{line_key}: this exact proposal is already approved")
            continue
        written.append(DraftEntry(
            entry_id=entry_id, line_key=line_key, value=value, source_document_id=source, page=0,
            matched_text=item["note"], confidence="assistant", flags=(ASSISTANT_FLAG,),
            form=ASSISTANT_FORM, box=line_key))
    lines = {e.line_key for e in written}
    kept = [d for d in data["drafts"] if not (d["form"] == ASSISTANT_FORM and d["line_key"] in lines)]
    replaced = len(data["drafts"]) - len(kept)
    data["drafts"] = kept + [e.to_dict() for e in written]
    store._save(data)
    return StageResult(store.return_id, "", tuple(written), tuple(skipped), replaced)


@_exclusive
def _move(store: DraftStore, source_key: str, *, reviewer: str, entry_ids: Sequence[str]) -> list[DraftEntry]:
    name = (reviewer or "").strip()
    if not name or name.lower() == NO_REVIEWER:
        raise DraftError("a named human reviewer is required")
    if not entry_ids:
        raise DraftError("name at least one entry")
    data = store._load()
    by_id = {d["entry_id"]: d for d in data[source_key]}
    unknown = sorted(set(entry_ids) - set(by_id))
    if unknown:
        raise DraftError(f"not in {source_key}: {', '.join(unknown)}")
    moved = [dict(by_id[i], status=REJECTED, reviewer=name) for i in dict.fromkeys(entry_ids)]
    data[source_key] = [d for d in data[source_key] if d["entry_id"] not in set(entry_ids)]
    data["rejected"] = data.get("rejected", []) + moved
    store._save(data)
    return [DraftEntry.from_dict(d) for d in moved]


def reject(store: DraftStore, *, reviewer: str, entry_ids: Sequence[str]) -> list[DraftEntry]:
    """Remove drafts from the queue, keeping a record. All-or-nothing."""
    return _move(store, "drafts", reviewer=reviewer, entry_ids=entry_ids)


def revoke(store: DraftStore, *, reviewer: str, entry_ids: Sequence[str]) -> list[DraftEntry]:
    """Withdraw an earlier approval. The return changes only when approved_inputs.apply runs."""
    return _move(store, "finalized", reviewer=reviewer, entry_ids=entry_ids)


@runtime_checkable
class VisionExtractor(Protocol):
    """Pluggable extractor for a future vision model. It returns proposals only; it never writes."""

    name: str

    def available(self) -> bool: ...

    def propose(self, path: Path) -> Sequence[Proposal]: ...


class DisabledVisionExtractor:
    name = "disabled"

    def available(self) -> bool:
        return False

    def propose(self, path: Path) -> Sequence[Proposal]:
        raise DraftError("no vision extractor is configured")


def propose_with(extractor: VisionExtractor, path: str | Path) -> list[Proposal]:
    """Run an extractor only when it reports itself available. Never writes a draft."""
    if not extractor.available():
        raise DraftError(f"extractor {extractor.name!r} is not available")
    return list(extractor.propose(Path(path)))
