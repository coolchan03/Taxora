"""Section 743(b) basis adjustment on a transfer of a partnership interest, and its
allocation among partnership property under section 755.

Sources (read 2026-12-14 at law.cornell.edu):
- 26 CFR 1.743-1(b): with a section 754 election in effect (or a substantial built-in
  loss), the partnership increases (decreases) the basis of its property by the excess
  of the transferee's basis in the interest over (under) the transferee's share of the
  adjusted basis of partnership property.
- 1.743-1(d)(1)-(2): that share is the transferee's interest in previously taxed capital
  plus its share of partnership liabilities. Previously taxed capital is the cash the
  transferee would receive on liquidation after a hypothetical fully taxable sale of all
  partnership assets at fair market value immediately after the transfer, plus tax loss
  and minus tax gain allocated to the transferee from that sale. (d)(3) Examples 1 and 2.
- 1.743-1(k)(1): the partnership attaches a statement to its return for the year of the
  transfer giving the transferee's name and taxpayer identification number, the
  computation of the adjustment and the partnership property it is allocated to.
- 1.743-1(k)(2): on a sale or exchange the transferee notifies the partnership in writing
  within 30 days; on a transfer at death, within one year of the death.
- 1.755-1(a)(1), (b)(2)(i), (b)(3)(i)-(iii): ordinary income property gets the transferee's
  income, gain or loss from the hypothetical sale of that class; capital gain property
  (capital assets and section 1231(b) property) gets the rest. A decrease to capital gain
  property beyond the partnership's basis in that class reduces ordinary income property,
  shared by fair market value. Within the capital gain class each item gets its
  hypothetical gain or loss less its fair market value share of (class gain or loss minus
  the class adjustment). A decrease to one capital gain item can't exceed the
  partnership's basis in it; the excess goes to the other capital gain items pro rata by
  adjusted basis. 1.755-1(b)(2)(ii) and (b)(3)(iv) Examples 1 and 2.

The regulation examples round to dollars; this module works in cents with exact
fractions and assigns rounding cents by largest remainder, so items add to the class
total exactly. The transferee's basis in the interest (sections 742 and 752), the
hypothetical-sale allocations to the transferee (sections 704(b) and 704(c)), fair
market values and property classes are reviewed inputs. Property under the remedial
method, property in which the transferee has no interest, and the partnership's own
section 743(b) depreciation or recovery of the adjustment are not built and are refused.
"""
from datetime import date, timedelta
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .scorp_allocation import _allocate

SOURCE = "26 CFR 1.743-1(b), (d), (k); 1.755-1(a)(1), (b)(2)(i), (b)(3)"
ROOT = ("tax_year", "trigger", "transfer", "transferee_basis_in_interest", "transferee_liability_share",
        "liquidation_cash_to_transferee", "assets", "source_id", "reviewed")
TRANSFER = ("transferee", "transferor", "kind", "transfer_date", "notice_date")
ASSET = ("asset_id", "property_class", "adjusted_basis", "fair_market_value", "transferee_gain_loss",
         "remedial_method", "transferee_has_interest", "source_id", "reviewed")
TRIGGERS = ("section_754_election", "substantial_built_in_loss")
KINDS = ("sale_or_exchange", "death")
CLASSES = ("capital_gain", "ordinary_income")


def _date(v, label):
    try:
        d = date.fromisoformat(v) if type(v) is str else None
    except ValueError:
        d = None
    if d is None or d.isoformat() != v:
        raise guided("Section 743(b) adjustment", label,
            f"Section 743(b) {label} must be a YYYY-MM-DD date.",
            "Enter " + label + " as YYYY-MM-DD.")
    return d


def _notice_due(kind, transferred):
    if kind == "sale_or_exchange":
        return transferred + timedelta(days=30)
    try:
        return transferred.replace(year=transferred.year + 1)
    except ValueError:  # February 29
        return date(transferred.year + 1, 3, 1)


def _spread(total, items, key):
    """Split total cents among items by Fraction weights item[key]/sum, largest remainder."""
    denominator = sum(i[key] for i in items)
    if denominator <= 0:
        raise guided("Section 743(b) adjustment", "Section 755 allocation",
            "Section 743(b) allocation needs a positive fair market value or basis to share by.",
            "Enter fair market value or basis above zero for the property being allocated to.")
    return _allocate(total, {i["asset_id"]: Fraction(i[key], denominator) for i in items}) if total else \
        {i["asset_id"]: 0 for i in items}


def _cap_capital_decreases(adjustment, capital):
    """1.755-1(b)(3)(iii)(B): no capital gain item's decrease beyond its basis; excess pro rata by basis."""
    capped = set()
    while True:
        over = {a["asset_id"]: -adjustment[a["asset_id"]] - a["adjusted_basis"] for a in capital
                if a["asset_id"] not in capped and -adjustment[a["asset_id"]] > a["adjusted_basis"]}
        if not over:
            return capped
        excess = sum(over.values())
        for aid in over:
            adjustment[aid] += over[aid]
            capped.add(aid)
        others = [a for a in capital if a["asset_id"] not in capped and a["adjusted_basis"] > 0]
        if not others:
            raise guided("Section 743(b) adjustment", "Section 755 allocation",
                "Section 743(b) decrease exceeds the basis of all capital gain property.",
                "Review the decrease against the capital gain property basis outside the package.")
        share = _spread(excess, others, "adjusted_basis")
        for aid, n in share.items():
            adjustment[aid] -= n


def calculate(q, expected_digest):
    """Return the section 743(b) adjustment, its section 755 allocation and the (k)(1) statement."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Section 743(b) adjustment", "Review digest",
            "Section 743(b) input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Section 743(b) adjustment", "Tax year",
            "Section 743(b) workpaper supports tax years 2024 and 2025 only.",
            "Use tax_year 2024 or 2025.")
    if q["trigger"] not in TRIGGERS:
        raise guided("Section 743(b) adjustment", "Section 754 election",
            "Section 743(b) needs a section 754 election or a substantial built-in loss.",
            "Confirm a section 754 election or a substantial built-in loss.")
    t = q["transfer"]
    shape(t, TRANSFER)
    transferee, transferor = ident(t["transferee"]), ident(t["transferor"])
    if t["kind"] not in KINDS:
        raise guided("Section 743(b) adjustment", "Transfer type",
            "Section 743(b) transfer must be a sale or exchange or a transfer at death.",
            "Set the transfer to a sale or exchange or a transfer at death.")
    transferred = _date(t["transfer_date"], "transfer date")
    if transferred.year != q["tax_year"]:
        raise guided("Section 743(b) adjustment", "Transfer date",
            f"Section 743(b) transfer must fall in tax year {q['tax_year']}.",
            f"Enter a {q['tax_year']} transfer date.")
    notice = None if t["notice_date"] is None else _date(t["notice_date"], "notice date")
    if notice is not None and notice < transferred:
        raise guided("Section 743(b) adjustment", "Notice date",
            "Section 743(b) notice can't come before the transfer.",
            "Enter a notice date on or after the transfer date.")
    outside = cents(q["transferee_basis_in_interest"])
    liabilities = cents(q["transferee_liability_share"])
    cash = cents(q["liquidation_cash_to_transferee"])
    assets, seen = [], set()
    for a in rows(q["assets"], 1000):
        shape(a, ASSET)
        reviewed(a["reviewed"])
        ident(a["source_id"])
        aid = ident(a["asset_id"])
        if aid in seen:
            raise guided("Section 743(b) adjustment", "Assets",
                "Duplicate section 743(b) asset id.",
                "List each asset id once.")
        seen.add(aid)
        if a["property_class"] not in CLASSES:
            raise guided("Section 743(b) adjustment", "Property class",
                "Section 755 property class must be capital_gain or ordinary_income.",
                "Set property_class to capital_gain or ordinary_income.")
        if a["remedial_method"] is not False or a["transferee_has_interest"] is not True:
            raise guided("Section 743(b) adjustment", "Section 755 property",
                "Remedial-method property and property the transferee has no interest in "
                                 "are not built for section 755.",
                "Figure remedial-method or no-interest property outside the package.")
        assets.append({"asset_id": aid, "class": a["property_class"], "adjusted_basis": cents(a["adjusted_basis"]),
                       "fmv": cents(a["fair_market_value"]), "gain": cents(a["transferee_gain_loss"], signed=True)})
    if not assets:
        raise guided("Section 743(b) adjustment", "Assets",
            "Section 743(b) needs the partnership's assets for the hypothetical sale.",
            "Add the partnership's assets.")
    net_gain = sum(a["gain"] for a in assets)
    previously_taxed_capital = cash - net_gain
    share_of_basis = previously_taxed_capital + liabilities
    adjustment_total = outside - share_of_basis
    ordinary = [a for a in assets if a["class"] == "ordinary_income"]
    capital = [a for a in assets if a["class"] == "capital_gain"]
    ordinary_class = sum(a["gain"] for a in ordinary)
    capital_class = adjustment_total - ordinary_class
    capital_basis = sum(a["adjusted_basis"] for a in capital)
    shifted = 0
    if capital_class < 0 and -capital_class > capital_basis:
        shifted = -capital_class - capital_basis
        capital_class = -capital_basis
        ordinary_class -= shifted
        if not ordinary:
            raise guided("Section 743(b) adjustment", "Section 755 allocation",
                "Section 743(b) decrease exceeds the basis of all partnership property.",
                "Review the decrease against total partnership property basis.")
    adjustment = {}
    if ordinary:
        cut = _spread(shifted, ordinary, "fmv")
        for a in ordinary:
            adjustment[a["asset_id"]] = a["gain"] - cut[a["asset_id"]]
    capped = set()
    if capital:
        cut = _spread(sum(a["gain"] for a in capital) - capital_class, capital, "fmv")
        for a in capital:
            adjustment[a["asset_id"]] = a["gain"] - cut[a["asset_id"]]
        capped = _cap_capital_decreases(adjustment, capital)
    elif capital_class:
        raise guided("Section 743(b) adjustment", "Capital gain property",
            "Section 743(b) leaves an amount for capital gain property, but none is listed.",
            "Add the capital gain property, or review the allocation.")
    for a in ordinary:
        if -adjustment[a["asset_id"]] > a["adjusted_basis"]:
            raise guided("Section 743(b) adjustment", "Ordinary income property",
                "Section 743(b) decrease to an ordinary income item exceeds its basis; "
                                 "that case is not built.",
                "Figure this decrease outside the package.")
    if sum(adjustment.values()) != adjustment_total:
        raise guided("Section 743(b) adjustment", "Section 755 allocation",
            "Section 755 allocation does not add up to the section 743(b) adjustment.",
            "Check the asset values and gain or loss so the allocation equals the adjustment.")
    due = _notice_due(t["kind"], transferred)
    return {
        "tax_year": q["tax_year"], "transferee": transferee, "transferor": transferor, "trigger": q["trigger"],
        "computation": {"transferee_basis_in_interest": usd(outside),
                        "liquidation_cash_to_transferee": usd(cash),
                        "hypothetical_net_gain_to_transferee": usd(net_gain),
                        "previously_taxed_capital": usd(previously_taxed_capital),
                        "transferee_liability_share": usd(liabilities),
                        "share_of_adjusted_basis": usd(share_of_basis),
                        "section_743b_adjustment": usd(adjustment_total)},
        "class_allocation": {"ordinary_income": usd(ordinary_class), "capital_gain": usd(capital_class),
                             "decrease_shifted_to_ordinary_income": usd(shifted)},
        "asset_allocation": [{"asset_id": a["asset_id"], "class": a["class"],
                              "adjustment": usd(adjustment[a["asset_id"]]),
                              "limited_to_basis": a["asset_id"] in capped} for a in assets],
        "notice": {"due": due.isoformat(), "received": None if notice is None else notice.isoformat(),
                   "timely": None if notice is None else notice <= due},
        "statement": ["Section 743(b) statement, 26 CFR 1.743-1(k)(1): transferee name and taxpayer "
                      "identification number from the client file, the computation above, and the property "
                      "the adjustment is allocated to."],
        "review": ["The adjustment changes the transferee's distributive share on Schedules K and K-1 only; "
                   "it doesn't change the transferee's capital account."],
        "source": SOURCE}
