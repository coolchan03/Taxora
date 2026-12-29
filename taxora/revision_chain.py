"""Append-only revision hash chain and atomic file replacement.

Each revision entry commits to the previous entry's hash, so edits, removals
and reordering are detected by verify_chain. Synthetic data only; no
encryption is provided here (see COMPLETION_CHECKLIST item 13.2).
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

import copy
import hashlib
import json
import os
from pathlib import Path
from .diagnostics import refuse

GENESIS = "0" * 64

_FIELDS = ("tax_year", "revision", "digest", "saved_at")


class ChainError(DiagnosticError):
    """The revision chain is broken or an entry is malformed."""
    default_form = 'Revision chain'
    default_fix = 'Restore the broken revision chain entry named in the message before continuing.'


def _entry_hash(prev_hash: str, snapshot: dict) -> str:
    body = json.dumps(
        {"prev_hash": prev_hash, **{key: snapshot[key] for key in _FIELDS}},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    )
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def append_entry(prev_hash: str, snapshot: dict) -> dict:
    """Return a new chain entry for snapshot, linked to prev_hash."""
    if type(snapshot) is not dict or any(key not in snapshot for key in _FIELDS):
        raise refuse('Revision Chain', 'n/a', "Snapshot must carry tax_year, revision, digest and saved_at.", "Snapshot must carry tax_year, revision, digest and saved_at.")
    revision = snapshot["revision"]
    if type(revision) is not int or revision < 1:
        raise refuse('Revision Chain', 'n/a', "Revision numbers start at one.", "Revision numbers start at one.")
    if type(prev_hash) is not str or len(prev_hash) != 64:
        raise refuse('Revision Chain', 'n/a', "Previous hash must be a 64-character digest.", "Previous hash must be a 64-character digest.")
    entry = {key: copy.deepcopy(snapshot[key]) for key in _FIELDS}
    entry["prev_hash"] = prev_hash
    entry["hash"] = _entry_hash(prev_hash, entry)
    return entry


def verify_chain(entries: list[dict]) -> int:
    """Return the number of verified entries, or raise ChainError."""
    prev = GENESIS
    for index, entry in enumerate(entries, start=1):
        if type(entry) is not dict or entry.get("prev_hash") != prev:
            raise ChainError(f"Revision chain broken at entry {index}.")
        if entry.get("revision") != index:
            raise ChainError(f"Revision numbers are not contiguous at entry {index}.")
        expected = _entry_hash(prev, entry)
        if entry.get("hash") != expected:
            raise ChainError(f"Revision entry {index} was altered.")
        prev = expected
    return len(entries)


def atomic_write_bytes(path, payload: bytes) -> Path:
    """Write payload via temp file, fsync, and atomic replace."""
    if type(payload) is not bytes:
        raise TypeError("Payload must be bytes.")
    target = Path(path)
    temp = target.with_name(target.name + ".tmp")
    descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, target)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise
    return target
