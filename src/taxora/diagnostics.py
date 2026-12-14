"""Return diagnostics, critical blockers and documented overrides.

Severity ladder:

* ``CRITICAL`` — blocks filing; can never be overridden (e.g. unsupported
  form, missing required identity, out-of-balance trial balance).
* ``ERROR`` — blocks filing unless overridden with a written reason by the
  preparer *and* approved by a reviewer.
* ``WARNING`` / ``INFO`` — never block; shown for review.

Overrides are documented records, never silent edits.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
from typing import Iterable

__all__ = ["Severity", "Diagnostic", "Override", "DiagnosticReport", "DiagnosticError"]


class DiagnosticError(ValueError):
    pass


class Severity(IntEnum):
    INFO = 10
    WARNING = 20
    ERROR = 30
    CRITICAL = 40


@dataclass(frozen=True)
class Diagnostic:
    code: str
    severity: Severity
    message: str
    target: str = ""  # node/field path the diagnostic is about, e.g. "US/1065/L1a"
    citation: str = ""  # authoritative source, e.g. "IRC §6031; 2023 Form 1065 instructions p.12"

    @property
    def key(self) -> tuple[str, str]:
        return (self.code, self.target)

    def to_json(self) -> dict:
        return {"code": self.code, "severity": self.severity.name, "message": self.message,
                "target": self.target, "citation": self.citation}


@dataclass(frozen=True)
class Override:
    code: str
    target: str
    reason: str
    preparer: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    reviewer: str | None = None
    approved_at: str | None = None

    def __post_init__(self) -> None:
        if len((self.reason or "").strip()) < 10:
            raise DiagnosticError("an override needs a written reason of at least 10 characters")
        if not (self.preparer or "").strip():
            raise DiagnosticError("an override needs the preparer's identity")

    @property
    def key(self) -> tuple[str, str]:
        return (self.code, self.target)

    @property
    def approved(self) -> bool:
        return bool(self.reviewer and self.approved_at)

    def approve(self, reviewer: str) -> "Override":
        if not (reviewer or "").strip():
            raise DiagnosticError("reviewer identity required")
        if reviewer.strip() == self.preparer.strip():
            raise DiagnosticError("the reviewer must be a different person from the preparer")
        return Override(self.code, self.target, self.reason, self.preparer, self.created_at,
                        reviewer, datetime.now(timezone.utc).isoformat())


class DiagnosticReport:
    def __init__(self, diagnostics: Iterable[Diagnostic] = (), overrides: Iterable[Override] = ()) -> None:
        self.diagnostics: list[Diagnostic] = []
        self.overrides: dict[tuple[str, str], Override] = {}
        for d in diagnostics:
            self.add(d)
        for o in overrides:
            self.add_override(o)

    def add(self, diagnostic: Diagnostic) -> None:
        if diagnostic.key not in {d.key for d in self.diagnostics}:
            self.diagnostics.append(diagnostic)

    def extend(self, diagnostics: Iterable[Diagnostic]) -> None:
        for d in diagnostics:
            self.add(d)

    def add_override(self, override: Override) -> None:
        matches = [d for d in self.diagnostics if d.key == override.key]
        if matches and matches[0].severity is Severity.CRITICAL:
            raise DiagnosticError(f"critical diagnostic {override.code} cannot be overridden")
        self.overrides[override.key] = override

    def blockers(self) -> list[Diagnostic]:
        out = []
        for d in self.diagnostics:
            if d.severity is Severity.CRITICAL:
                out.append(d)
            elif d.severity is Severity.ERROR:
                o = self.overrides.get(d.key)
                if o is None or not o.approved:
                    out.append(d)
        return sorted(out, key=lambda d: (-d.severity, d.code, d.target))

    def is_fileable(self) -> bool:
        return not self.blockers()

    def by_severity(self, severity: Severity) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity is severity]

    def to_json(self) -> dict:
        return {
            "diagnostics": [d.to_json() for d in sorted(self.diagnostics, key=lambda d: (-d.severity, d.code, d.target))],
            "overrides": [vars(o) for o in self.overrides.values()],
            "blockers": [d.code for d in self.blockers()],
        }
