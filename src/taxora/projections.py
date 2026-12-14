"""Next-year projections from this year's inputs.

A projection is planning, never filing: every projected value says where it
came from and which assumption changed it, and the result is tagged so a
return cannot be built from it by mistake.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Mapping

from .graph import MISSING
from .money import Money

__all__ = ["Assumption", "ProjectedValue", "Projection", "project"]


@dataclass(frozen=True)
class Assumption:
    node_id: str
    reason: str
    growth_percent: Decimal | None = None
    replace_with: Money | None = None

    def __post_init__(self) -> None:
        if (self.growth_percent is None) == (self.replace_with is None):
            raise ValueError("an assumption sets either a growth percent or a replacement amount")
        if len(self.reason.strip()) < 5:
            raise ValueError("assumptions need a reason")


@dataclass(frozen=True)
class ProjectedValue:
    node_id: str
    value: Money | object
    based_on: Money | object
    assumption: Assumption | None


@dataclass
class Projection:
    from_year: int
    to_year: int
    values: dict[str, ProjectedValue] = field(default_factory=dict)
    purpose: str = "planning only, not for filing"

    def inputs(self) -> dict[str, Money | object]:
        return {k: v.value for k, v in self.values.items()}

    def missing(self) -> list[str]:
        return sorted(k for k, v in self.values.items() if v.value is MISSING)


def project(current: Mapping[str, Money | object], from_year: int,
            assumptions: list[Assumption] = (), default_growth: Decimal | None = None) -> Projection:
    """Carry each current input to the next year, applying any assumption.
    Missing inputs stay missing; ``default_growth`` applies to the rest."""
    by_node = {a.node_id: a for a in assumptions}
    unknown = set(by_node) - set(current)
    p = Projection(from_year, from_year + 1)
    for node_id in sorted(set(current) | unknown):
        base = current.get(node_id, MISSING)
        a = by_node.get(node_id)
        if a and a.replace_with is not None:
            value = a.replace_with
        elif base is MISSING or not isinstance(base, Money):
            value = base
        else:
            growth = a.growth_percent if a else default_growth
            value = (base * (1 + growth / 100)).round_cents() if growth is not None else base
        p.values[node_id] = ProjectedValue(node_id, value, base, a)
    return p
