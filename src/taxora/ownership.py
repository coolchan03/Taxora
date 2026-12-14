"""Allocation of pass-through items among owners by effective dates, and
K-1 links between returns.

Two allocation mechanics are provided; which one applies to a return is a
tax rule decided by the engine and the client's elections:

* :func:`allocate_per_day` — each owner's share of each day, by the
  percentage in effect that day (the per-share, per-day method;
  IRC §1377(a)(1) for S corporations, and the proration convention under
  IRC §706(d) for partnerships).
* :func:`allocate_by_segments` — items closed off per period (interim
  closing of the books; IRC §1377(a)(2), §706(d)).

Both allocate whole cents with the largest-remainder method so the owners'
shares always add back exactly to the total.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Iterable, Mapping

from .diagnostics import Diagnostic, Severity
from .graph import Source
from .money import CENT, Money

__all__ = ["Interest", "OwnershipError", "ownership_by_day", "allocate_per_day", "allocate_by_segments",
           "split_cents", "K1Package", "k1_inputs", "check_k1_totals"]


class OwnershipError(ValueError):
    pass


@dataclass(frozen=True)
class Interest:
    owner_id: str
    percent: Decimal
    start: date
    end: date | None = None  # inclusive

    def __post_init__(self) -> None:
        object.__setattr__(self, "percent", Decimal(str(self.percent)))
        if not (0 < self.percent <= 100):
            raise OwnershipError("percent must be in (0, 100]")
        if self.end is not None and self.end < self.start:
            raise OwnershipError("end before start")

    def on(self, day: date) -> bool:
        return self.start <= day and (self.end is None or day <= self.end)


def _days(start: date, end: date) -> Iterable[date]:
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def ownership_by_day(interests: Iterable[Interest], start: date, end: date) -> tuple[dict[date, dict[str, Decimal]], list[Diagnostic]]:
    interests = list(interests)
    table: dict[date, dict[str, Decimal]] = {}
    diags: list[Diagnostic] = []
    bad_days = []
    for day in _days(start, end):
        shares: dict[str, Decimal] = {}
        for i in interests:
            if i.on(day):
                shares[i.owner_id] = shares.get(i.owner_id, Decimal(0)) + i.percent
        if sum(shares.values(), Decimal(0)) != 100:
            bad_days.append(day)
        table[day] = shares
    if bad_days:
        diags.append(Diagnostic("OWNERSHIP_NOT_100", Severity.CRITICAL,
                                f"ownership does not total 100% on {len(bad_days)} day(s), first {bad_days[0]}", "ownership"))
    return table, diags


def split_cents(total: Money, weights: Mapping[str, Decimal]) -> dict[str, Money]:
    """Split ``total`` (whole cents) by ``weights`` with the largest-remainder
    method; ties go to the lower owner id. Shares always sum to ``total``."""
    if not total.is_whole_cents():
        raise OwnershipError("total must be in whole cents")
    weight_sum = sum(weights.values(), Decimal(0))
    if weight_sum <= 0:
        raise OwnershipError("weights must be positive")
    cents = int(total.amount / CENT)
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    exact = {k: Decimal(cents) * w / weight_sum for k, w in weights.items()}
    base = {k: int(v) for k, v in exact.items()}  # floor for non-negative
    left = cents - sum(base.values())
    order = sorted(exact, key=lambda k: (-(exact[k] - base[k]), k))
    for k in order[:left]:
        base[k] += 1
    return {k: Money(Decimal(sign * v) * CENT, total.currency) for k, v in sorted(base.items())}


def allocate_per_day(total: Money, interests: Iterable[Interest], start: date, end: date) -> tuple[dict[str, Money], list[Diagnostic]]:
    table, diags = ownership_by_day(interests, start, end)
    if diags:
        return {}, diags
    weights: dict[str, Decimal] = {}
    for shares in table.values():
        for owner, pct in shares.items():
            weights[owner] = weights.get(owner, Decimal(0)) + pct  # percent-days
    return split_cents(total, weights), []


def allocate_by_segments(segments: Iterable[tuple[date, date, Money]], interests: Iterable[Interest]) -> tuple[dict[str, Money], list[Diagnostic]]:
    """``segments`` are (start, end, amount) periods closed off in the books.
    Ownership must be constant within each segment."""
    interests = list(interests)
    out: dict[str, Money] = {}
    diags: list[Diagnostic] = []
    for start, end, amount in segments:
        table, d = ownership_by_day(interests, start, end)
        if d:
            diags.extend(d)
            continue
        first = table[start]
        if any(shares != first for shares in table.values()):
            diags.append(Diagnostic("SEGMENT_OWNERSHIP_CHANGES", Severity.CRITICAL,
                                    f"ownership changes inside the segment {start}..{end}; close the books at the change", "ownership"))
            continue
        for owner, share in split_cents(amount, first).items():
            out[owner] = out.get(owner, Money(0)) + share
    return (out if not diags else {}), diags


@dataclass(frozen=True)
class K1Package:
    """The K-1 items one return issues to one owner."""

    issuing_return_id: str
    issuing_version: int
    owner_id: str
    recipient_client_id: str | None  # set when the owner is also a Taxora client
    items: Mapping[str, Money]  # item code (from the year package) -> amount

    @property
    def fingerprint(self) -> str:
        blob = json.dumps({"r": self.issuing_return_id, "v": self.issuing_version, "o": self.owner_id,
                           "i": {k: format(v.amount, "f") for k, v in sorted(self.items.items())}}, sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()


def k1_inputs(pkg: K1Package, node_for_item: Mapping[str, str]) -> dict[str, tuple[Money, Source]]:
    """Graph inputs for the recipient's return, sourced to the issuing return."""
    src = Source("linked_return", f"{pkg.issuing_return_id}@v{pkg.issuing_version}", box=None)
    missing = sorted(set(pkg.items) - set(node_for_item))
    if missing:
        raise OwnershipError(f"no recipient node for K-1 items: {', '.join(missing)}")
    return {node_for_item[code]: (amount, src) for code, amount in pkg.items.items()}


def check_k1_totals(totals: Mapping[str, Money], packages: Iterable[K1Package], *,
                    current_version: int | None = None, used: Mapping[str, str] | None = None) -> list[Diagnostic]:
    """The K-1s must add up to the issuing return's totals per item; with
    ``used`` (owner_id → fingerprint the recipient imported), stale K-1s are flagged."""
    packages = list(packages)
    diags = []
    for code, total in sorted(totals.items()):
        issued = Money.sum(p.items.get(code, Money(0)) for p in packages)
        if issued != total:
            diags.append(Diagnostic("K1_TOTAL_MISMATCH", Severity.CRITICAL, f"K-1 item {code}: issued {issued}, return total {total}", f"k1/{code}"))
    extra = sorted({c for p in packages for c in p.items} - set(totals))
    for code in extra:
        diags.append(Diagnostic("K1_UNKNOWN_ITEM", Severity.ERROR, f"K-1 item {code} has no return total", f"k1/{code}"))
    if current_version is not None:
        for p in packages:
            if p.issuing_version != current_version:
                diags.append(Diagnostic("K1_OLD_VERSION", Severity.ERROR, f"K-1 for {p.owner_id} is from version {p.issuing_version}", f"k1/{p.owner_id}"))
    for owner, fp in (used or {}).items():
        current = next((p for p in packages if p.owner_id == owner), None)
        if current is None or current.fingerprint != fp:
            diags.append(Diagnostic("K1_STALE_IN_RECIPIENT", Severity.ERROR,
                                    f"the return for owner {owner} uses a K-1 that has since changed", f"k1/{owner}"))
    return diags
