"""Fail-closed document activation and package manifests; no rendering or filing."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from hashlib import sha256
import json
import re
from collections.abc import Iterable, Mapping


class ContractError(ValueError):
    """Invalid catalog, scope, evidence, or manifest contract."""


class Kind(str, Enum):
    MAIN = "main"
    FORM = "form"
    STATEMENT = "statement"
    WORKPAPER = "workpaper"
    CLIENT = "client"
    SIGNATURE = "signature"
    PRIVATE = "private"


class Audience(str, Enum):
    GOVERNMENT = "government"
    CLIENT = "client"
    PREPARER = "preparer"
    SIGNATURE = "signature"


VISIBLE = {
    Audience.GOVERNMENT: frozenset({Kind.MAIN, Kind.FORM, Kind.STATEMENT}),
    Audience.CLIENT: frozenset({Kind.MAIN, Kind.FORM, Kind.STATEMENT, Kind.CLIENT}),
    Audience.PREPARER: frozenset(Kind),
    Audience.SIGNATURE: frozenset({Kind.SIGNATURE}),
}


def _key(value: str) -> None:
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value):
        raise ContractError("Invalid opaque identifier")


def _digest(value: str) -> None:
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ContractError("Invalid SHA-256 digest")


def _hash(value: object) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=True).encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Scope:
    return_id: str
    year: int
    jurisdiction: str
    form: str
    revision: str  # SHA-256 of immutable, approved return-input snapshot

    def __post_init__(self):
        _key(self.return_id)
        _key(self.jurisdiction)
        _key(self.form)
        _digest(self.revision)
        if type(self.year) is not int or self.year < 2010:
            raise ContractError("Unsupported tax year")


@dataclass(frozen=True)
class Fact:
    value: bool
    evidence_id: str  # trusted adapter supplies only confirmed facts

    def __post_init__(self):
        if type(self.value) is not bool:
            raise ContractError("Applicability must be explicitly true or false")
        _key(self.evidence_id)


@dataclass(frozen=True)
class Rule:
    document_id: str
    kind: Kind
    order: int
    when: tuple[str, ...] = ()  # AND of confirmed true flags; missing is unknown
    dependencies: tuple[str, ...] = ()  # required generated document IDs
    parent: str | None = None  # statement supports this government document
    authority: str = "internal-policy"

    def __post_init__(self):
        _key(self.document_id)
        _key(self.authority)
        if not isinstance(self.kind, Kind) or type(self.order) is not int or self.order < 0:
            raise ContractError("Invalid document kind or order")
        for items in (self.when, self.dependencies):
            if type(items) is not tuple or len(set(items)) != len(items):
                raise ContractError("Conditions/dependencies must be unique tuples")
            for item in items:
                _key(item)
        if self.parent is not None:
            _key(self.parent)
        if (self.parent is not None) != (self.kind is Kind.STATEMENT):
            raise ContractError("Only statements have a supporting parent")
        if self.kind is Kind.MAIN and (self.when or self.parent or self.order != 0):
            raise ContractError("Main document must be unconditional and first")
        if self.kind is not Kind.MAIN and self.order == 0:
            raise ContractError("Only main document may have order zero")
        if self.kind in VISIBLE[Audience.GOVERNMENT] and self.authority == "internal-policy":
            raise ContractError("Government documents require an authority reference")


@dataclass(frozen=True)
class Catalog:
    year: int
    jurisdiction: str
    form: str
    version: str
    rules: tuple[Rule, ...]

    def __post_init__(self):
        _key(self.jurisdiction)
        _key(self.form)
        _key(self.version)
        if type(self.year) is not int or self.year < 2010:
            raise ContractError("Unsupported catalog year")
        if type(self.rules) is not tuple or not all(isinstance(r, Rule) for r in self.rules):
            raise ContractError("Rules must be an immutable tuple")
        by_id = {r.document_id: r for r in self.rules}
        if len(by_id) != len(self.rules) or sum(r.kind is Kind.MAIN for r in self.rules) != 1:
            raise ContractError("Catalog needs unique documents and exactly one main form")
        for r in self.rules:
            if any(d not in by_id for d in r.dependencies):
                raise ContractError("Unknown dependency")
            if r.parent is not None and (r.parent not in by_id or by_id[r.parent].kind not in {Kind.MAIN, Kind.FORM}):
                raise ContractError("Invalid supporting statement parent")
            # A government-visible document may depend on an internal worksheet,
            # but may never depend on a signature, private note, or client-only doc.
            if r.kind in VISIBLE[Audience.GOVERNMENT] and any(
                by_id[d].kind not in VISIBLE[Audience.GOVERNMENT] | {Kind.WORKPAPER}
                for d in r.dependencies
            ):
                raise ContractError("Unsafe government generation dependency")
        self._topological()

    def _topological(self) -> tuple[str, ...]:
        pending = {r.document_id: set(r.dependencies) | ({r.parent} if r.parent else set()) for r in self.rules}
        result = []
        while pending:
            ready = sorted(k for k, v in pending.items() if not v)
            if not ready:
                raise ContractError("Circular document dependencies")
            result.extend(ready)
            for k in ready:
                del pending[k]
            for v in pending.values():
                v.difference_update(ready)
        return tuple(result)

    @property
    def fingerprint(self) -> str:
        return _hash([self.year, self.jurisdiction, self.form, self.version,
                      [asdict(r) for r in sorted(self.rules, key=lambda r: r.document_id)]])


@dataclass(frozen=True, order=True)
class Issue:
    code: str
    document_id: str
    field_id: str = ""


@dataclass(frozen=True)
class Plan:
    scope: Scope
    catalog_fingerprint: str
    plan_id: str
    active: tuple[Rule, ...]  # generation order (dependencies first)
    issues: tuple[Issue, ...]


def activate(catalog: Catalog, scope: Scope, facts: Mapping[str, Fact]) -> Plan:
    if (scope.year, scope.jurisdiction, scope.form) != (catalog.year, catalog.jurisdiction, catalog.form):
        raise ContractError("No exact year/jurisdiction/form catalog match")
    facts = dict(facts)
    by_id = {r.document_id: r for r in catalog.rules}
    known = {k for r in catalog.rules for k in r.when}
    if any(k not in known or not isinstance(v, Fact) for k, v in facts.items()):
        raise ContractError("Unknown or unconfirmed applicability fact")
    status = {}
    issues = set()
    for r in catalog.rules:
        missing = [k for k in r.when if k not in facts]
        if any(not facts[k].value for k in r.when if k in facts):
            status[r.document_id] = False
        elif missing:
            status[r.document_id] = None
            issues.update(Issue("UNKNOWN_APPLICABILITY", r.document_id, k) for k in missing)
        else:
            status[r.document_id] = True
    # Dependencies are requirements, not authority to force an inapplicable form.
    # Internal worksheets with no predicate are automatically activated only if
    # needed by an active document (not just because they exist in the catalog).
    active = {r.document_id for r in catalog.rules if status[r.document_id] is True
              and not (r.kind is Kind.WORKPAPER and not r.when)}
    queue = list(active)
    while queue:
        current = queue.pop()
        r = by_id[current]
        for dep in (*r.dependencies, *((r.parent,) if r.parent else ())):
            if status[dep] is not True:
                issues.add(Issue("DEPENDENCY_NOT_CONFIRMED", current, dep))
            elif dep not in active:
                active.add(dep)
                queue.append(dep)
    # Check transitive generation dependencies as well as direct edges.
    for root in active:
        if by_id[root].kind not in VISIBLE[Audience.GOVERNMENT]:
            continue
        seen = set()
        queue = [root]
        while queue:
            current = queue.pop()
            if current in seen:
                continue
            seen.add(current)
            if by_id[current].kind not in VISIBLE[Audience.GOVERNMENT] | {Kind.WORKPAPER}:
                issues.add(Issue("UNSAFE_TRANSITIVE_DEPENDENCY", root, current))
            queue.extend(by_id[current].dependencies)
    ordered = tuple(by_id[k] for k in catalog._topological() if k in active)
    fingerprint = catalog.fingerprint
    plan_id = _hash([asdict(scope), fingerprint, {k: asdict(v) for k, v in facts.items()}])
    return Plan(scope, fingerprint, plan_id, ordered, tuple(sorted(issues)))


@dataclass(frozen=True)
class Artifact:
    document_id: str
    plan_id: str
    content_sha256: str
    reviewed: bool

    def __post_init__(self):
        _key(self.document_id)
        _digest(self.plan_id)
        _digest(self.content_sha256)
        if type(self.reviewed) is not bool:
            raise ContractError("Review state must be boolean")

    def verify_bytes(self, content: bytes) -> bool:
        return type(content) is bytes and sha256(content).hexdigest() == self.content_sha256


@dataclass(frozen=True)
class PackageManifest:
    audience: Audience
    plan_id: str
    documents: tuple[Artifact, ...]
    issues: tuple[Issue, ...]

    @property
    def complete_for_selected_catalog(self) -> bool:
        return bool(self.documents) and not self.issues


def package(plan: Plan, audience: Audience, artifacts: Iterable[Artifact]) -> PackageManifest:
    """Return an ordered candidate manifest, never a filing authorization.

    Only the requested audience's documents are emitted. A caller must verify
    every byte digest on retrieval, enforce authorization and reject incomplete
    manifests before rendering/export. Global activation problems block every
    audience conservatively. Scope is the catalog, not all tax obligations.
    """
    if not isinstance(audience, Audience):
        raise ContractError("Unknown package audience")
    by_id = {r.document_id: r for r in plan.active}
    received = {}
    for a in artifacts:
        if not isinstance(a, Artifact) or a.document_id in received:
            raise ContractError("Invalid or duplicate artifact")
        received[a.document_id] = a
    issues = set(plan.issues)
    visible = {k for k, r in by_id.items() if r.kind in VISIBLE[audience]}
    required = set(visible)
    queue = list(visible)
    while queue:
        r = by_id[queue.pop()]
        for dep in (*r.dependencies, *((r.parent,) if r.parent else ())):
            if dep in by_id and dep not in required:
                required.add(dep)
                queue.append(dep)
    valid = {}
    for k in required:
        a = received.get(k)
        if a is None:
            issues.add(Issue("MISSING_ARTIFACT", k))
        elif a.plan_id != plan.plan_id:
            issues.add(Issue("STALE_ARTIFACT", k))
        elif not a.reviewed:
            issues.add(Issue("UNREVIEWED_ARTIFACT", k))
        else:
            valid[k] = a
    if not visible:
        issues.add(Issue("EMPTY_PACKAGE", "package"))
    # Forms first; supporting statements last and in their parent's form order.
    def sort_key(k):
        r = by_id[k]
        if r.kind is Kind.STATEMENT:
            parent = by_id.get(r.parent)
            return (2, parent.order if parent else 0, r.parent, r.order, k)
        if r.kind in {Kind.MAIN, Kind.FORM}:
            return (1, r.order, k, 0, k)
        return (3, r.order, k, 0, k)
    docs = tuple(valid[k] for k in sorted(visible & valid.keys(), key=sort_key))
    return PackageManifest(audience, plan.plan_id, docs, tuple(sorted(issues)))


# Deliberately narrow, independently verified 2025 federal Form 1120 subset.
# Flags are supplied by a trusted applicability adapter, not inferred from zero
# amounts or guessed from an incomplete tax return. The caller still needs a
# complete attachment inventory and return-level diagnostics outside this subset.
IRS = "IRS-2025-I1120"
FORM1120_2025 = Catalog(2025, "US-FED", "1120", "partial-v1", (
    Rule("1120", Kind.MAIN, 0, authority=IRS),
    Rule("8996", Kind.FORM, 4, ("qof_self_certification",), authority=IRS),
    Rule("1125-A", Kind.FORM, 8, ("cogs_form_applicable",), ("cogs-workpaper",), authority=IRS),
    Rule("8997", Kind.FORM, 14, ("held_qof_investment",), authority=IRS),
    Rule("1120-PH", Kind.FORM, 190, ("personal_holding_company",), authority=IRS),
    Rule("7205", Kind.FORM, 207205, ("energy_efficient_deduction_claimed",), authority=IRS),
    Rule("1120-line26-statement", Kind.STATEMENT, 26, ("other_deductions_reported",),
         ("other-deductions-workpaper",), "1120", IRS),
    Rule("cogs-workpaper", Kind.WORKPAPER, 1),
    Rule("other-deductions-workpaper", Kind.WORKPAPER, 2),
    Rule("client-summary", Kind.CLIENT, 1, ("client_summary_requested",)),
    Rule("signature-instructions", Kind.SIGNATURE, 1, ("signature_instructions_requested",)),
    Rule("review-notes", Kind.PRIVATE, 1, ("review_notes_requested",)),
))
