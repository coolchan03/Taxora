"""Returns, their workflow and filing history.

A return is identified by (client, tax year, jurisdiction, form, sequence).
Amended and superseded returns link to the return they replace; short-year
returns carry their own period. Status changes are recorded as events so the
full prep/review/filing history is kept, and the transitions that matter are
gated:

* ``APPROVED_FOR_FILING`` needs a fileable diagnostic report *and* coverage at
  the level the filing mode requires;
* ``FILED`` needs a recorded taxpayer authorization (e.g. a signed e-file
  authorization) — Taxora records the evidence; signing is the taxpayer's act;
* review must be done by someone other than the preparer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from typing import Any

from .coverage import CoverageRegistry, FilingMode
from .diagnostics import DiagnosticReport
from .years import validate_jurisdiction, validate_tax_year

__all__ = ["ReturnKind", "ReturnStatus", "ReturnError", "Authorization", "ReturnEvent", "TaxReturn"]


class ReturnError(ValueError):
    pass


class ReturnKind(str, Enum):
    ORIGINAL = "original"
    AMENDED = "amended"
    SUPERSEDED = "superseded"  # superseding return filed before the due date


class ReturnStatus(str, Enum):
    DRAFT = "draft"
    PREPARED = "prepared"
    IN_REVIEW = "in_review"
    REVIEWED = "reviewed"
    APPROVED_FOR_FILING = "approved_for_filing"
    FILED = "filed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


_ALLOWED = {
    ReturnStatus.DRAFT: {ReturnStatus.PREPARED},
    ReturnStatus.PREPARED: {ReturnStatus.IN_REVIEW, ReturnStatus.DRAFT},
    ReturnStatus.IN_REVIEW: {ReturnStatus.REVIEWED, ReturnStatus.DRAFT},
    ReturnStatus.REVIEWED: {ReturnStatus.APPROVED_FOR_FILING, ReturnStatus.DRAFT},
    ReturnStatus.APPROVED_FOR_FILING: {ReturnStatus.FILED, ReturnStatus.DRAFT},
    ReturnStatus.FILED: {ReturnStatus.ACCEPTED, ReturnStatus.REJECTED},
    ReturnStatus.REJECTED: {ReturnStatus.DRAFT},
    ReturnStatus.ACCEPTED: set(),
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Authorization:
    """Evidence that the taxpayer authorized filing (Taxora never signs)."""

    form: str  # e.g. "8879-PE", "8879-S", "8453"
    signed_on: date
    evidence: str  # document id of the signed form held in the client file
    signer: str  # name/role of the person who signed

    def __post_init__(self) -> None:
        if not (self.form and self.evidence and self.signer):
            raise ReturnError("authorization needs a form, evidence document and signer")


@dataclass(frozen=True)
class ReturnEvent:
    at: str
    actor: str
    status: ReturnStatus
    note: str = ""


@dataclass
class TaxReturn:
    client_id: str
    tax_year: int
    jurisdiction: str
    form: str
    kind: ReturnKind = ReturnKind.ORIGINAL
    sequence: int = 1
    replaces: str | None = None  # return_id this amends/supersedes
    period_start: date | None = None
    period_end: date | None = None
    linked: list[str] = field(default_factory=list)  # e.g. partnership return ids issuing K-1s
    status: ReturnStatus = ReturnStatus.DRAFT
    preparer: str | None = None
    reviewer: str | None = None
    authorization: Authorization | None = None
    filing_mode: FilingMode | None = None
    events: list[ReturnEvent] = field(default_factory=list)

    def __post_init__(self) -> None:
        validate_tax_year(self.tax_year)
        validate_jurisdiction(self.jurisdiction)
        self.kind = ReturnKind(self.kind)
        if self.kind is ReturnKind.ORIGINAL:
            if self.replaces:
                raise ReturnError("an original return does not replace another")
        elif not self.replaces:
            raise ReturnError(f"an {self.kind.value} return must name the return it replaces")
        if (self.period_start is None) != (self.period_end is None):
            raise ReturnError("give both period_start and period_end, or neither")
        if self.period_start and self.period_end:
            if self.period_end <= self.period_start:
                raise ReturnError("period_end must be after period_start")
            if (self.period_end - self.period_start).days > 365 + 1:
                raise ReturnError("a return period cannot exceed one year")

    @property
    def return_id(self) -> str:
        return f"{self.client_id}/{self.tax_year}/{self.jurisdiction}/{self.form}/{self.sequence}"

    @property
    def short_year(self) -> bool:
        return bool(self.period_start and (self.period_end - self.period_start).days < 364)

    # -------------------------------------------------------------- workflow
    def _move(self, to: ReturnStatus, actor: str, note: str = "") -> None:
        if not actor or not actor.strip():
            raise ReturnError("actor required")
        if to not in _ALLOWED[self.status]:
            raise ReturnError(f"cannot move from {self.status.value} to {to.value}")
        self.status = to
        self.events.append(ReturnEvent(_now(), actor, to, note))

    def mark_prepared(self, preparer: str) -> None:
        self.preparer = preparer
        self._move(ReturnStatus.PREPARED, preparer)

    def start_review(self, reviewer: str) -> None:
        if reviewer == self.preparer:
            raise ReturnError("the reviewer must be a different person from the preparer")
        self.reviewer = reviewer
        self._move(ReturnStatus.IN_REVIEW, reviewer)

    def complete_review(self, reviewer: str) -> None:
        if reviewer != self.reviewer:
            raise ReturnError("only the assigned reviewer can complete the review")
        self._move(ReturnStatus.REVIEWED, reviewer)

    def reopen(self, actor: str, reason: str) -> None:
        if len(reason.strip()) < 5:
            raise ReturnError("give a reason for reopening")
        self._move(ReturnStatus.DRAFT, actor, reason)
        # Any change after approval needs a fresh review and a fresh signature.
        self.authorization = None
        self.filing_mode = None

    def approve_for_filing(self, actor: str, report: DiagnosticReport, coverage: CoverageRegistry,
                           forms: list[tuple[str, str]], mode: FilingMode) -> None:
        mode = FilingMode(mode)
        if mode is FilingMode.PREVIEW:
            raise ReturnError("preview is not a filing mode")
        combined = DiagnosticReport(report.diagnostics, report.overrides.values())
        combined.extend(coverage.check(self.tax_year, forms, mode))
        if not combined.is_fileable():
            codes = ", ".join(sorted({d.code for d in combined.blockers()}))
            raise ReturnError(f"cannot approve for filing; blockers: {codes}")
        self.filing_mode = mode
        self._move(ReturnStatus.APPROVED_FOR_FILING, actor)

    def record_authorization(self, auth: Authorization) -> None:
        if self.status is not ReturnStatus.APPROVED_FOR_FILING:
            raise ReturnError("record the authorization after the return is approved for filing")
        self.authorization = auth
        self.events.append(ReturnEvent(_now(), auth.signer, self.status, f"authorization {auth.form} recorded"))

    def mark_filed(self, actor: str, reference: str) -> None:
        if self.authorization is None:
            raise ReturnError("no taxpayer authorization on file")
        if not reference:
            raise ReturnError("record the submission id or mailing reference")
        self._move(ReturnStatus.FILED, actor, reference)

    def record_outcome(self, actor: str, accepted: bool, detail: str = "") -> None:
        self._move(ReturnStatus.ACCEPTED if accepted else ReturnStatus.REJECTED, actor, detail)

    def amend(self, sequence: int) -> "TaxReturn":
        """Start an amended return (after this one was accepted)."""
        if self.status is not ReturnStatus.ACCEPTED:
            raise ReturnError("only an accepted return can be amended")
        return TaxReturn(self.client_id, self.tax_year, self.jurisdiction, self.form, ReturnKind.AMENDED,
                         sequence, self.return_id, self.period_start, self.period_end, list(self.linked))

    def to_json(self) -> dict[str, Any]:
        return {
            "return_id": self.return_id, "client_id": self.client_id, "tax_year": self.tax_year,
            "jurisdiction": self.jurisdiction, "form": self.form, "kind": self.kind.value,
            "sequence": self.sequence, "replaces": self.replaces,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "linked": list(self.linked), "status": self.status.value, "preparer": self.preparer,
            "reviewer": self.reviewer, "filing_mode": self.filing_mode.name if self.filing_mode is not None else None,
            "authorization": None if self.authorization is None else {
                "form": self.authorization.form, "signed_on": self.authorization.signed_on.isoformat(),
                "evidence": self.authorization.evidence, "signer": self.authorization.signer},
            "events": [{"at": e.at, "actor": e.actor, "status": e.status.value, "note": e.note} for e in self.events],
        }
