"""Supporting statements built from mapped lines.

A statement lists the accounts and splits behind a return line, so the
detail travels with the return. Which lines need a statement, and the
statement's title, come from the form's year package; this module builds
the statement from the mapping and proves its total equals the line.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Iterable, Mapping

from .diagnostics import Diagnostic, Severity
from .mapping import MappedLine
from .money import Money

__all__ = ["StatementRequirement", "StatementRow", "Statement", "build_statements"]


@dataclass(frozen=True)
class StatementRequirement:
    line_code: str
    title: str
    citation: str
    always: bool = False  # build even when the line is zero


@dataclass(frozen=True)
class StatementRow:
    description: str
    account_id: str
    split_id: str | None
    amount: Money


@dataclass(frozen=True)
class Statement:
    number: int
    title: str
    line_code: str
    rows: tuple[StatementRow, ...]
    total: Money
    citation: str

    def fingerprint(self) -> str:
        blob = json.dumps({"line": self.line_code, "rows": [(r.account_id, r.split_id, str(r.amount)) for r in self.rows],
                           "total": str(self.total)}, sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()


def build_statements(mapped: Mapping[str, MappedLine], requirements: Iterable[StatementRequirement],
                     account_names: Mapping[str, str] | None = None) -> tuple[list[Statement], list[Diagnostic]]:
    names = account_names or {}
    statements: list[Statement] = []
    diags: list[Diagnostic] = []
    number = 0
    for req in requirements:
        line = mapped.get(req.line_code)
        if line is None or (line.amount == Money(0) and not req.always):
            continue
        rows = tuple(sorted((StatementRow(names.get(acct, acct), acct, split, amount)
                             for acct, split, amount in line.sources if amount != Money(0)),
                            key=lambda r: (r.account_id, r.split_id or "")))
        total = Money.sum(r.amount for r in rows)
        if total != line.amount:
            diags.append(Diagnostic("STMT_TOTAL_MISMATCH", Severity.CRITICAL,
                                    f"Statement for {req.line_code} totals {total} but the line is {line.amount}.",
                                    f"lines/{req.line_code}"))
            continue
        number += 1
        statements.append(Statement(number, req.title, req.line_code, rows, total, req.citation))
    return statements, diags
