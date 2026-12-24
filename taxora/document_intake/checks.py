"""Identity, tax-year and duplicate checks. These only flag; they never change values."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from .extractor import Issue
from .text_source import PageText

TAX_YEAR_RE = re.compile(r"\b(?:tax\s+year|calendar\s+year|for\s+calendar\s+year)\s*[:\-]?\s*(20\d{2})\b", re.IGNORECASE)
TIN_RE = re.compile(r"\b(\d{3}-\d{2}-\d{4}|\d{2}-\d{7})\b")


@dataclass(frozen=True)
class ReturnContext:
    """What the selected return says about itself. ``taxpayer_tins`` are digits only."""

    tax_year: int
    taxpayer_tins: frozenset[str]
    payer_tins: frozenset[str] | None = None  # None: payer list not supplied, payer check skipped


def digits(tin: str) -> str:
    return re.sub(r"\D", "", tin)


def find_tax_years(text: str) -> set[int]:
    return {int(m.group(1)) for m in TAX_YEAR_RE.finditer(text)}


def find_identifiers(text: str) -> tuple[list[str], list[str]]:
    """Return (recipient digits, payer digits) from lines that name the party and show a TIN."""
    recipients: list[str] = []
    payers: list[str] = []
    for line in text.splitlines():
        low = line.lower()
        tins = [digits(t) for t in TIN_RE.findall(line)]
        if not tins:
            continue
        if "recipient" in low or "employee" in low:
            recipients.extend(t for t in tins if t not in recipients)
        elif "payer" in low or "employer" in low:
            payers.extend(t for t in tins if t not in payers)
    return recipients, payers


def identity_and_year_issues(pages: list[PageText], ctx: ReturnContext) -> list[Issue]:
    text = "\n".join(p.text for p in pages if p.source != "refused")
    issues: list[Issue] = []
    years = find_tax_years(text)
    if not years:
        issues.append(Issue("tax_year_missing", "tax year not found on the document; confirm before use"))
    elif years != {ctx.tax_year}:
        found = ", ".join(str(y) for y in sorted(years))
        issues.append(Issue("tax_year_mismatch",
                            f"document tax year {found} does not match selected return {ctx.tax_year}"))
    recipients, payers = find_identifiers(text)
    if not recipients:
        issues.append(Issue("recipient_id_missing", "recipient / employee identifier not readable"))
    elif any(r not in ctx.taxpayer_tins for r in recipients):
        issues.append(Issue("identity_mismatch",
                            "recipient / employee identifier does not match the taxpayer on the selected return"))
    if ctx.payer_tins is not None:
        if not payers:
            issues.append(Issue("payer_id_missing", "payer / employer identifier not readable"))
        elif any(p not in ctx.payer_tins for p in payers):
            issues.append(Issue("payer_mismatch",
                                "payer / employer identifier is not one listed for the selected return"))
    return issues


def duplicate_issue(sha256: str, known_sha256: Iterable[str]) -> Issue | None:
    if sha256 in set(known_sha256):
        return Issue("duplicate_document", f"document hash {sha256[:12]} was already imported")
    return None
