"""Aera → Taxora v1 import (see INTEGRATION_SPEC.md and docs/AERA_TAXORA_V1.md).

Rules enforced here:

* validate before posting — an export with any CRITICAL or ERROR diagnostic
  is not imported;
* exact money only — JSON floats are rejected at parse time;
* the trial balance must balance, and account splits must reconcile;
* adjusting journal entries (AJEs) post to the books only once approved;
* tax-only adjustments live beside the books and never change them;
* imports are idempotent by content hash; a changed export with the same
  export id must be explicitly marked as superseding the earlier one;
* secrets are never accepted in an export.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable

from ..diagnostics import Diagnostic, DiagnosticReport, Severity
from ..money import Money, MoneyError
from ..years import FIRST_SUPPORTED_YEAR

__all__ = ["SCHEMA", "SCHEMA_VERSION", "AeraError", "parse_export", "validate_export", "content_hash",
           "book_balances", "TaxAdjustment", "tax_balances", "import_export"]

SCHEMA = "aera-taxora"
SCHEMA_VERSION = "1.0"
BASES = {"cash", "accrual", "modified_cash", "tax"}
TRIP_PURPOSES = {"business", "personal", "commuting", "other"}
_SECRET_KEY = re.compile(r"(pass(word)?|secret|token|api[_-]?key|private[_-]?key|credential)", re.I)


class AeraError(ValueError):
    pass


def _reject_float(text: str) -> Any:
    raise AeraError(f"JSON number {text} is not allowed; amounts must be strings")


def parse_export(raw: bytes | str) -> dict:
    """Parse export JSON, rejecting floats so no amount is ever rounded."""
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    return json.loads(raw, parse_float=_reject_float)


def content_hash(export: dict) -> str:
    blob = json.dumps(export, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(blob).hexdigest()


# ----------------------------------------------------------------- helpers
class _V:
    def __init__(self) -> None:
        self.report = DiagnosticReport()

    def add(self, sev: Severity, code: str, msg: str, target: str = "") -> None:
        self.report.add(Diagnostic(code, sev, msg, target))

    def money(self, value: Any, target: str, *, required: bool = True) -> Money | None:
        if value is None:
            if required:
                self.add(Severity.CRITICAL, "AERA_MISSING", f"{target} is required", target)
            return None
        if not isinstance(value, str):
            self.add(Severity.CRITICAL, "AERA_AMOUNT", f"{target} must be a decimal string", target)
            return None
        try:
            return Money(value)
        except MoneyError:
            self.add(Severity.CRITICAL, "AERA_AMOUNT", f"{target} is not an amount: {value!r}", target)
            return None

    def day(self, value: Any, target: str, *, required: bool = True) -> date | None:
        if value is None:
            if required:
                self.add(Severity.CRITICAL, "AERA_MISSING", f"{target} is required", target)
            return None
        try:
            return date.fromisoformat(value)
        except (TypeError, ValueError):
            self.add(Severity.CRITICAL, "AERA_DATE", f"{target} must be YYYY-MM-DD", target)
            return None

    def unique(self, items: Iterable[dict], key: str, where: str) -> None:
        seen = set()
        for i, item in enumerate(items):
            v = item.get(key)
            if not v:
                self.add(Severity.CRITICAL, "AERA_MISSING", f"{where}[{i}].{key} is required", f"{where}[{i}]")
            elif v in seen:
                self.add(Severity.CRITICAL, "AERA_DUPLICATE_ID", f"duplicate {key} {v} in {where}", f"{where}/{v}")
            seen.add(v)


def _find_secrets(obj: Any, path: str, v: _V) -> None:
    if isinstance(obj, dict):
        for k, val in obj.items():
            if _SECRET_KEY.search(k):
                v.add(Severity.CRITICAL, "AERA_SECRET", f"field {path}.{k} looks like a secret; exports must not carry secrets", f"{path}.{k}")
            _find_secrets(val, f"{path}.{k}", v)
    elif isinstance(obj, list):
        for i, val in enumerate(obj):
            _find_secrets(val, f"{path}[{i}]", v)


# --------------------------------------------------------------- validation
def validate_export(export: dict) -> DiagnosticReport:
    v = _V()
    if export.get("schema") != SCHEMA or export.get("schema_version") != SCHEMA_VERSION:
        v.add(Severity.CRITICAL, "AERA_SCHEMA", f"expected {SCHEMA} {SCHEMA_VERSION}")
        return v.report
    _find_secrets(export, "$", v)
    for f in ("export_id", "exported_at", "company", "tax_year", "period", "currency", "accounting_basis", "trial_balance"):
        if f not in export:
            v.add(Severity.CRITICAL, "AERA_MISSING", f"{f} is required", f)
    if v.report.blockers():
        return v.report

    company = export["company"]
    if not company.get("company_id"):
        v.add(Severity.CRITICAL, "AERA_MISSING", "company.company_id is required", "company")
    year = export["tax_year"]
    if not isinstance(year, int) or year < FIRST_SUPPORTED_YEAR:
        v.add(Severity.CRITICAL, "AERA_YEAR", f"tax_year must be {FIRST_SUPPORTED_YEAR} or later", "tax_year")
    currency = export["currency"]
    if currency != "USD":
        v.add(Severity.CRITICAL, "AERA_CURRENCY", "only USD exports are supported", "currency")
    if export["accounting_basis"] not in BASES:
        v.add(Severity.CRITICAL, "AERA_BASIS", f"accounting_basis must be one of {sorted(BASES)}", "accounting_basis")
    start = v.day(export["period"].get("start"), "period.start")
    end = v.day(export["period"].get("end"), "period.end")
    if start and end:
        if end <= start:
            v.add(Severity.CRITICAL, "AERA_PERIOD", "period.end must be after period.start", "period")
        elif (end - start).days > 366:
            v.add(Severity.CRITICAL, "AERA_PERIOD", "period longer than one year", "period")
        elif (end - start).days < 364:
            v.add(Severity.WARNING, "AERA_SHORT_YEAR", "period is shorter than a year; confirm a short-year return", "period")
        if isinstance(year, int) and end.year != year and not (end.year == year + 1 and end.month < 12):
            v.add(Severity.ERROR, "AERA_PERIOD_YEAR", f"period ending {end} does not fall in tax year {year}", "period")

    # trial balance
    tb = export["trial_balance"]
    v.unique(tb, "account_id", "trial_balance")
    total_dr, total_cr = Money(0), Money(0)
    for acct in tb:
        aid = acct.get("account_id", "?")
        t = f"trial_balance/{aid}"
        dr = v.money(acct.get("debit", "0"), f"{t}.debit")
        cr = v.money(acct.get("credit", "0"), f"{t}.credit")
        if dr is None or cr is None:
            continue
        if dr < 0 or cr < 0:
            v.add(Severity.CRITICAL, "AERA_AMOUNT", f"{t}: debit and credit must not be negative", t)
        total_dr, total_cr = total_dr + dr, total_cr + cr
        if not acct.get("tax_mapping"):
            v.add(Severity.ERROR, "AERA_UNMAPPED", f"account {aid} has no tax mapping", t)
        splits = acct.get("splits") or []
        if splits:
            v.unique(splits, "split_id", f"{t}.splits")
            amounts = [v.money(s.get("amount"), f"{t}.splits.{s.get('split_id')}") for s in splits]
            if all(a is not None for a in amounts) and Money.sum(amounts) != dr - cr:
                v.add(Severity.CRITICAL, "AERA_SPLITS", f"splits for {aid} total {Money.sum(amounts)} but the account nets {dr - cr}", t)
        if not acct.get("source_hash"):
            v.add(Severity.WARNING, "AERA_NO_SOURCE", f"account {aid} has no source hash", t)
    if total_dr != total_cr:
        v.add(Severity.CRITICAL, "AERA_OUT_OF_BALANCE", f"trial balance debits {total_dr} != credits {total_cr}", "trial_balance")
    accounts = {a.get("account_id") for a in tb}

    # adjusting entries
    ajes = export.get("adjusting_entries", [])
    v.unique(ajes, "aje_id", "adjusting_entries")
    for aje in ajes:
        t = f"adjusting_entries/{aje.get('aje_id')}"
        dr = cr = Money(0)
        for i, line in enumerate(aje.get("lines", [])):
            if line.get("account_id") not in accounts:
                v.add(Severity.CRITICAL, "AERA_AJE_ACCOUNT", f"{t} line {i} uses unknown account", t)
            dr += v.money(line.get("debit", "0"), f"{t}[{i}].debit") or Money(0)
            cr += v.money(line.get("credit", "0"), f"{t}[{i}].credit") or Money(0)
        if dr != cr:
            v.add(Severity.CRITICAL, "AERA_AJE_BALANCE", f"{t} does not balance ({dr} vs {cr})", t)
        if aje.get("approved") is True and not aje.get("approved_by"):
            v.add(Severity.CRITICAL, "AERA_AJE_APPROVER", f"{t} is approved without an approver", t)
        if aje.get("approved") is not True:
            v.add(Severity.INFO, "AERA_AJE_PENDING", f"{t} is not approved and will not be posted", t)

    # ownership
    owners = export.get("ownership", [])
    for i, o in enumerate(owners):
        t = f"ownership[{i}]"
        try:
            pct = Decimal(o.get("percent", ""))
        except (InvalidOperation, TypeError):
            v.add(Severity.CRITICAL, "AERA_OWNERSHIP", f"{t}.percent must be a decimal string", t)
            continue
        if not (0 < pct <= 100):
            v.add(Severity.CRITICAL, "AERA_OWNERSHIP", f"{t}.percent must be between 0 and 100", t)
        v.day(o.get("effective_from"), f"{t}.effective_from")
        v.day(o.get("effective_to"), f"{t}.effective_to", required=False)
    if owners and end:
        active = [o for o in owners if _active_on(o, end)]
        try:
            total = sum((Decimal(o["percent"]) for o in active), Decimal(0))
        except (InvalidOperation, KeyError, TypeError):
            total = None
        if total is not None and total != 100:
            v.add(Severity.ERROR, "AERA_OWNERSHIP_TOTAL", f"ownership on {end} totals {total}%, not 100%", "ownership")

    # assets
    assets = export.get("assets", [])
    v.unique(assets, "asset_id", "assets")
    for a in assets:
        t = f"assets/{a.get('asset_id')}"
        acquired = v.day(a.get("acquired"), f"{t}.acquired")
        pis = v.day(a.get("placed_in_service"), f"{t}.placed_in_service", required=bool(a.get("depreciable")))
        disposed = v.day(a.get("disposed"), f"{t}.disposed", required=False)
        if not isinstance(a.get("depreciable"), bool):
            v.add(Severity.CRITICAL, "AERA_ASSET", f"{t}.depreciable must be true or false", t)
        cost = v.money(a.get("cost"), f"{t}.cost")
        v.money(a.get("book_basis"), f"{t}.book_basis")
        v.money(a.get("tax_basis"), f"{t}.tax_basis")
        if cost is not None and cost < 0:
            v.add(Severity.CRITICAL, "AERA_ASSET", f"{t}.cost must not be negative", t)
        if acquired and pis and pis < acquired:
            v.add(Severity.CRITICAL, "AERA_ASSET_DATES", f"{t} placed in service before it was acquired", t)
        if pis and disposed and disposed < pis:
            v.add(Severity.CRITICAL, "AERA_ASSET_DATES", f"{t} disposed before it was placed in service", t)
        try:
            use = Decimal(a.get("business_use_percent", "100"))
            if not (0 <= use <= 100):
                raise InvalidOperation
        except (InvalidOperation, TypeError):
            v.add(Severity.CRITICAL, "AERA_ASSET", f"{t}.business_use_percent must be 0-100", t)

    # vehicles
    for veh in export.get("vehicles", []):
        t = f"vehicles/{veh.get('vehicle_id')}"
        business_miles = Decimal(0)
        for i, trip in enumerate(veh.get("trips", [])):
            if trip.get("purpose") not in TRIP_PURPOSES:
                v.add(Severity.CRITICAL, "AERA_TRIP", f"{t}.trips[{i}].purpose must be one of {sorted(TRIP_PURPOSES)}", t)
            v.day(trip.get("date"), f"{t}.trips[{i}].date")
            try:
                miles = Decimal(trip.get("miles", ""))
                if miles < 0:
                    raise InvalidOperation
            except (InvalidOperation, TypeError):
                v.add(Severity.CRITICAL, "AERA_TRIP", f"{t}.trips[{i}].miles must be a non-negative decimal string", t)
                continue
            if trip.get("purpose") == "business":
                business_miles += miles
                if not trip.get("evidence"):
                    v.add(Severity.WARNING, "AERA_TRIP_EVIDENCE", f"{t}.trips[{i}] business trip has no evidence reference", t)
        for i, exp in enumerate(veh.get("actual_expenses", [])):
            v.money(exp.get("amount"), f"{t}.actual_expenses[{i}].amount")
            if not exp.get("evidence"):
                v.add(Severity.WARNING, "AERA_EXPENSE_EVIDENCE", f"{t}.actual_expenses[{i}] has no evidence reference", t)

    # payroll (summary-level checks only)
    for i, p in enumerate(export.get("payroll", [])):
        t = f"payroll[{i}]"
        gross = v.money(p.get("gross_wages"), f"{t}.gross_wages")
        if gross is not None and gross < 0:
            v.add(Severity.CRITICAL, "AERA_PAYROLL", f"{t}.gross_wages must not be negative", t)
    return v.report


def _active_on(owner: dict, day: date) -> bool:
    try:
        start = date.fromisoformat(owner["effective_from"])
        end = date.fromisoformat(owner["effective_to"]) if owner.get("effective_to") else None
    except (KeyError, TypeError, ValueError):
        return False
    return start <= day and (end is None or day <= end)


# --------------------------------------------------------------- balances
def book_balances(export: dict, *, include_approved_ajes: bool = True) -> dict[str, Money]:
    """Net (debit − credit) per account, plus approved AJEs only."""
    bal = {a["account_id"]: Money(a.get("debit", "0")) - Money(a.get("credit", "0")) for a in export["trial_balance"]}
    if include_approved_ajes:
        for aje in export.get("adjusting_entries", []):
            if aje.get("approved") is True:
                for line in aje.get("lines", []):
                    bal[line["account_id"]] += Money(line.get("debit", "0")) - Money(line.get("credit", "0"))
    return bal


@dataclass(frozen=True)
class TaxAdjustment:
    """A tax-only adjustment. It changes tax balances and never the books."""

    adjustment_id: str
    account_id: str
    amount: Money  # positive = debit
    kind: str  # "permanent" | "temporary"
    reason: str
    citation: str = ""

    def __post_init__(self) -> None:
        if self.kind not in {"permanent", "temporary"}:
            raise AeraError("tax adjustment kind must be permanent or temporary")
        if len(self.reason.strip()) < 10:
            raise AeraError("tax adjustments need a written reason")


def tax_balances(books: dict[str, Money], adjustments: Iterable[TaxAdjustment]) -> dict[str, Money]:
    out = dict(books)  # copy: the books are never mutated
    for adj in adjustments:
        if adj.account_id not in out:
            raise AeraError(f"tax adjustment {adj.adjustment_id} uses unknown account {adj.account_id}")
        out[adj.account_id] = out[adj.account_id] + adj.amount
    return out


# ------------------------------------------------------------------ import
def import_export(store, export: dict, *, author: str, supersedes: str | None = None) -> tuple[str, bool]:
    """Validate and record an export in a :class:`~taxora.store.TaxoraFile`.

    Returns ``(key, created)``. Re-importing identical content is a no-op.
    A different export with an export id already imported needs
    ``supersedes`` set to that export id.
    """
    report = validate_export(export)
    if not report.is_fileable():
        codes = ", ".join(sorted({d.code for d in report.blockers()}))
        raise AeraError(f"export failed validation: {codes}")
    digest = content_hash(export)
    key = f"{export['tax_year']}/{digest[:32]}"
    if store.latest_version("aera_import", key):
        return key, False
    for existing in store.keys("aera_import"):
        prior = store.load("aera_import", existing)
        if prior["export_id"] == export["export_id"] and supersedes != export["export_id"]:
            raise AeraError(f"export {export['export_id']} was already imported with different content; "
                            "confirm it supersedes the earlier import")
    record = {
        "export_id": export["export_id"],
        "content_hash": digest,
        "supersedes": supersedes,
        "export": export,
        "warnings": [d.to_json() for d in report.diagnostics if d.severity < Severity.ERROR],
    }
    store.save("aera_import", key, record, author=author, note=f"Aera export {export['export_id']}")
    return key, True
