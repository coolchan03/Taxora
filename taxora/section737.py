"""Precontribution gain on 2025 distributions: sections 704(c)(1)(B) and 737.

Sources (read 2026-12-14 at law.cornell.edu):
- 26 U.S.C. 737(a)-(d): a partner who receives property other than money recognizes gain
  equal to the lesser of (1) the excess of that property's fair market value over its
  basis in its interest immediately before the distribution "reduced (but not below
  zero) by the amount of money received in the distribution", or (2) its net
  precontribution gain; (b) net precontribution gain is the net gain it would recognize
  under 704(c)(1)(B) if all property it contributed "within 7 years of the distribution"
  (Pub. L. 105-34; 5 years for property contributed on or before June 8, 1997) and still
  held were distributed to another partner; (c)(1) its basis rises by the gain
  immediately before the distribution; (c)(2) the partnership adjusts its basis in that
  contributed property; (d)(1) property it contributed itself is left out of both
  amounts; (d)(2) not to the extent section 751(b) applies.
- 26 CFR 1.737-1(a)-(e): (b)(3) the basis used includes adjustments from the
  distribution itself (section 752 included) other than the 737(c)(1) increase and the
  733(2) decrease; (c)(2)(i) property contributed on or before October 3, 1989 is left
  out; (c)(2)(iv) 704(c)(1)(B) gain or loss recognized in a related distribution is taken
  into account; (d) the gain takes the character of the net precontribution gain,
  netted by character with negative nets disregarded, in proportion. Examples 1, 3 and 4
  are reproduced in the tests. The regulation's text still says five years; the statute
  governs.
- 26 CFR 1.704-4(a), (b), (e)(1): when contributed section 704(c) property goes to another
  partner within the period, the contributor recognizes the gain or loss that would have
  been allocated to it under 704(c) on a sale at fair market value; its basis in its
  interest moves by that amount before section 731, 732 or 737 amounts are figured for
  the same distribution.
- 26 U.S.C. 704(c)(2) and 26 CFR 1.704-4(c)-(e): (c) lists exceptions (liquidations, 708(b)(1)(B)
  terminations, transfers to another partnership, incorporations, undivided interests),
  attested away here; (d)(3) when property of a like kind goes to the contributing partner
  no later than the earlier of the 180th day after the distribution or the due date, with
  extensions, of its return for that year, its 704(c)(1)(B) gain or loss is reduced by the
  built-in gain or loss in the like-kind property ((d)(4) Example: $10,000 reduced by $2,000
  to $8,000); (e)(1)-(3) the partner's basis and the partnership's basis in the distributed
  property move by the amount recognized, immediately before the distribution, whether or
  not a section 754 election is in effect ((e)(4) Example reproduced in the tests).

Each contributed property's 704(c) gain or loss on a sale at fair market value, and its
character, are reviewed inputs (taxora.section704c_traditional can produce the amount).
The built-in gain or loss in like-kind property is a reviewed entry. Marketable securities, a distributed interest in an entity, and the allocation of the
737(c)(2) increase among the contributed properties (1.737-3(c)) are not built: the first
two are attested away and the last is reported as a total for review.
"""
from datetime import date

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .scorp_allocation import _allocate
from fractions import Fraction

SOURCE = "26 U.S.C. 737; 26 CFR 1.737-1, 1.704-4"
ROOT = ("tax_year", "partner", "distribution_date", "basis_in_interest_before", "money_received",
        "property_received", "contributed_property", "like_kind_property", "scope", "source_id",
        "reviewed")
RECEIVED = ("asset_id", "fair_market_value", "contributed_by_partner")
CONTRIBUTED = ("asset_id", "contribution_date", "section_704c_gain_or_loss", "character",
               "distributed_to_another_partner_now")
LIKE_KIND = ("asset_id", "for_contributed_asset_id", "date_received",
             "contributor_return_due_date_with_extensions", "built_in_gain_or_loss",
             "section_1031_like_kind_reviewed")
SCOPE = ("section_751b_does_not_apply", "no_marketable_securities_or_entity_interests",
         "basis_includes_distribution_adjustments_per_1_737_1_b_3",
         "no_1_704_4_c_exception_and_partner_is_the_contributor")


def _day(v, label):
    try:
        d = date.fromisoformat(v) if type(v) is str else None
    except ValueError:
        d = None
    if d is None or d.isoformat() != v:
        raise guided("Sections 704(c)(1)(B) and 737", label,
            f"{label} must be a YYYY-MM-DD date.",
            "Enter " + label + " as YYYY-MM-DD.")
    return d


def _within(contributed, distributed):
    """Whether contributed property is inside the 704(c)(1)(B)/737 look-back period."""
    if contributed <= date(1989, 10, 3):
        return False
    years = 7 if contributed > date(1997, 6, 8) else 5
    try:
        edge = distributed.replace(year=distributed.year - years)
    except ValueError:  # February 29
        edge = date(distributed.year - years, 3, 1)
    return contributed > edge


def calculate(q, expected_digest):
    """Return the 704(c)(1)(B) and 737 amounts for one contributing partner."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Sections 704(c)(1)(B) and 737", "Review digest",
            "Precontribution gain input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Sections 704(c)(1)(B) and 737", "Tax year",
            "Precontribution gain supports tax years 2024 and 2025 only.",
            "Use tax_year 2024 or 2025.")
    shape(q["scope"], SCOPE)
    if any(q["scope"][k] is not True for k in SCOPE):
        raise guided("Sections 704(c)(1)(B) and 737", "Scope",
            "Confirm every precontribution gain scope item.",
            "Review and confirm each scope item.")
    partner = ident(q["partner"])
    when = _day(q["distribution_date"], "Distribution date")
    if when.year != q["tax_year"]:
        raise guided("Sections 704(c)(1)(B) and 737", "Distribution date",
            f"The distribution must be in {q['tax_year']}.",
            f"Enter a {q['tax_year']} distribution date.")
    basis = cents(q["basis_in_interest_before"])
    money = cents(q["money_received"])

    held, recognized_1b, by_char, ids = [], 0, {}, set()
    own_received, received_ids = set(), set()
    for r in rows(q["property_received"], 500):
        shape(r, RECEIVED)
        if ident(r["asset_id"]) in received_ids:
            raise guided("Sections 704(c)(1)(B) and 737", "Distributed property",
                "Duplicate distributed property.",
                "List each distributed property once.")
        received_ids.add(r["asset_id"])
        if type(r["contributed_by_partner"]) is not bool:
            raise guided("Sections 704(c)(1)(B) and 737", "Distributed property",
                "Say whether the partner contributed each property it receives.",
                "Answer whether the partner contributed each property received.")
        if r["contributed_by_partner"]:
            own_received.add(ident(r["asset_id"]))
    lines_1b = []
    for c in rows(q["contributed_property"], 500):
        shape(c, CONTRIBUTED)
        aid = ident(c["asset_id"])
        if aid in ids:
            raise guided("Sections 704(c)(1)(B) and 737", "Contributed property",
                "Duplicate contributed property.",
                "List each contributed property once.")
        ids.add(aid)
        cdate = _day(c["contribution_date"], "Contribution date")
        if cdate > when:
            raise guided("Sections 704(c)(1)(B) and 737", "Contribution date",
                "Property must be contributed before the distribution.",
                "Enter a contribution date before the distribution.")
        amount = cents(c["section_704c_gain_or_loss"], signed=True)
        char = ident(c["character"])
        if type(c["distributed_to_another_partner_now"]) is not bool:
            raise guided("Sections 704(c)(1)(B) and 737", "Contributed property",
                "Say whether each contributed property goes to another partner now.",
                "Answer whether each contributed property goes to another partner now.")
        if aid in own_received:
            if c["distributed_to_another_partner_now"]:
                raise guided("Sections 704(c)(1)(B) and 737", "Contributed property",
                    "A property cannot go both to the partner and to another partner.",
                    "Mark each property as going to the partner or to another partner, not both.")
            continue  # 737(d)(1): left out of the net precontribution gain.
        if not _within(cdate, when):
            continue
        if c["distributed_to_another_partner_now"]:
            lines_1b.append({"asset_id": aid, "character": char, "amount": amount})
            continue  # 1.737-1(c)(2)(iv): already recognized in this distribution.
        held.append(aid)
        by_char[char] = by_char.get(char, 0) + amount
    if own_received - ids:
        raise guided("Sections 704(c)(1)(B) and 737", "Contributed property",
            "List each property the partner contributed and now receives.",
            "List each contributed property that the partner now receives.")

    by_asset = {x["asset_id"]: x for x in lines_1b}
    like_ids = set()
    for k in rows(q["like_kind_property"], 100):
        shape(k, LIKE_KIND)
        kid = ident(k["asset_id"])
        if kid in like_ids or kid in ids:
            raise guided("Sections 704(c)(1)(B) and 737", "Like-kind property",
                "Duplicate like-kind property.",
                "List each like-kind property once.")
        like_ids.add(kid)
        target = by_asset.get(ident(k["for_contributed_asset_id"]))
        if target is None:
            raise guided("Sections 704(c)(1)(B) and 737", "Like-kind property",
                "Like-kind property must match contributed property going to another partner now.",
                "Match it to contributed property going to another partner now.")
        if "reduction" in target:
            raise guided("Sections 704(c)(1)(B) and 737", "Like-kind property",
                "One like-kind property per contributed property; combine them for review.",
                "Combine like-kind properties for one contributed property and review them.")
        if k["section_1031_like_kind_reviewed"] is not True:
            raise guided("Sections 704(c)(1)(B) and 737", "Like-kind property",
                "Confirm the property is of a like kind under section 1031.",
                "Confirm like-kind status under section 1031, or remove the property.")
        got_on = _day(k["date_received"], "Like-kind receipt date")
        due = _day(k["contributor_return_due_date_with_extensions"], "Contributor return due date")
        limit = min(date.fromordinal(when.toordinal() + 180), due)
        if got_on < when or got_on > limit:
            raise guided("Sections 704(c)(1)(B) and 737", "Like-kind property",
                "Like-kind property must reach the contributor by the earlier of 180 days "
                                 "after the distribution or its return due date with extensions.",
                "Check the receipt date against the deadline this message states.")
        built_in = cents(k["built_in_gain_or_loss"], signed=True)
        base = target["amount"]
        if built_in and base and (built_in > 0) != (base > 0):
            raise guided("Sections 704(c)(1)(B) and 737", "Like-kind property",
                "A like-kind built-in amount of the opposite sign needs review.",
                "Review the opposite-sign built-in amount outside the package.")
        cut = min(abs(built_in), abs(base))
        target["reduction"] = cut if base > 0 else -cut
        target["like_kind_asset_id"] = kid
    out_1b = []
    for x in lines_1b:
        net = x["amount"] - x.get("reduction", 0)
        recognized_1b += net
        line = {"asset_id": x["asset_id"], "character": x["character"],
                "gain_or_loss_before_like_kind": usd(x["amount"]),
                "like_kind_reduction": usd(abs(x.get("reduction", 0))),
                "gain_or_loss": usd(net),
                "partnership_basis_adjustment_before_distribution": usd(net)}
        if "like_kind_asset_id" in x:
            line["like_kind_asset_id"] = x["like_kind_asset_id"]
        out_1b.append(line)

    basis_after_1b = basis + recognized_1b
    if basis_after_1b < 0:
        raise guided("Sections 704(c)(1)(B) and 737", "Section 704(c)(1)(B)",
            "A section 704(c)(1)(B) loss cannot take the partner's basis below zero here.",
            "Review the partner's basis and the loss outside the package.")
    npg = max(0, sum(by_char.values()))
    fmv = 0
    for r in q["property_received"]:
        aid = ident(r["asset_id"])
        v = cents(r["fair_market_value"])
        if aid not in own_received:
            fmv += v
    excess = max(0, fmv - max(0, basis_after_1b - money))
    gain = min(excess, npg)
    positive = {k: v for k, v in by_char.items() if v > 0}
    total = sum(positive.values())
    split = _allocate(gain, {k: Fraction(v, total) for k, v in positive.items()}) if gain else {}
    return {"tax_year": q["tax_year"], "partner": partner,
            "section_704c_1b": {"properties": out_1b, "net_gain_or_loss": usd(recognized_1b)},
            "basis_after_section_704c_1b": usd(basis_after_1b),
            "excess_distribution": usd(excess),
            "net_precontribution_gain": usd(npg),
            "section_737_gain": usd(gain),
            "section_737_gain_by_character": {k: usd(v) for k, v in sorted(split.items()) if v},
            "basis_for_section_732": usd(basis_after_1b + gain),
            "contributed_property_in_period": sorted(held),
            "partnership_basis_increase_737c2_total": usd(gain),
            "review": ["Allocate the section 737(c)(2) increase among the contributed property under 1.737-3(c); "
                       "this workpaper gives only the total.",
                       "Apply each 704(c)(1)(B) partnership basis adjustment before any section 734(b) "
                       "adjustment (1.704-4(e)(3))."] + (
                       ["Like-kind property the partner receives now is also counted in its section 737 excess "
                        "distribution here; confirm that treatment."] if like_ids & received_ids else []),
            "source": SOURCE}
