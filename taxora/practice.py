"""Headless practice-management model for a tax preparation firm.

This module covers the day-to-day desk around a return: workflow status,
preparer/reviewer assignment, due dates and extensions, document requests,
billing and AR aging, client e-signature evidence, and a compact view model
for the preparation desktop design (see ``design-system/taxora/pages/preparation.md``).

All money is exact cents through ``taxora.money``. Dates are ``datetime.date``
objects (ISO strings are accepted on input). Nothing here files a return,
signs for a client, posts to a ledger, or stores real client data; callers
persist these plain data objects in their own store.
"""

from __future__ import annotations
from taxora.diagnostics import DiagnosticError

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Iterable

from taxora.form4868_extension import extension as form4868_extension
from taxora.money import amount, money
from taxora.return_due_dates import FOURTH_MONTH as _FOURTH_MONTH
from taxora.return_due_dates import THIRD_MONTH as _THIRD_MONTH
from taxora.return_due_dates import due_dates as business_due_dates

__all__ = [
    "PracticeError", "WORKFLOW_STATUSES", "PracticeCase", "Deadline", "DeadlineTracker",
    "DocumentRequest", "DocumentCenter", "BillingLedger", "SignatureEvidence", "SignatureLog",
    "PracticeManager", "deadline_for",
]

WORKFLOW_STATUSES = ("not_started", "in_progress", "in_review", "ready", "delivered")
_STATUS_LABELS = {
    "not_started": "Not started",
    "in_progress": "In progress",
    "in_review": "In review",
    "ready": "Ready to deliver",
    "delivered": "Delivered",
}
# A status is always shown as text as well as any marker so meaning is not color-only.
_STATUS_MARKERS = {
    "not_started": "[NEW]",
    "in_progress": "[WIP]",
    "in_review": "[REVIEW]",
    "ready": "[READY]",
    "delivered": "[DONE]",
}
_TRANSITIONS = {
    "not_started": {"in_progress"},
    "in_progress": {"in_review"},
    "in_review": {"ready", "in_progress"},
    "ready": {"delivered", "in_review"},
    "delivered": set(),
}
_AR_BUCKETS = ("current", "1-30", "31-60", "61-90", "over_90")
_FORMS_1040 = {"1040"}
# Kept in step with taxora.return_due_dates; a form it does not cover is refused, not guessed.
_FORMS_BUSINESS = frozenset(_THIRD_MONTH + _FOURTH_MONTH)


class PracticeError(DiagnosticError):
    """Raised when practice data is missing, malformed or not allowed."""
    default_form = 'Practice'
    default_fix = 'Correct the practice record value named in the message, then retry.'


def _text(value, label: str, *, max_len: int = 200) -> str:
    if type(value) is not str or not value.strip() or len(value) > max_len:
        raise PracticeError(f"{label} must be a non-empty text value.")
    return value.strip()


def _year(value, label: str = "Tax year") -> int:
    if type(value) is not int or not 2010 <= value <= 2100:
        raise PracticeError(f"{label} must be a whole year from 2010 through 2100.")
    return value


def _date(value, label: str) -> date:
    if isinstance(value, datetime) or not isinstance(value, (date, str)):
        raise PracticeError(f"{label} must be a date or an ISO date string (YYYY-MM-DD).")
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value)
        except ValueError:
            raise PracticeError(f"{label} must be an ISO date (YYYY-MM-DD).") from None
    return value


def _money_value(value, label: str, *, allow_zero: bool = False) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise PracticeError(f"{label} must be an exact decimal amount.")
    try:
        parsed = money(str(value))
    except ValueError:
        raise PracticeError(f"{label} must be a finite amount with at most two decimal places.") from None
    if parsed < 0 or (parsed == 0 and not allow_zero):
        word = "non-negative" if allow_zero else "positive"
        raise PracticeError(f"{label} must be {word}.")
    return parsed


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class PracticeCase:
    """One client-year return on the firm's workflow board."""

    client_id: str
    tax_year: int
    form: str
    status: str = "not_started"
    preparer: str = ""
    reviewer: str = ""
    history: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.client_id = _text(self.client_id, "Client id")
        self.tax_year = _year(self.tax_year)
        self.form = _text(self.form, "Form", max_len=32).upper()
        if self.form == "1120S":
            self.form = "1120-S"
        if self.status not in WORKFLOW_STATUSES:
            raise PracticeError("Status must be one of: " + ", ".join(WORKFLOW_STATUSES) + ".")
        self.preparer = self.preparer.strip() if isinstance(self.preparer, str) else self.preparer
        self.reviewer = self.reviewer.strip() if isinstance(self.reviewer, str) else self.reviewer
        if type(self.preparer) is not str or type(self.reviewer) is not str:
            raise PracticeError("Preparer and reviewer must be text values (or blank).")
        if self.preparer and self.reviewer and self.preparer == self.reviewer:
            raise PracticeError("The reviewer must be a different person from the preparer.")

    @property
    def key(self) -> tuple[str, int, str]:
        return (self.client_id, self.tax_year, self.form)

    def assign(self, *, preparer: str | None = None, reviewer: str | None = None, actor: str) -> None:
        who = _text(actor, "Actor")
        new_preparer = self.preparer if preparer is None else preparer.strip()
        new_reviewer = self.reviewer if reviewer is None else reviewer.strip()
        if type(new_preparer) is not str or type(new_reviewer) is not str:
            raise PracticeError("Preparer and reviewer must be text values.")
        if new_preparer and new_reviewer and new_preparer == new_reviewer:
            raise PracticeError("The reviewer must be a different person from the preparer.")
        if not new_preparer and not new_reviewer:
            raise PracticeError("Assign a preparer or reviewer.")
        self.preparer, self.reviewer = new_preparer, new_reviewer
        self.history.append({"at": _now(), "actor": who, "action": "assign",
                             "preparer": self.preparer, "reviewer": self.reviewer})

    def transition(self, to: str, *, actor: str, at: str | None = None) -> None:
        if to not in WORKFLOW_STATUSES:
            raise PracticeError("Unknown workflow status: " + str(to) + ".")
        if to not in _TRANSITIONS[self.status]:
            raise PracticeError(f"Cannot move a case from {self.status} to {to}.")
        who = _text(actor, "Actor")
        if to in ("in_progress", "in_review") and not self.preparer:
            raise PracticeError("Assign a preparer before work or review starts.")
        if to == "ready":
            if not self.preparer:
                raise PracticeError("Assign a preparer before the return is ready.")
            if not self.reviewer:
                raise PracticeError("Assign a reviewer before the return is ready.")
            if self.preparer == self.reviewer:
                raise PracticeError("The reviewer must be a different person from the preparer.")
        if to == "delivered" and not self.reviewer:
            raise PracticeError("Assign a reviewer before delivery.")
        stamp = _now() if at is None else _text(at, "Transition time")
        old = self.status
        self.status = to
        self.history.append({"at": stamp, "actor": who, "action": "transition",
                             "from": old, "to": to})

    @property
    def label(self) -> str:
        return _STATUS_LABELS[self.status]

    @property
    def marker(self) -> str:
        return _STATUS_MARKERS[self.status]


@dataclass(frozen=True)
class Deadline:
    """Reviewed original and extended due dates for one client-year return."""

    client_id: str
    tax_year: int
    form: str
    original_due_date: date
    extended_due_date: date
    extension_filed: bool = False
    source: str = ""

    def __post_init__(self) -> None:
        _text(self.client_id, "Client id")
        _year(self.tax_year)
        _text(self.form, "Form", max_len=32)
        if type(self.original_due_date) is not date or type(self.extended_due_date) is not date:
            raise PracticeError("Due dates must be date values.")
        if self.extended_due_date < self.original_due_date:
            raise PracticeError("The extended due date cannot be before the original due date.")
        if type(self.extension_filed) is not bool:
            raise PracticeError("extension_filed must be true or false.")

    @property
    def key(self) -> tuple[str, int, str]:
        return (self.client_id, self.tax_year, self.form)

    @property
    def effective_due_date(self) -> date:
        return self.extended_due_date if self.extension_filed else self.original_due_date

    def with_extension_filed(self, filed: bool) -> "Deadline":
        if type(filed) is not bool:
            raise PracticeError("extension_filed must be true or false.")
        return Deadline(self.client_id, self.tax_year, self.form, self.original_due_date,
                        self.extended_due_date, filed, self.source)


def deadline_for(client_id: str, tax_year: int, form: str, *, extension_filed: bool = False,
                 year_end: date | str | None = None, tax_year_begins: date | str | None = None,
                 original_due_date: date | str | None = None,
                 extended_due_date: date | str | None = None, reviewed: bool = False) -> Deadline:
    """Build a deadline from the pinned due-date helpers or reviewed explicit dates.

    Explicit ``original_due_date`` and ``extended_due_date`` require
    ``reviewed=True`` because a reviewer is overriding the published calendar.
    """
    client = _text(client_id, "Client id")
    year = _year(tax_year)
    code = _text(form, "Form", max_len=32).upper()
    if code == "1120S":
        code = "1120-S"
    if type(extension_filed) is not bool:
        raise PracticeError("extension_filed must be true or false.")
    explicit = original_due_date is not None or extended_due_date is not None
    if explicit:
        if reviewed is not True:
            raise PracticeError("Explicit due dates require reviewed=True.")
        if original_due_date is None or extended_due_date is None:
            raise PracticeError("Give both the original and the extended due date.")
        original = _date(original_due_date, "Original due date")
        extended = _date(extended_due_date, "Extended due date")
        source = "Reviewed explicit due dates"
        return Deadline(client, year, code, original, extended, extension_filed, source)
    if year_end is not None or tax_year_begins is not None:
        if code in _FORMS_1040:
            raise PracticeError("Form 1040 uses the calendar-year due dates.")
        if year_end is None or tax_year_begins is None:
            raise PracticeError("Give both the tax year's first and last days.")
    if code in _FORMS_1040:
        try:
            result = form4868_extension(estimated_total_tax="0", total_payments="0", reviewed=True)
        except ValueError as exc:
            raise PracticeError(str(exc)) from None
        # Form 4868 is fixed to the 2025 calendar year; shift to the requested year.
        shift = year - 2025
        original = date(result["original_due_date"].year + shift, result["original_due_date"].month,
                        result["original_due_date"].day)
        extended = date(result["extended_due_date"].year + shift, result["extended_due_date"].month,
                        result["extended_due_date"].day)
        from taxora.return_due_dates import next_business_day
        original, extended = next_business_day(original), next_business_day(extended)
        source = "Form 4868 (2025) automatic extension; 26 U.S.C. 7503"
    elif code in _FORMS_BUSINESS:
        start = _date(tax_year_begins, "Tax year start") if tax_year_begins is not None else date(year, 1, 1)
        end = _date(year_end, "Tax year end") if year_end is not None else date(year, 12, 31)
        try:
            result = business_due_dates(code, end, start)
        except ValueError as exc:
            raise PracticeError(str(exc)) from None
        original = date.fromisoformat(result["original_due_date"])
        extended = date.fromisoformat(result["extended_due_date"])
        source = result["source"]
    else:
        raise PracticeError(f"Due dates are not built for Form {code}.")
    return Deadline(client, year, code, original, extended, extension_filed, source)


class DeadlineTracker:
    """Store deadlines keyed by client, tax year and form."""

    def __init__(self) -> None:
        self._deadlines: dict[tuple[str, int, str], Deadline] = {}

    def add(self, deadline: Deadline) -> Deadline:
        if not isinstance(deadline, Deadline):
            raise PracticeError("Add a Deadline object.")
        if deadline.key in self._deadlines:
            raise PracticeError("A deadline already exists for this client, year and form.")
        self._deadlines[deadline.key] = deadline
        return deadline

    def has(self, key: tuple[str, int, str]) -> bool:
        return key in self._deadlines

    def get(self, key: tuple[str, int, str]) -> Deadline:
        try:
            return self._deadlines[key]
        except KeyError:
            raise PracticeError("No deadline exists for this client, year and form.") from None

    def set_extension_filed(self, key: tuple[str, int, str], filed: bool) -> Deadline:
        updated = self.get(key).with_extension_filed(filed)
        self._deadlines[key] = updated
        return updated

    def all(self) -> list[Deadline]:
        return [self._deadlines[k] for k in sorted(self._deadlines)]

    def overdue(self, as_of: date | str, *, open_keys: Iterable[tuple[str, int, str]] | None = None) -> list[Deadline]:
        when = _date(as_of, "As-of date")
        allowed = None if open_keys is None else set(open_keys)
        rows = [d for d in self.all()
                if (allowed is None or d.key in allowed) and d.effective_due_date < when]
        return sorted(rows, key=lambda d: (d.effective_due_date, d.key))


@dataclass
class DocumentRequest:
    request_id: str
    client_id: str
    tax_year: int
    description: str
    received_document_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.request_id = _text(self.request_id, "Request id")
        self.client_id = _text(self.client_id, "Client id")
        self.tax_year = _year(self.tax_year)
        self.description = _text(self.description, "Description", max_len=500)
        if not isinstance(self.received_document_ids, list):
            raise PracticeError("Received document ids must be a list.")
        cleaned = []
        for doc_id in self.received_document_ids:
            value = _text(doc_id, "Document id", max_len=200)
            if value in cleaned:
                raise PracticeError("A document is linked to the request more than once.")
            cleaned.append(value)
        self.received_document_ids = cleaned

    @property
    def outstanding(self) -> bool:
        return not self.received_document_ids

    def link(self, document_id: str) -> None:
        value = _text(document_id, "Document id", max_len=200)
        if value in self.received_document_ids:
            raise PracticeError("That document is already linked to this request.")
        self.received_document_ids.append(value)


class DocumentCenter:
    """Track document requests and link received document ids to them."""

    def __init__(self) -> None:
        self._requests: dict[str, DocumentRequest] = {}

    def add_request(self, request_id: str, client_id: str, tax_year: int, description: str) -> DocumentRequest:
        if request_id in self._requests:
            raise PracticeError("A document request with that id already exists.")
        item = DocumentRequest(request_id, client_id, tax_year, description)
        self._requests[item.request_id] = item
        return item

    def get(self, request_id: str) -> DocumentRequest:
        try:
            return self._requests[request_id]
        except KeyError:
            raise PracticeError("No document request exists with that id.") from None

    def link_document(self, request_id: str, document_id: str) -> DocumentRequest:
        item = self.get(request_id)
        item.link(document_id)
        return item

    def outstanding(self, *, client_id: str | None = None, tax_year: int | None = None) -> list[DocumentRequest]:
        rows = [r for r in self._requests.values() if r.outstanding]
        if client_id is not None:
            rows = [r for r in rows if r.client_id == client_id]
        if tax_year is not None:
            rows = [r for r in rows if r.tax_year == _year(tax_year)]
        return sorted(rows, key=lambda r: r.request_id)


class BillingLedger:
    """Invoice-like charge entries, payments, balances and AR aging in exact cents.

    Tax, discount and write-off amounts adjust the invoice's one stored amount (the
    existing ``amount`` field), so they survive the version-1 practice store without a
    schema change. Each adjustment is exact cents and is refused if it would push the
    invoice into a credit or exceed the unpaid balance.
    """

    def __init__(self) -> None:
        self._charges: dict[str, dict] = {}

    def add_charge(self, invoice_id: str, client_id: str, tax_year: int, description: str,
                   amount_value, issued_on: date | str, due_on: date | str) -> dict:
        ident = _text(invoice_id, "Invoice id")
        if ident in self._charges:
            raise PracticeError("An invoice with that id already exists.")
        client = _text(client_id, "Client id")
        year = _year(tax_year)
        desc = _text(description, "Description", max_len=500)
        total = _money_value(amount_value, "Charge amount")
        issued = _date(issued_on, "Issue date")
        due = _date(due_on, "Due date")
        if due < issued:
            raise PracticeError("The invoice due date cannot be before the issue date.")
        entry = {"invoice_id": ident, "client_id": client, "tax_year": year, "description": desc,
                 "amount": total, "issued_on": issued, "due_on": due, "payments": []}
        self._charges[ident] = entry
        return dict(entry)

    def get(self, invoice_id: str) -> dict:
        try:
            return self._charges[invoice_id]
        except KeyError:
            raise PracticeError("No invoice exists with that id.") from None

    def add_tax(self, invoice_id: str, tax_value) -> dict:
        """Add a taxing authority's charge to the invoice total (exact cents)."""
        entry = self.get(invoice_id)
        tax = _money_value(tax_value, "Tax amount")
        entry["amount"] += tax
        return {"invoice_id": entry["invoice_id"], "tax": amount(tax),
                "amount": amount(entry["amount"]), "balance": amount(self.balance(entry["invoice_id"]))}

    def apply_discount(self, invoice_id: str, discount_value) -> dict:
        """Reduce the invoice total by a discount without creating a credit."""
        entry = self.get(invoice_id)
        discount = _money_value(discount_value, "Discount amount")
        balance = self.balance(invoice_id)
        if discount > balance:
            raise PracticeError("Discount is more than the unpaid balance.")
        entry["amount"] -= discount
        return {"invoice_id": entry["invoice_id"], "discount": amount(discount),
                "amount": amount(entry["amount"]), "balance": amount(self.balance(entry["invoice_id"]))}

    def write_off(self, invoice_id: str, amount_value) -> dict:
        """Remove an uncollectible amount from the invoice total without creating a credit."""
        entry = self.get(invoice_id)
        write_off = _money_value(amount_value, "Write-off amount")
        balance = self.balance(invoice_id)
        if write_off > balance:
            raise PracticeError("Write-off is more than the unpaid balance.")
        entry["amount"] -= write_off
        return {"invoice_id": entry["invoice_id"], "write_off": amount(write_off),
                "amount": amount(entry["amount"]), "balance": amount(self.balance(entry["invoice_id"]))}

    def record_payment(self, invoice_id: str, amount_value, paid_on: date | str,
                       *, allow_credit: bool = False) -> dict:
        if type(allow_credit) is not bool:
            raise PracticeError("allow_credit must be true or false.")
        entry = self.get(invoice_id)
        paid = _money_value(amount_value, "Payment amount")
        when = _date(paid_on, "Payment date")
        paid_total = sum((p["amount"] for p in entry["payments"]), Decimal("0.00"))
        balance = entry["amount"] - paid_total - paid
        if balance < 0 and not allow_credit:
            raise PracticeError("Payment is more than the balance due; confirm a credit with allow_credit=True.")
        entry["payments"].append({"amount": paid, "paid_on": when})
        return {"invoice_id": entry["invoice_id"], "amount": amount(paid), "paid_on": when.isoformat(),
                "balance": amount(balance), "credit": balance < 0}

    def balance(self, invoice_id: str) -> Decimal:
        entry = self.get(invoice_id)
        paid = sum((p["amount"] for p in entry["payments"]), Decimal("0.00"))
        return entry["amount"] - paid

    def charges(self, *, client_id: str | None = None) -> list[dict]:
        rows = [self._charges[k] for k in sorted(self._charges)]
        if client_id is not None:
            rows = [r for r in rows if r["client_id"] == client_id]
        return rows

    def total_outstanding(self, *, client_id: str | None = None) -> Decimal:
        return sum((max(Decimal("0.00"), self.balance(c["invoice_id"])) for c in self.charges(client_id=client_id)),
                   Decimal("0.00"))

    def total_credits(self, *, client_id: str | None = None) -> Decimal:
        return sum((max(Decimal("0.00"), -self.balance(c["invoice_id"])) for c in self.charges(client_id=client_id)),
                   Decimal("0.00"))

    def aging(self, as_of: date | str, *, client_id: str | None = None) -> dict[str, Decimal]:
        when = _date(as_of, "As-of date")
        buckets = {name: Decimal("0.00") for name in _AR_BUCKETS}
        for charge in self.charges(client_id=client_id):
            bal = self.balance(charge["invoice_id"])
            if bal <= 0:
                continue
            days = (when - charge["due_on"]).days
            if days <= 0:
                name = "current"
            elif days <= 30:
                name = "1-30"
            elif days <= 60:
                name = "31-60"
            elif days <= 90:
                name = "61-90"
            else:
                name = "over_90"
            buckets[name] += bal
        return buckets


@dataclass(frozen=True)
class SignatureEvidence:
    document_id: str
    client_id: str
    tax_year: int
    signer_name: str
    signer_role: str
    signed_on: date
    method: str
    evidence_sha256: str | None = None
    recorded_at: str = ""

    def __post_init__(self) -> None:
        _text(self.document_id, "Document id")
        _text(self.client_id, "Client id")
        _year(self.tax_year)
        name = _text(self.signer_name, "Signer name")
        if name.casefold() in {"taxora", "system", "system administrator"}:
            raise PracticeError("The client signs; Taxora never signs for a client.")
        role = _text(self.signer_role, "Signer role").lower()
        if role != "client":
            raise PracticeError("Only the client may sign; Taxora never signs for a client.")
        if type(self.signed_on) is not date:
            raise PracticeError("Signed date must be a date value.")
        _text(self.method, "Signature method", max_len=100)
        if self.evidence_sha256 is not None:
            digest = self.evidence_sha256.lower()
            if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
                raise PracticeError("evidence_sha256 must be 64 hexadecimal characters.")


class SignatureLog:
    """Append-only client signature evidence; Taxora never signs."""

    def __init__(self) -> None:
        self._records: dict[str, SignatureEvidence] = {}

    def record(self, document_id: str, client_id: str, tax_year: int, *, signer_name: str,
               signed_on: date | str, method: str, signer_role: str = "client",
               evidence_sha256: str | None = None) -> SignatureEvidence:
        ident = _text(document_id, "Document id")
        if ident in self._records:
            raise PracticeError("A signature already exists for that document.")
        item = SignatureEvidence(ident, client_id, _year(tax_year), signer_name, signer_role,
                                 _date(signed_on, "Signed date"), method, evidence_sha256, _now())
        self._records[ident] = item
        return item

    def get(self, document_id: str) -> SignatureEvidence:
        try:
            return self._records[document_id]
        except KeyError:
            raise PracticeError("No signature evidence exists for that document.") from None

    def all(self) -> list[SignatureEvidence]:
        return [self._records[k] for k in sorted(self._records)]

    def for_client_year(self, client_id: str, tax_year: int) -> list[SignatureEvidence]:
        """Return only the client's own signature evidence for one tax year, sorted by document."""
        client = _text(client_id, "Client id")
        year = _year(tax_year)
        return [self._records[k] for k in sorted(self._records)
                if self._records[k].client_id == client and self._records[k].tax_year == year]


class PracticeManager:
    """One desk containing cases, deadlines, document requests, billing and signatures."""

    def __init__(self) -> None:
        self.cases: dict[tuple[str, int, str], PracticeCase] = {}
        self.deadlines = DeadlineTracker()
        self.documents = DocumentCenter()
        self.billing = BillingLedger()
        self.signatures = SignatureLog()

    def add_case(self, client_id: str, tax_year: int, form: str, *, preparer: str = "", reviewer: str = "",
                 deadline: Deadline | None = None, extension_filed: bool = False,
                 year_end: date | str | None = None, tax_year_begins: date | str | None = None,
                 original_due_date: date | str | None = None,
                 extended_due_date: date | str | None = None, reviewed: bool = False) -> PracticeCase:
        case = PracticeCase(client_id, tax_year, form, preparer=preparer, reviewer=reviewer)
        if case.key in self.cases:
            raise PracticeError("A case already exists for this client, year and form.")
        if deadline is None:
            deadline = deadline_for(case.client_id, case.tax_year, case.form, extension_filed=extension_filed,
                                    year_end=year_end, tax_year_begins=tax_year_begins,
                                    original_due_date=original_due_date, extended_due_date=extended_due_date,
                                    reviewed=reviewed)
        elif not isinstance(deadline, Deadline) or deadline.key != case.key:
            raise PracticeError("The deadline must match the case's client, year and form.")
        if self.deadlines.has(deadline.key):
            raise PracticeError("A deadline already exists for this client, year and form.")
        self.cases[case.key] = case
        self.deadlines.add(deadline)
        return case

    def get_case(self, client_id: str, tax_year: int, form: str) -> PracticeCase:
        code = _text(form, "Form", max_len=32).upper()
        if code == "1120S":
            code = "1120-S"
        key = (_text(client_id, "Client id"), _year(tax_year), code)
        try:
            return self.cases[key]
        except KeyError:
            raise PracticeError("No case exists for this client, year and form.") from None

    def transition(self, client_id: str, tax_year: int, form: str, to: str, *, actor: str,
                   at: str | None = None) -> PracticeCase:
        case = self.get_case(client_id, tax_year, form)
        case.transition(to, actor=actor, at=at)
        return case

    def assign(self, client_id: str, tax_year: int, form: str, *, preparer: str | None = None,
               reviewer: str | None = None, actor: str) -> PracticeCase:
        case = self.get_case(client_id, tax_year, form)
        case.assign(preparer=preparer, reviewer=reviewer, actor=actor)
        return case

    def signature_report(self, client_id: str, tax_year: int, form: str, required_documents) -> dict:
        """Compare required signature document ids with client-only evidence for one return.

        ``required_documents`` is the reviewer's list of document ids that need the client's
        signature for this client-year return. Evidence counts only when its client id and
        tax year match the case; a Taxora or other-role signature can never be recorded.
        """
        case = self.get_case(client_id, tax_year, form)
        if isinstance(required_documents, (str, bytes)) or not isinstance(required_documents, Iterable):
            raise PracticeError("Required signature documents must be a list of document ids.")
        required: list[str] = []
        for document_id in required_documents:
            value = _text(document_id, "Required signature document", max_len=200)
            if value in required:
                raise PracticeError("A required signature document is listed more than once.")
            required.append(value)
        records = {item.document_id: item for item in self.signatures.for_client_year(case.client_id, case.tax_year)}
        present = [{"document_id": doc, "signer_name": records[doc].signer_name,
                    "signed_on": records[doc].signed_on.isoformat(), "method": records[doc].method,
                    "evidence_sha256": records[doc].evidence_sha256}
                   for doc in required if doc in records]
        missing = [doc for doc in required if doc not in records]
        return {"schema": "taxora/practice-signatures/1", "client_id": case.client_id,
                "tax_year": case.tax_year, "form": case.form, "required": list(required),
                "present": present, "missing": missing, "complete": not missing}

    def overdue(self, as_of: date | str) -> list[dict]:
        when = _date(as_of, "As-of date")
        open_keys = {k for k, c in self.cases.items() if c.status != "delivered"}
        rows = []
        for item in self.deadlines.overdue(when, open_keys=open_keys):
            rows.append({"client_id": item.client_id, "tax_year": item.tax_year, "form": item.form,
                         "effective_due_date": item.effective_due_date.isoformat(),
                         "days_overdue": (when - item.effective_due_date).days,
                         "extension_filed": item.extension_filed})
        return rows

    def summary(self, as_of: date | str) -> dict:
        when = _date(as_of, "As-of date")
        counts = {name: 0 for name in WORKFLOW_STATUSES}
        for case in self.cases.values():
            counts[case.status] += 1
        overdue = self.overdue(when)
        outstanding = self.documents.outstanding()
        aging = self.billing.aging(when)
        return {
            "schema": "taxora/practice-summary/1",
            "as_of": when.isoformat(),
            "case_counts": counts,
            "total_cases": len(self.cases),
            "overdue_deadlines": overdue,
            "overdue_count": len(overdue),
            "outstanding_documents": len(outstanding),
            "outstanding_document_ids": [r.request_id for r in outstanding],
            "signature_count": len(self.signatures.all()),
            "billing": {
                "outstanding": amount(self.billing.total_outstanding()),
                "credits": amount(self.billing.total_credits()),
                "aging": {name: amount(value) for name, value in aging.items()},
            },
        }

    def view_model(self, as_of: date | str, *, selected: str | None = None) -> dict:
        """Headless dense preparation-desk view following design-system/taxora/pages/preparation.md."""
        when = _date(as_of, "As-of date")
        summary = self.summary(when)
        overdue = {(r["client_id"], r["tax_year"], r["form"]): r for r in summary["overdue_deadlines"]}
        docs_outstanding: dict[tuple[str, int], int] = {}
        for request in self.documents.outstanding():
            key = (request.client_id, request.tax_year)
            docs_outstanding[key] = docs_outstanding.get(key, 0) + 1
        invoice_balance: dict[tuple[str, int], Decimal] = {}
        for charge in self.billing.charges():
            key = (charge["client_id"], charge["tax_year"])
            invoice_balance[key] = invoice_balance.get(key, Decimal("0.00")) + self.billing.balance(charge["invoice_id"])
        rows = []
        for key in sorted(self.cases):
            case = self.cases[key]
            deadline = self.deadlines.get(key)
            if case.status == "delivered":
                due_text = "Delivered"
            elif key in overdue:
                due_text = f"Overdue by {overdue[key]['days_overdue']} day(s)"
            else:
                due_text = "Due " + deadline.effective_due_date.isoformat()
            rows.append({
                "id": f"{case.client_id}|{case.tax_year}|{case.form}",
                "client_id": case.client_id,
                "tax_year": case.tax_year,
                "form": case.form,
                "status": case.status,
                "status_text": f"{case.marker} {case.label}",
                "preparer": case.preparer or "Unassigned",
                "reviewer": case.reviewer or "Unassigned",
                "due_date": deadline.effective_due_date.isoformat(),
                "due_text": due_text,
                "outstanding_documents": docs_outstanding.get((case.client_id, case.tax_year), 0),
                "balance": amount(max(Decimal("0.00"), invoice_balance.get((case.client_id, case.tax_year), Decimal("0.00")))),
            })
        selected_id = selected if selected is not None else (rows[0]["id"] if rows else None)
        return {
            "schema": "taxora/practice-desktop-view/1",
            "title": "Taxora practice desk",
            "notice": "Synthetic development data only.",
            "density": "dense",
            "as_of": when.isoformat(),
            "tokens": {"background": "#F8FAFC", "surface": "#FFFFFF", "text": "#0F172A",
                       "muted_text": "#475569", "border": "#CBD5E1", "focus": "#1E3A5F",
                       "error": "#B91C1C"},
            "shortcuts": [
                {"keys": "F6", "action": "Switch section"},
                {"keys": "Ctrl+F", "action": "Find client"},
                {"keys": "Ctrl+N", "action": "New case"},
                {"keys": "Enter", "action": "Open selected row"},
            ],
            "columns": [
                {"id": "client_id", "label": "Client", "kind": "text"},
                {"id": "tax_year", "label": "Year", "kind": "number"},
                {"id": "form", "label": "Form", "kind": "text"},
                {"id": "status_text", "label": "Status", "kind": "status_text"},
                {"id": "preparer", "label": "Preparer", "kind": "text"},
                {"id": "reviewer", "label": "Reviewer", "kind": "text"},
                {"id": "due_text", "label": "Deadline", "kind": "text"},
                {"id": "outstanding_documents", "label": "Docs out", "kind": "number"},
                {"id": "balance", "label": "Balance", "kind": "amount"},
            ],
            "rows": rows,
            "selected": selected_id,
            "initial_focus": "grid" if rows else "empty",
            "status_legend": [{"status": name, "text": f"{_STATUS_MARKERS[name]} {_STATUS_LABELS[name]}"}
                              for name in WORKFLOW_STATUSES],
            "empty_state": "No client-year cases yet. Add a case to begin.",
            "summary": summary,
        }
