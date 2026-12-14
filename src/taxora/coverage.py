"""Rule coverage registry and the filing gate.

Taxora must never produce a filing for something it does not support
(MASTER_PLAN.md: "separate rule coverage registry per year/jurisdiction/form
and no unsupported filing"). Every (tax year, jurisdiction, form) starts as
``UNSUPPORTED`` unless a coverage entry says otherwise, and each level above
``IN_DEVELOPMENT`` must cite evidence.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from enum import IntEnum
from typing import Iterable

from .diagnostics import Diagnostic, Severity
from .years import validate_jurisdiction, validate_tax_year

__all__ = ["CoverageLevel", "CoverageEntry", "CoverageRegistry", "FilingMode", "CoverageError"]

_FORM = re.compile(r"^[A-Z0-9][A-Z0-9 ().-]{0,39}$")


class CoverageError(ValueError):
    pass


class CoverageLevel(IntEnum):
    UNSUPPORTED = 0
    IN_DEVELOPMENT = 10  # work started, results must not be relied on
    CALCULATES = 20  # computes; not yet independently validated
    VALIDATED = 30  # matches official examples / independent tests; paper filing allowed
    EFILE_APPROVED = 40  # passed IRS/state assurance testing; e-file allowed


class FilingMode(IntEnum):
    PREVIEW = 0
    PAPER = 1
    EFILE = 2


_REQUIRED_FOR = {FilingMode.PREVIEW: CoverageLevel.CALCULATES,
                 FilingMode.PAPER: CoverageLevel.VALIDATED,
                 FilingMode.EFILE: CoverageLevel.EFILE_APPROVED}


@dataclass(frozen=True)
class CoverageEntry:
    year: int
    jurisdiction: str
    form: str
    level: CoverageLevel
    evidence: tuple[str, ...] = ()  # test ids, official sources, assurance-test acceptance refs
    notes: str = ""

    def __post_init__(self) -> None:
        validate_tax_year(self.year)
        validate_jurisdiction(self.jurisdiction)
        if not _FORM.match(self.form):
            raise CoverageError(f"invalid form identifier {self.form!r}")
        object.__setattr__(self, "level", CoverageLevel(self.level))
        object.__setattr__(self, "evidence", tuple(self.evidence))
        if self.level >= CoverageLevel.CALCULATES and not self.evidence:
            raise CoverageError(f"{self.key}: level {self.level.name} requires evidence")

    @property
    def key(self) -> tuple[int, str, str]:
        return (self.year, self.jurisdiction, self.form)


class CoverageRegistry:
    def __init__(self, entries: Iterable[CoverageEntry] = ()) -> None:
        self._entries: dict[tuple[int, str, str], CoverageEntry] = {}
        for e in entries:
            self.set(e)

    def set(self, entry: CoverageEntry) -> None:
        self._entries[entry.key] = entry

    def level(self, year: int, jurisdiction: str, form: str) -> CoverageLevel:
        e = self._entries.get((year, jurisdiction, form))
        return e.level if e else CoverageLevel.UNSUPPORTED

    def check(self, year: int, forms: Iterable[tuple[str, str]], mode: FilingMode) -> list[Diagnostic]:
        """Return CRITICAL diagnostics for every (jurisdiction, form) below the
        level ``mode`` requires. An empty list means coverage allows it."""
        needed = _REQUIRED_FOR[FilingMode(mode)]
        out = []
        for jurisdiction, form in forms:
            have = self.level(year, jurisdiction, form)
            if have < needed:
                out.append(Diagnostic(
                    code="COVERAGE",
                    severity=Severity.CRITICAL,
                    message=f"{jurisdiction} {form} for {year} is {have.name}; {FilingMode(mode).name} needs {needed.name}",
                    target=f"{jurisdiction}/{form}",
                ))
        return out

    def summary(self) -> dict[str, int]:
        counts = {lvl.name: 0 for lvl in CoverageLevel}
        for e in self._entries.values():
            counts[e.level.name] += 1
        return counts

    def to_json(self) -> list[dict]:
        return [
            {"year": e.year, "jurisdiction": e.jurisdiction, "form": e.form, "level": e.level.name,
             "evidence": list(e.evidence), "notes": e.notes}
            for e in sorted(self._entries.values(), key=lambda e: e.key)
        ]

    @classmethod
    def from_json(cls, data: list[dict]) -> "CoverageRegistry":
        return cls(CoverageEntry(d["year"], d["jurisdiction"], d["form"], CoverageLevel[d["level"]],
                                 tuple(d.get("evidence", ())), d.get("notes", "")) for d in data)

    @classmethod
    def load(cls, path) -> "CoverageRegistry":
        with open(path, encoding="utf-8") as fh:
            return cls.from_json(json.load(fh))
