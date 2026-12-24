"""Section 734(b) adjustment to undistributed partnership property after a distribution,
and its allocation under 26 CFR 1.755-1(c).

Sources (read 2026-12-14 at law.cornell.edu):
- 26 USC 734(a): no adjustment unless a section 754 election is in effect or there is a
  substantial basis reduction; 734(d)(1): a substantial basis reduction is a (b)(2)(A)
  loss plus (b)(2)(B) excess of more than $250,000.
- 734(b)(1): increase by (A) gain recognized to the distributee under section 731(a)(1)
  and (B) the excess of the partnership's adjusted basis in the distributed property
  immediately before the distribution (as adjusted by section 732(d)) over the
  distributee's basis in it. 734(b)(2): decrease by (A) loss recognized under section
  731(a)(2) and (B), for a distribution to which section 732(b) applies, the excess of the
  distributee's basis over the partnership's adjusted basis.
- 1.755-1(c)(1): a (b)(1)(B) or (b)(2)(B) adjustment goes to remaining property of the
  same character as the distributed property; an (A) adjustment goes only to capital gain
  property. (c)(2): an increase goes first to properties with unrealized appreciation in
  proportion to it and only up to it, the rest by fair market value; a decrease goes first
  to properties with unrealized depreciation in proportion to it and only up to it, the
  rest by adjusted basis as already adjusted. (c)(3): no basis below zero. (c)(4): with no
  property of the required character, or none with basis left, the rest waits until the
  partnership acquires such property. (c)(6) Example: an increase of $25,000 to capital
  gain property with $50,000 and $17,500 of appreciation gives $18,519 and $6,481.

Assumption, flagged for review: increases and decreases that fall in the same class in one
distribution are netted before the within-class allocation. The distributee's section 732
basis, the section 731 gain or loss, fair market values and property classes are reviewed
inputs. Cents are assigned by largest remainder; the regulation example rounds to dollars.
"""
from datetime import date
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .scorp_allocation import _allocate

SOURCE = "26 USC 734(a), (b), (d)(1); 26 CFR 1.755-1(c)"
SUBSTANTIAL_CENTS = 25_000_000
ROOT = ("tax_year", "section_754_election", "distribution", "remaining_property", "source_id", "reviewed")
DISTRIBUTION = ("distributee", "date", "liquidating", "gain_recognized_731a1", "loss_recognized_731a2",
                "distributed_property")
DISTRIBUTED = ("asset_id", "property_class", "partnership_basis", "distributee_basis")
REMAINING = ("asset_id", "property_class", "adjusted_basis", "fair_market_value")
CLASSES = ("capital_gain", "ordinary_income")


def _share(total, weights):
    """Largest-remainder split of total cents by positive integer weights."""
    denominator = sum(weights.values())
    return _allocate(total, {k: Fraction(v, denominator) for k, v in weights.items()})


def _increase(amount, items):
    adj = {i["asset_id"]: 0 for i in items}
    appreciation = {i["asset_id"]: i["fmv"] - i["basis"] for i in items if i["fmv"] > i["basis"]}
    first = min(amount, sum(appreciation.values()))
    if first:
        for k, v in _share(first, appreciation).items():
            adj[k] += v
    rest = amount - first
    if rest:
        fmv = {i["asset_id"]: i["fmv"] for i in items if i["fmv"] > 0}
        if not fmv:
            return adj, rest
        for k, v in _share(rest, fmv).items():
            adj[k] += v
    return adj, 0


def _decrease(amount, items):
    """amount is a positive number of cents to take off; returns (negative adjustments, carryover)."""
    adj = {i["asset_id"]: 0 for i in items}
    depreciation = {i["asset_id"]: i["basis"] - i["fmv"] for i in items if i["basis"] > i["fmv"]}
    first = min(amount, sum(depreciation.values()))
    if first:
        for k, v in _share(first, depreciation).items():
            adj[k] -= v
    rest = amount - first
    left = {i["asset_id"]: i["basis"] + adj[i["asset_id"]] for i in items}
    room = sum(v for v in left.values() if v > 0)
    take = min(rest, room)
    if take:
        for k, v in _share(take, {k: v for k, v in left.items() if v > 0}).items():
            adj[k] -= v
    return adj, rest - take


def calculate(q, expected_digest):
    """Return the section 734(b) adjustment by class and by remaining property."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Section 734(b) adjustment", "Review digest",
            "Section 734(b) input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Section 734(b) adjustment", "Tax year",
            "Section 734(b) workpaper supports tax years 2024 and 2025 only.",
            "Use tax_year 2024 or 2025.")
    if type(q["section_754_election"]) is not bool:
        raise guided("Section 734(b) adjustment", "Section 754 election",
            "Say whether a section 754 election is in effect.",
            "Set section_754_election to true or false.")
    d = q["distribution"]
    shape(d, DISTRIBUTION)
    distributee = ident(d["distributee"])
    try:
        when = date.fromisoformat(d["date"]) if type(d["date"]) is str else None
    except ValueError:
        when = None
    if when is None or when.isoformat() != d["date"] or when.year != q["tax_year"]:
        raise guided("Section 734(b) adjustment", "Distribution date",
            f"Section 734(b) distribution date must be a {q['tax_year']} YYYY-MM-DD date.",
            f"Enter a {q['tax_year']} date as YYYY-MM-DD.")
    if type(d["liquidating"]) is not bool:
        raise guided("Section 734(b) adjustment", "Liquidating",
            "Say whether the distribution liquidates the partner's interest.",
            "Set liquidating to true or false.")
    gain = cents(d["gain_recognized_731a1"])
    loss = cents(d["loss_recognized_731a2"])
    if loss and not d["liquidating"]:
        raise guided("Section 734(b) adjustment", "Loss recognized",
            "Section 731(a)(2) loss arises only on a liquidating distribution.",
            "Enter zero loss for a nonliquidating distribution, or correct liquidating.")
    if gain and loss:
        raise guided("Section 734(b) adjustment", "Gain or loss recognized",
            "One distribution can't produce both section 731(a)(1) gain and 731(a)(2) loss.",
            "Enter either the gain or the loss, not both.")
    by_class = {"capital_gain": gain - loss, "ordinary_income": 0}
    reduction_b = 0
    seen = set()
    for p in rows(d["distributed_property"], 500):
        shape(p, DISTRIBUTED)
        aid = ident(p["asset_id"])
        if aid in seen:
            raise guided("Section 734(b) adjustment", "Distributed property",
                "Duplicate section 734(b) asset id.",
                "List each asset_id once.")
        seen.add(aid)
        if p["property_class"] not in CLASSES:
            raise guided("Section 734(b) adjustment", "Property class",
                "Section 755 property class must be capital_gain or ordinary_income.",
                "Set property_class to capital_gain or ordinary_income.")
        diff = cents(p["partnership_basis"]) - cents(p["distributee_basis"])
        if diff < 0:
            if not d["liquidating"]:
                raise guided("Section 734(b) adjustment", "Distributee basis",
                    "A distributee's basis above the partnership's arises only under section 732(b); "
                                     "review a nonliquidating distribution.",
                    "Review the distributee's basis for this nonliquidating distribution.")
            reduction_b += -diff
        by_class[p["property_class"]] += diff
    substantial = loss + reduction_b > SUBSTANTIAL_CENTS
    applies = q["section_754_election"] or substantial
    remaining = {k: [] for k in CLASSES}
    for r in rows(q["remaining_property"], 1000):
        shape(r, REMAINING)
        aid = ident(r["asset_id"])
        if aid in seen:
            raise guided("Section 734(b) adjustment", "Remaining property",
                "Duplicate section 734(b) asset id.",
                "List each asset_id once.")
        seen.add(aid)
        if r["property_class"] not in CLASSES:
            raise guided("Section 734(b) adjustment", "Property class",
                "Section 755 property class must be capital_gain or ordinary_income.",
                "Set property_class to capital_gain or ordinary_income.")
        remaining[r["property_class"]].append({"asset_id": aid, "basis": cents(r["adjusted_basis"]),
                                               "fmv": cents(r["fair_market_value"])})
    allocation, carryover = [], {}
    if applies:
        for klass in CLASSES:
            amount, items = by_class[klass], remaining[klass]
            if not amount:
                continue
            if not items:
                carryover[klass] = usd(amount)
                continue
            adj, left = _increase(amount, items) if amount > 0 else _decrease(-amount, items)
            if left:
                carryover[klass] = usd(left if amount > 0 else -left)
            for i in items:
                allocation.append({"asset_id": i["asset_id"], "class": klass, "adjustment": usd(adj[i["asset_id"]]),
                                   "basis_after": usd(i["basis"] + adj[i["asset_id"]])})
    return {"tax_year": q["tax_year"], "distributee": distributee, "distribution_date": d["date"],
            "adjustment_required": applies, "substantial_basis_reduction": substantial,
            "class_adjustment": {k: usd(v) for k, v in by_class.items()},
            "asset_allocation": allocation, "carryover": carryover,
            "review": ["Increases and decreases in the same class are netted before allocation; confirm that "
                       "treatment for this distribution."],
            "source": SOURCE}
