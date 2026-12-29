"""Append-only audit history with a SHA-256 hash chain.

Each entry commits to the previous entry hash, so edits and removals are detected by
verify(). Records are plain values; this module does not persist them.
"""
from taxora.diagnostics import DiagnosticError
from dataclasses import dataclass
import hashlib


class AuditError(DiagnosticError):
    default_form = 'Audit history'
    default_fix = 'Supply an actor and an action for the audit entry, then retry.'
    pass


@dataclass(frozen=True)
class AuditEntry:
    sequence: int
    actor: str
    action: str
    detail: str
    previous_hash: str
    entry_hash: str


def _digest(sequence, actor, action, detail, previous_hash):
    text = "\x1f".join([str(sequence), actor, action, detail, previous_hash])
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class AuditLog:
    GENESIS = "0" * 64

    def __init__(self):
        self.entries = []

    def append(self, actor: str, action: str, detail: str) -> AuditEntry:
        if not actor or not actor.strip() or not action or not action.strip():
            raise AuditError("Audit entries need an actor and an action.")
        previous = self.entries[-1].entry_hash if self.entries else self.GENESIS
        seq = len(self.entries) + 1
        entry = AuditEntry(seq, actor, action, detail, previous,
                           _digest(seq, actor, action, detail, previous))
        self.entries.append(entry)
        return entry

    def verify(self) -> bool:
        previous = self.GENESIS
        for index, e in enumerate(self.entries, start=1):
            if e.sequence != index or e.previous_hash != previous:
                return False
            if e.entry_hash != _digest(e.sequence, e.actor, e.action, e.detail, e.previous_hash):
                return False
            previous = e.entry_hash
        return True
