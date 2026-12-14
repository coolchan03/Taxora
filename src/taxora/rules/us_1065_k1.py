"""Schedule K-1 (Form 1065): each partner's share of the Schedule K items.

Allocation follows the partnership agreement as entered:

* by default each item is shared by ownership, day by day across the year
  (IRC §706(d), proration method), or by closed-off book segments when the
  partnership uses the interim closing method;
* guaranteed payments, distributions and self-employment earnings are
  partner-specific amounts, entered per partner, never allocated by share;
* a special allocation of any item uses weights from the agreement, which
  must be cited (IRC §704(a), (b)).

Every K item sums exactly across the K-1s, to the cent.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Iterable, Mapping

from ..diagnostics import Diagnostic, Severity
from ..graph import MISSING, Evaluation
from ..money import Money
from ..ownership import Interest, K1Package, allocate_by_segments, allocate_per_day, check_k1_totals, split_cents

__all__ = ["SpecialAllocation", "K1Plan", "allocate", "PARTNER_SPECIFIC", "K1_ITEMS"]

# Schedule K lines that flow to K-1s (3a and 3b are netted on line 3c).
K1_ITEMS = ("k_1", "k_2", "k_3c", "k_4a", "k_4b", "k_4c", "k_5", "k_6a", "k_6b", "k_6c", "k_7", "k_8", "k_9a",
            "k_9b", "k_9c", "k_10", "k_11", "k_12", "k_13a", "k_13b", "k_13c", "k_13d", "k_13e", "k_14a", "k_14b",
            "k_14c", "k_15a", "k_15b", "k_15c", "k_15d", "k_15e", "k_15f", "k_17a", "k_17b", "k_17c", "k_17d",
            "k_17e", "k_17f", "k_18a", "k_18b", "k_18c", "k_19a", "k_19b", "k_20a", "k_20b", "k_20c", "k_21")
PARTNER_SPECIFIC = ("k_4a", "k_4b", "k_19a", "k_19b", "k_14a", "k_14b", "k_14c")
SUBSETS = (("k_6b", "k_6a"),)  # (part, whole) that must hold for each partner


@dataclass(frozen=True)
class SpecialAllocation:
    item: str
    weights: Mapping[str, Decimal]
    citation: str  # e.g. "Partnership agreement §4.2 (synthetic)"

    def __post_init__(self) -> None:
        if not self.citation.strip():
            raise ValueError("special allocations must cite the partnership agreement")
        if self.item in PARTNER_SPECIFIC:
            raise ValueError(f"{self.item} is entered per partner, not allocated")


@dataclass
class K1Plan:
    return_id: str
    version: int
    year_start: date
    year_end: date
    interests: list[Interest]
    specific: Mapping[str, Mapping[str, Money]] = field(default_factory=dict)  # item -> partner -> amount
    special: list[SpecialAllocation] = field(default_factory=list)
    segments: Mapping[str, list[tuple[date, date, Money]]] | None = None  # item -> closed-books segments
    recipients: Mapping[str, str] = field(default_factory=dict)  # partner -> Taxora client id


def allocate(plan: K1Plan, ev: Evaluation) -> tuple[dict[str, K1Package], list[Diagnostic]]:
    diags: list[Diagnostic] = []
    partners = sorted({i.owner_id for i in plan.interests} |
                      {p for per in plan.specific.values() for p in per})
    totals: dict[str, Money] = {}
    shares: dict[str, dict[str, Money]] = {p: {} for p in partners}
    special = {s.item: s for s in plan.special}
    for item in K1_ITEMS:
        total = ev[item]
        if total is MISSING:
            diags.append(Diagnostic("K1_ITEM_MISSING", Severity.CRITICAL, f"Schedule K {item} has no value.", item))
            continue
        if total == Money(0) and item not in plan.specific:
            continue
        totals[item] = total
        if item == "k_4c":
            got = {p: plan.specific.get("k_4a", {}).get(p, Money(0)) + plan.specific.get("k_4b", {}).get(p, Money(0))
                   for p in partners}
        elif item in PARTNER_SPECIFIC:
            got = dict(plan.specific.get(item, {}))
            if total != Money(0) and not got:
                diags.append(Diagnostic("K1_SPECIFIC_NOT_ENTERED", Severity.CRITICAL,
                                        f"Enter each partner's {item}; it is not shared by percentage.", item))
                continue
        elif item in special:
            got = split_cents(total, special[item].weights)
        elif plan.segments and item in plan.segments:
            seg_total = Money.sum(a for _, _, a in plan.segments[item])
            if seg_total != total:
                diags.append(Diagnostic("K1_SEGMENTS_TOTAL", Severity.CRITICAL,
                                        f"Segments for {item} total {seg_total}, not {total}.", item))
                continue
            got, d = allocate_by_segments(plan.segments[item], plan.interests)
            diags += d
        else:
            got, d = allocate_per_day(total, plan.interests, plan.year_start, plan.year_end)
            diags += d
        for p, amount in got.items():
            if amount != Money(0):
                shares.setdefault(p, {})[item] = amount
    for part, whole in SUBSETS:
        for p, items in shares.items():
            if items.get(part, Money(0)) > items.get(whole, Money(0)):
                diags.append(Diagnostic("K1_SUBSET", Severity.ERROR,
                                        f"{p}: {part} exceeds {whole} after rounding; adjust by a cent.", f"k1/{p}"))
    packages = {p: K1Package(plan.return_id, plan.version, p, plan.recipients.get(p), items)
                for p, items in shares.items()}
    diags += check_k1_totals(totals, packages.values())
    return packages, diags
