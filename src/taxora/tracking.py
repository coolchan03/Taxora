"""Notices, extensions and estimated payments.

Due dates are never computed here: each one is entered from its source — a
year package rule (with citation) or the notice itself — and that source is
kept with the date. Taxora then tracks what is open, what is close and what
is late, relative to a ``today`` that the caller supplies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from typing import Iterable

from .diagnostics import Diagnostic, Severity
from .money import Money
from .years import validate_jurisdiction, validate_tax_year

__all__ = ["TrackingError", "DueDate", "NoticeStatus", "Notice", "Extension", "EstimatePayment", "deadline_diagnostics",
           "estimate_summary"]


class TrackingError(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class DueDate:
    on: date
    source: str  # "year package US 2023 1065 due-date rule (cite ...)" or "notice dated ..."

    def __post_init__(self) -> None:
        if not self.source or len(self.source.strip()) < 5:
            raise TrackingError("a due date must say where it came from")


class NoticeStatus(str, Enum):
    OPEN = "open"
    RESPONDED = "responded"
    RESOLVED = "resolved"
    ESCALATED = "escalated"


@dataclass
class Notice:
    notice_id: str
    client_id: str
    jurisdiction: str
    notice_code: str  # as printed on the notice
    tax_year: int
    received_on: date
    respond_by: DueDate | None
    document_id: str  # the notice itself, in the client's file
    amount_stated: Money | None = None  # as stated by the agency; not a Taxora computation
    status: NoticeStatus = NoticeStatus.OPEN
    events: list[tuple[str, str, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        validate_jurisdiction(self.jurisdiction)
        validate_tax_year(self.tax_year)
        if not self.document_id:
            raise TrackingError("attach the notice document")

    def respond(self, actor: str, response_document_id: str, sent_on: date) -> None:
        if self.status is not NoticeStatus.OPEN:
            raise TrackingError(f"notice is {self.status.value}")
        if not response_document_id:
            raise TrackingError("attach the response document")
        self.status = NoticeStatus.RESPONDED
        self.events.append((_now(), actor, f"responded {sent_on.isoformat()} with {response_document_id}"))

    def resolve(self, actor: str, outcome: str) -> None:
        if self.status not in (NoticeStatus.RESPONDED, NoticeStatus.ESCALATED, NoticeStatus.OPEN):
            raise TrackingError("already resolved")
        if len(outcome.strip()) < 5:
            raise TrackingError("describe the outcome")
        self.status = NoticeStatus.RESOLVED
        self.events.append((_now(), actor, f"resolved: {outcome}"))

    def escalate(self, actor: str, reason: str) -> None:
        if self.status is NoticeStatus.RESOLVED:
            raise TrackingError("already resolved")
        self.status = NoticeStatus.ESCALATED
        self.events.append((_now(), actor, f"escalated: {reason}"))


@dataclass
class Extension:
    return_id: str
    jurisdiction: str
    form: str  # extension form, e.g. "7004"
    original_due: DueDate
    extended_due: DueDate | None = None
    filed_on: date | None = None
    accepted: bool | None = None
    confirmation: str = ""

    def record_filed(self, filed_on: date, confirmation: str) -> None:
        if filed_on > self.original_due.on:
            raise TrackingError("an extension filed after the original due date is late; record it as such with a note")
        self.filed_on, self.confirmation = filed_on, confirmation

    def effective_due(self) -> DueDate:
        if self.accepted and self.extended_due:
            return self.extended_due
        return self.original_due


@dataclass
class EstimatePayment:
    jurisdiction: str
    tax_year: int
    installment: int
    due: DueDate
    planned: Money
    paid: Money | None = None
    paid_on: date | None = None
    confirmation: str = ""

    def __post_init__(self) -> None:
        validate_jurisdiction(self.jurisdiction)
        validate_tax_year(self.tax_year)
        if self.installment < 1:
            raise TrackingError("installments start at 1")

    def record_payment(self, amount: Money, paid_on: date, confirmation: str) -> None:
        if not confirmation:
            raise TrackingError("record the payment confirmation")
        self.paid, self.paid_on, self.confirmation = amount, paid_on, confirmation


def deadline_diagnostics(today: date, *, notices: Iterable[Notice] = (), extensions: Iterable[Extension] = (),
                         estimates: Iterable[EstimatePayment] = (), warn_days: int = 14) -> list[Diagnostic]:
    out = []

    def check(due: DueDate, what: str, target: str) -> None:
        days = (due.on - today).days
        if days < 0:
            out.append(Diagnostic("DEADLINE_PASSED", Severity.ERROR, f"{what} was due {due.on} ({due.source})", target))
        elif days <= warn_days:
            out.append(Diagnostic("DEADLINE_SOON", Severity.WARNING, f"{what} is due {due.on}, in {days} day(s)", target))

    for n in notices:
        if n.status is NoticeStatus.OPEN and n.respond_by:
            check(n.respond_by, f"response to {n.jurisdiction} notice {n.notice_code}", f"notices/{n.notice_id}")
        elif n.status is NoticeStatus.OPEN:
            out.append(Diagnostic("NOTICE_NO_DATE", Severity.WARNING, f"notice {n.notice_code} has no response date recorded", f"notices/{n.notice_id}"))
    for e in extensions:
        if e.filed_on is None:
            check(e.original_due, f"{e.jurisdiction} {e.form} extension", f"extensions/{e.return_id}")
    for p in estimates:
        if p.paid is None:
            check(p.due, f"{p.jurisdiction} {p.tax_year} estimate #{p.installment}", f"estimates/{p.jurisdiction}/{p.tax_year}/{p.installment}")
    return out


def estimate_summary(payments: Iterable[EstimatePayment]) -> dict[tuple[str, int], dict[str, Money]]:
    out: dict[tuple[str, int], dict[str, Money]] = {}
    for p in payments:
        s = out.setdefault((p.jurisdiction, p.tax_year), {"planned": Money(0), "paid": Money(0)})
        s["planned"] = s["planned"] + p.planned
        s["paid"] = s["paid"] + (p.paid or Money(0))
    for s in out.values():
        s["difference"] = s["paid"] - s["planned"]
    return out
