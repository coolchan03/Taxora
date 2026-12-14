"""Assembly of filing, client and preparer packages.

Every item produced for a return declares what it is and who may receive
it. Assembly enforces:

* the **filing** package holds only what is filed: forms, supporting
  statements, elections and issued K-1 copies — never worksheets,
  diagnostics, notes, letters or invoices;
* each supporting statement or election is attached to a form that is in
  the package;
* a K-1 recipient package holds only that owner's K-1;
* order is federal first; within a jurisdiction the main return (no
  sequence number) leads, then forms by attachment sequence number (data
  from the year package), each followed by its statements and elections;
* the manifest pins each item's content hash.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum
from typing import Iterable

from .diagnostics import Diagnostic, DiagnosticReport, Severity

__all__ = ["ItemKind", "Audience", "PackageItem", "assemble", "DeliverableError"]


class DeliverableError(ValueError):
    pass


class ItemKind(str, Enum):
    FORM = "form"
    STATEMENT = "statement"
    ELECTION = "election"
    K1 = "k1"
    WORKSHEET = "worksheet"
    DIAGNOSTICS = "diagnostics"
    NOTE = "note"
    LETTER = "letter"
    INVOICE = "invoice"
    INSTRUCTIONS = "instructions"  # filing instructions for the client


class Audience(str, Enum):
    FILING = "filing"
    CLIENT = "client"
    PREPARER = "preparer"
    RECIPIENT = "recipient"  # a K-1 recipient


_FILEABLE = {ItemKind.FORM, ItemKind.STATEMENT, ItemKind.ELECTION, ItemKind.K1}
_CLIENT_OK = _FILEABLE | {ItemKind.LETTER, ItemKind.INVOICE, ItemKind.INSTRUCTIONS, ItemKind.WORKSHEET}


@dataclass(frozen=True)
class PackageItem:
    item_id: str
    kind: ItemKind
    title: str
    jurisdiction: str
    form: str = ""  # form this item is or is attached to
    attaches_to: str | None = None  # item_id of the parent form for statements/elections
    sequence: int | None = None  # attachment sequence number from the year package
    owner_id: str | None = None  # for K-1s
    client_visible: bool = True  # worksheets may be withheld from the client copy
    content: bytes = b""

    def __post_init__(self) -> None:
        object.__setattr__(self, "kind", ItemKind(self.kind))
        if self.kind in {ItemKind.STATEMENT, ItemKind.ELECTION} and not self.attaches_to:
            raise DeliverableError(f"{self.item_id}: statements and elections must name the form they attach to")
        if self.kind is ItemKind.K1 and not self.owner_id:
            raise DeliverableError(f"{self.item_id}: a K-1 must name its owner")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.content).hexdigest()


def _sort_key(item: PackageItem, parents: dict[str, PackageItem]) -> tuple:
    anchor = parents.get(item.attaches_to, item) if item.attaches_to else item
    federal = 0 if anchor.jurisdiction == "US" else 1
    # A form with no sequence number is the main return and leads its jurisdiction.
    seq = anchor.sequence if anchor.sequence is not None else -1
    attached = 0 if anchor is item else 1
    own = item.sequence if item.sequence is not None else 10_000
    return (federal, anchor.jurisdiction, seq, anchor.form, anchor.item_id, attached, own, item.item_id)


def assemble(items: Iterable[PackageItem], audience: Audience | str, *, owner_id: str | None = None) -> tuple[list[dict], DiagnosticReport]:
    audience = Audience(audience)
    items = list(items)
    ids = [i.item_id for i in items]
    report = DiagnosticReport()
    if len(ids) != len(set(ids)):
        raise DeliverableError("duplicate item ids")
    if audience is Audience.FILING:
        chosen = [i for i in items if i.kind in _FILEABLE]
    elif audience is Audience.CLIENT:
        chosen = [i for i in items if i.kind in _CLIENT_OK and (i.kind is not ItemKind.WORKSHEET or i.client_visible)]
    elif audience is Audience.PREPARER:
        chosen = list(items)
    else:
        if not owner_id:
            raise DeliverableError("a recipient package needs the owner id")
        chosen = [i for i in items if i.kind is ItemKind.K1 and i.owner_id == owner_id]
        if not chosen:
            report.add(Diagnostic("PKG_NO_K1", Severity.CRITICAL, f"no K-1 for owner {owner_id}", f"k1/{owner_id}"))
    by_id = {i.item_id: i for i in chosen}
    if audience is not Audience.RECIPIENT:
        for i in chosen:
            if i.attaches_to and i.attaches_to not in by_id:
                report.add(Diagnostic("PKG_ORPHAN", Severity.CRITICAL,
                                      f"{i.item_id} attaches to {i.attaches_to}, which is not in the {audience.value} package", i.item_id))
            elif i.attaches_to and by_id[i.attaches_to].kind is not ItemKind.FORM:
                report.add(Diagnostic("PKG_BAD_PARENT", Severity.CRITICAL, f"{i.item_id} must attach to a form", i.item_id))
        if audience is Audience.FILING and not any(i.kind is ItemKind.FORM for i in chosen):
            report.add(Diagnostic("PKG_EMPTY", Severity.CRITICAL, "the filing package has no forms", "package"))
    ordered = sorted(chosen, key=lambda i: _sort_key(i, by_id))
    manifest = [{"item_id": i.item_id, "kind": i.kind.value, "title": i.title, "jurisdiction": i.jurisdiction,
                 "form": i.form, "attaches_to": i.attaches_to, "sha256": i.sha256} for i in ordered]
    return manifest, report
