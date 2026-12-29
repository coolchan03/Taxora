"""Engagement letters, organizers and document requests.

* Engagement letters are rendered from a template whose placeholders must
  all be supplied — nothing is filled with a guess. Taxora tracks the
  letter's status and the evidence of the client's signature; the client
  signs, Taxora never signs for anyone.
* Organizers are built from the prior year: each document received last
  year becomes a question for this year, alongside carryforwards,
  dependents and ownership to confirm.
* Document requests track what is outstanding until a received document is
  linked to them.
"""

from __future__ import annotations
from taxora.diagnostics import DiagnosticError

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from typing import Iterable, Mapping

from taxora.model import validate_year as validate_tax_year

__all__ = ["EngagementError", "LetterStatus", "EngagementLetter", "render_template", "OrganizerItem",
           "Organizer", "build_organizer", "ItemStatus"]

_PLACEHOLDER = re.compile(r"\{\{\s*([a-z][a-z0-9_]*)\s*\}\}")


class EngagementError(DiagnosticError):
    default_form = 'Engagement letter'
    default_fix = 'Supply only the template values named in the message and retry.'
    pass


def render_template(template: str, values: Mapping[str, str]) -> str:
    """Replace ``{{name}}`` placeholders. Every placeholder must have a
    non-empty value and every value must be used."""
    names = set(_PLACEHOLDER.findall(template))
    missing = sorted(n for n in names if not str(values.get(n, "")).strip())
    if missing:
        raise EngagementError(f"missing values for: {', '.join(missing)}")
    unused = sorted(set(values) - names)
    if unused:
        raise EngagementError(f"values not used by the template: {', '.join(unused)}")
    return _PLACEHOLDER.sub(lambda m: str(values[m.group(1)]), template)


class LetterStatus(str, Enum):
    DRAFT = "draft"
    SENT = "sent"
    SIGNED = "signed"
    DECLINED = "declined"
    WITHDRAWN = "withdrawn"


_LETTER_MOVES = {
    LetterStatus.DRAFT: {LetterStatus.SENT, LetterStatus.WITHDRAWN},
    LetterStatus.SENT: {LetterStatus.SIGNED, LetterStatus.DECLINED, LetterStatus.WITHDRAWN},
    LetterStatus.SIGNED: {LetterStatus.WITHDRAWN},
    LetterStatus.DECLINED: set(),
    LetterStatus.WITHDRAWN: set(),
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class EngagementLetter:
    client_id: str
    tax_year: int
    services: tuple[str, ...]  # e.g. ("US 1065", "US-TX franchise report")
    body: str  # rendered text
    status: LetterStatus = LetterStatus.DRAFT
    signed_evidence: str | None = None  # document id of the signed letter
    signed_by: str | None = None
    signed_on: date | None = None
    history: list[tuple[str, str, str]] = field(default_factory=list)  # (at, actor, status)

    def __post_init__(self) -> None:
        validate_tax_year(self.tax_year)
        if not self.services:
            raise EngagementError("an engagement letter must list the services")

    def _move(self, to: LetterStatus, actor: str) -> None:
        if to not in _LETTER_MOVES[self.status]:
            raise EngagementError(f"cannot move letter from {self.status.value} to {to.value}")
        self.status = to
        self.history.append((_now(), actor, to.value))

    def mark_sent(self, actor: str) -> None:
        self._move(LetterStatus.SENT, actor)

    def record_signature(self, actor: str, *, evidence_doc_id: str, signed_by: str, signed_on: date) -> None:
        if not (evidence_doc_id and signed_by):
            raise EngagementError("record the signed letter's document id and who signed it")
        self.signed_evidence, self.signed_by, self.signed_on = evidence_doc_id, signed_by, signed_on
        self._move(LetterStatus.SIGNED, actor)

    def decline(self, actor: str) -> None:
        self._move(LetterStatus.DECLINED, actor)

    def withdraw(self, actor: str) -> None:
        self._move(LetterStatus.WITHDRAWN, actor)

    @property
    def active(self) -> bool:
        return self.status is LetterStatus.SIGNED


class ItemStatus(str, Enum):
    OPEN = "open"
    ANSWERED = "answered"
    NOT_APPLICABLE = "not_applicable"


@dataclass
class OrganizerItem:
    item_id: str
    section: str  # "documents" | "carryforwards" | "dependents" | "ownership" | "general"
    question: str
    prior_reference: str = ""  # e.g. prior document id or carryforward identity
    requests_document: bool = False
    status: ItemStatus = ItemStatus.OPEN
    response: str = ""
    linked_documents: list[str] = field(default_factory=list)

    def answer(self, response: str, *, documents: Iterable[str] = ()) -> None:
        if not response.strip() and not list(documents):
            raise EngagementError("an answer needs a response or a document")
        self.response = response
        self.linked_documents.extend(documents)
        self.status = ItemStatus.ANSWERED

    def mark_not_applicable(self, reason: str) -> None:
        if len(reason.strip()) < 3:
            raise EngagementError("say why the item does not apply")
        self.response = reason
        self.status = ItemStatus.NOT_APPLICABLE


@dataclass
class Organizer:
    client_id: str
    tax_year: int
    items: list[OrganizerItem]

    def outstanding(self) -> list[OrganizerItem]:
        return [i for i in self.items if i.status is ItemStatus.OPEN]

    def outstanding_documents(self) -> list[OrganizerItem]:
        return [i for i in self.outstanding() if i.requests_document]

    def item(self, item_id: str) -> OrganizerItem:
        for i in self.items:
            if i.item_id == item_id:
                return i
        raise KeyError(item_id)

    def progress(self) -> tuple[int, int]:
        return (len(self.items) - len(self.outstanding()), len(self.items))


def build_organizer(client_id: str, tax_year: int, *, prior_documents: Iterable[object] = (),
                    prior_year=None) -> Organizer:
    """Build this year's organizer from last year's documents and data.

    ``prior_documents`` are records with ``doc_id``, ``filename``, ``doc_type``
    and ``tax_year``; ``prior_year`` has ``carryforwards`` (``kind``,
    ``jurisdiction``, ``origin_year``, ``key``), ``dependents`` (``name``) and
    ``owners``. Both come from the client's saved prior-year data.
    """
    validate_tax_year(tax_year)
    items: list[OrganizerItem] = []
    for doc in prior_documents:
        if getattr(doc, "tax_year", None) != tax_year - 1 or doc.doc_type in {"prior_return", "engagement_letter"}:
            continue
        items.append(OrganizerItem(f"doc-{doc.doc_id}", "documents",
                                   f"Last year you gave us a {doc.doc_type} ({doc.filename}). Please send this year's, "
                                   "or tell us it no longer applies.", doc.doc_id, True))
    if prior_year is not None:
        for c in prior_year.carryforwards:
            ident = f"{c.kind}/{c.jurisdiction}/{c.origin_year}/{c.key}".rstrip("/")
            items.append(OrganizerItem(f"carry-{ident}", "carryforwards",
                                       f"Confirm the {c.kind.replace('_', ' ')} carryforward from {c.origin_year} "
                                       "and send any workpapers that changed it.", ident))
        for d in prior_year.dependents:
            items.append(OrganizerItem(f"dep-{d.name}", "dependents",
                                       f"Does {d.name} still live with you and qualify as your dependent this year?", d.name))
        if prior_year.owners:
            items.append(OrganizerItem("ownership", "ownership",
                                       "Did any owner buy, sell or transfer an interest this year? Send the documents if so.",
                                       "", True))
    items.append(OrganizerItem("new-items", "general",
                               "Anything new this year: new accounts, property bought or sold, notices received?", "", True))
    ids = [i.item_id for i in items]
    if len(ids) != len(set(ids)):
        raise EngagementError("duplicate organizer items")
    return Organizer(client_id, tax_year, items)
