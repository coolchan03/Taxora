"""Year-to-year client copy and carryforward continuity.

* :func:`roll_forward` copies a client's year into the next year: identity,
  dependents, ownership still in effect, assets still held, and every
  carryforward's *ending* balance as the next year's *beginning* balance
  (sourced to the prior year). A carryforward whose ending balance is
  unknown stays MISSING and raises an error diagnostic — it is never
  assumed to be zero.
* :func:`copy_backward` starts an earlier year for historical
  reconstruction. Only facts that do not depend on later amounts are copied;
  balances must come from prior returns or workpapers.
* :func:`check_continuity` compares a year's beginning balances with the prior
  year's ending balances.

Expiry, limitation and usage rules for carryforwards are tax rules and belong
to year packages; nothing here applies them.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any

from .diagnostics import Diagnostic, Severity
from .graph import MISSING, Source
from .money import Money
from .years import validate_jurisdiction, validate_tax_year

__all__ = ["CARRY_KINDS", "CarryItem", "Owner", "Asset", "Dependent", "ClientYear",
           "roll_forward", "copy_backward", "check_continuity", "RolloverError"]

CARRY_KINDS = {
    "nol", "capital_loss", "charitable", "credit", "basis", "at_risk", "passive_loss",
    "section_179", "interest_limitation", "amt_credit", "other",
}


class RolloverError(ValueError):
    pass


@dataclass(frozen=True)
class CarryItem:
    kind: str
    jurisdiction: str
    origin_year: int
    key: str = ""  # distinguishes items of the same kind (e.g. credit name, owner id)
    beginning: Any = MISSING  # Money or MISSING
    ending: Any = MISSING
    beginning_source: Source | None = None

    def __post_init__(self) -> None:
        if self.kind not in CARRY_KINDS:
            raise RolloverError(f"unknown carryforward kind {self.kind!r}")
        validate_jurisdiction(self.jurisdiction)
        validate_tax_year(self.origin_year)
        for v in (self.beginning, self.ending):
            if v is not MISSING and not isinstance(v, Money):
                raise RolloverError("carryforward balances must be Money or MISSING")

    @property
    def identity(self) -> tuple[str, str, int, str]:
        return (self.kind, self.jurisdiction, self.origin_year, self.key)


@dataclass(frozen=True)
class Owner:
    owner_id: str
    name: str
    percent: str
    effective_from: date
    effective_to: date | None = None

    def active_on(self, day: date) -> bool:
        return self.effective_from <= day and (self.effective_to is None or day <= self.effective_to)

    def overlaps(self, start: date, end: date) -> bool:
        return self.effective_from <= end and (self.effective_to is None or self.effective_to >= start)


@dataclass(frozen=True)
class Asset:
    asset_id: str
    description: str
    placed_in_service: date | None
    disposed: date | None = None
    cost: Any = MISSING


@dataclass(frozen=True)
class Dependent:
    name: str
    relationship: str
    tin_last4: str = ""  # never store more than needed in rollover snapshots


@dataclass
class ClientYear:
    client_id: str
    tax_year: int
    name: str
    year_end: date | None = None  # fiscal year end; defaults to Dec 31
    dependents: list[Dependent] = field(default_factory=list)
    owners: list[Owner] = field(default_factory=list)
    assets: list[Asset] = field(default_factory=list)
    carryforwards: list[CarryItem] = field(default_factory=list)

    def __post_init__(self) -> None:
        validate_tax_year(self.tax_year)
        if self.year_end is None:
            self.year_end = date(self.tax_year, 12, 31)

    @property
    def year_start(self) -> date:
        end = self.year_end
        try:
            prior = end.replace(year=end.year - 1)
        except ValueError:  # Feb 29
            prior = end.replace(year=end.year - 1, day=28)
        return date.fromordinal(prior.toordinal() + 1)


def _shift_year_end(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(year=d.year + years, day=28)


def roll_forward(prior: ClientYear, *, latest_year: int | None = None) -> tuple[ClientYear, list[Diagnostic]]:
    to_year = prior.tax_year + 1
    validate_tax_year(to_year, latest=latest_year)
    diags: list[Diagnostic] = []
    end = prior.year_end
    new_end = _shift_year_end(end, 1)

    owners = [o for o in prior.owners if o.effective_to is None or o.effective_to > end]
    for o in prior.owners:
        if o not in owners:
            diags.append(Diagnostic("ROLL_OWNER_ENDED", Severity.INFO, f"owner {o.owner_id} ended {o.effective_to}; not carried", f"owners/{o.owner_id}"))
    assets = [a for a in prior.assets if a.disposed is None or a.disposed > end]

    carries = []
    for c in prior.carryforwards:
        target = f"carryforwards/{c.kind}/{c.jurisdiction}/{c.origin_year}/{c.key}"
        if c.ending is MISSING:
            diags.append(Diagnostic("CARRY_MISSING", Severity.ERROR,
                                    f"{c.kind} carryforward from {c.origin_year} has no {prior.tax_year} ending balance; "
                                    "add the workpaper or prior return before relying on it", target))
            carries.append(CarryItem(c.kind, c.jurisdiction, c.origin_year, c.key))
            continue
        if c.ending == Money(0):
            continue  # fully used
        carries.append(CarryItem(c.kind, c.jurisdiction, c.origin_year, c.key, beginning=c.ending,
                                 beginning_source=Source("prior_year", f"{prior.client_id}/{prior.tax_year}")))

    if prior.dependents:
        diags.append(Diagnostic("ROLL_CONFIRM_DEPENDENTS", Severity.WARNING,
                                "confirm each dependent still qualifies for the new year", "dependents"))
    nxt = ClientYear(prior.client_id, to_year, prior.name, new_end, list(prior.dependents), owners, assets, carries)
    return nxt, diags


def copy_backward(later: ClientYear, to_year: int) -> tuple[ClientYear, list[Diagnostic]]:
    validate_tax_year(to_year)
    if to_year >= later.tax_year:
        raise RolloverError("copy_backward needs an earlier year")
    years = later.tax_year - to_year
    end = _shift_year_end(later.year_end, -years)
    target = ClientYear(later.client_id, to_year, later.name, end)
    start = target.year_start
    target.owners = [o for o in later.owners if o.overlaps(start, end)]
    target.assets = [replace(a, cost=MISSING) for a in later.assets
                     if a.placed_in_service is not None and a.placed_in_service <= end]
    diags = [Diagnostic("RECONSTRUCT", Severity.ERROR,
                        f"{to_year} was copied back from {later.tax_year}: balances, carryforwards, basis and "
                        "depreciation must come from that year's return or workpapers", "")]
    if later.dependents:
        diags.append(Diagnostic("RECONSTRUCT_DEPENDENTS", Severity.WARNING,
                                f"dependents were not copied; enter those claimed on the {to_year} return", "dependents"))
    if any(o.effective_from > start for o in later.owners if o.overlaps(start, end)):
        diags.append(Diagnostic("RECONSTRUCT_OWNERS", Severity.WARNING,
                                "ownership changed during the year; confirm effective dates", "owners"))
    return target, diags


def check_continuity(prior: ClientYear, current: ClientYear) -> list[Diagnostic]:
    if current.tax_year != prior.tax_year + 1:
        raise RolloverError("continuity compares consecutive years")
    diags = []
    prior_items = {c.identity: c for c in prior.carryforwards}
    current_items = {c.identity: c for c in current.carryforwards}
    for ident, p in prior_items.items():
        target = "carryforwards/" + "/".join(str(x) for x in ident)
        c = current_items.get(ident)
        if c is None:
            if p.ending is not MISSING and p.ending != Money(0):
                diags.append(Diagnostic("CARRY_DROPPED", Severity.ERROR,
                                        f"{p.kind} from {p.origin_year} had {p.ending} remaining but is absent in {current.tax_year}", target))
            continue
        if p.ending is MISSING or c.beginning is MISSING:
            diags.append(Diagnostic("CARRY_UNVERIFIED", Severity.WARNING, f"{p.kind} from {p.origin_year}: continuity cannot be checked", target))
        elif p.ending != c.beginning:
            diags.append(Diagnostic("CARRY_MISMATCH", Severity.ERROR,
                                    f"{p.kind} from {p.origin_year}: {prior.tax_year} ending {p.ending} != {current.tax_year} beginning {c.beginning}", target))
    for ident, c in current_items.items():
        if ident not in prior_items and c.origin_year < current.tax_year:
            diags.append(Diagnostic("CARRY_UNEXPLAINED", Severity.WARNING,
                                    f"{c.kind} from {c.origin_year} appears in {current.tax_year} without a prior-year record",
                                    "carryforwards/" + "/".join(str(x) for x in ident)))
    return diags
