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

Each contributed property's 704(c) gain or loss on a sale at fair market value, and its
character, are reviewed inputs (taxora.section704c_traditional can produce the amount).
Marketable securities, a distributed interest in an entity, and the allocation of the
737(c)(2) increase among the contributed properties (1.737-3(c)) are not built: the first
two are attested away and the last is reported as a total for review.
"""
from datetime import date

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows
from .scorp_allocation import _allocate
from fractions import Fraction

SOURCE = "26 U.S.C. 737; 26 CFR 1.737-1, 1.704-4"
ROOT = ("tax_year", "partner", "distribution_date", "basis_in_interest_before", "money_received",
        "property_received", "contributed_property", "scope", "source_id", "reviewed")
RECEIVED = ("asset_id", "fair_market_value", "contributed_by_partner")
CONTRIBUTED = ("asset_id", "contribution_date", "section_704c_gain_or_loss", "character",
               "distributed_to_another_partner_now")
SCOPE = ("section_751b_does_not_apply", "no_marketable_securities_or_entity_interests",
         "basis_includes_distribution_adjustments_per_1_737_1_b_3")


def _day(v, label):
    try:
        d = date.fromisoformat(v) if type(v) is str else None
    except ValueError:
        d = None
    if d is None or d.isoformat() != v:
        raise WorkpaperError(f"{label} must be a YYYY-MM-DD date.")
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
        raise WorkpaperError("Precontribution gain input changed after review.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if q["tax_year"] != 2025:
        raise WorkpaperError("Precontribution gain supports tax year 2025 only.")
    shape(q["scope"], SCOPE)
    if any(q["scope"][k] is not True for k in SCOPE):
        raise WorkpaperError("Confirm every precontribution gain scope item.")
    partner = ident(q["partner"])
    when = _day(q["distribution_date"], "Distribution date")
    if when.year != 2025:
        raise WorkpaperError("The distribution must be in 2025.")
    basis = cents(q["basis_in_interest_before"])
    money = cents(q["money_received"])

    held, recognized_1b, by_char, ids = [], 0, {}, set()
    own_received, received_ids = set(), set()
    for r in rows(q["property_received"], 500):
        shape(r, RECEIVED)
        if ident(r["asset_id"]) in received_ids:
            raise WorkpaperError("Duplicate distributed property.")
        received_ids.add(r["asset_id"])
        if type(r["contributed_by_partner"]) is not bool:
            raise WorkpaperError("Say whether the partner contributed each property it receives.")
        if r["contributed_by_partner"]:
            own_received.add(ident(r["asset_id"]))
    lines_1b = []
    for c in rows(q["contributed_property"], 500):
        shape(c, CONTRIBUTED)
        aid = ident(c["asset_id"])
        if aid in ids:
            raise WorkpaperError("Duplicate contributed property.")
        ids.add(aid)
        cdate = _day(c["contribution_date"], "Contribution date")
        if cdate > when:
            raise WorkpaperError("Property must be contributed before the distribution.")
        amount = cents(c["section_704c_gain_or_loss"], signed=True)
        char = ident(c["character"])
        if type(c["distributed_to_another_partner_now"]) is not bool:
            raise WorkpaperError("Say whether each contributed property goes to another partner now.")
        if aid in own_received:
            if c["distributed_to_another_partner_now"]:
                raise WorkpaperError("A property cannot go both to the partner and to another partner.")
            continue  # 737(d)(1): left out of the net precontribution gain.
        if not _within(cdate, when):
            continue
        if c["distributed_to_another_partner_now"]:
            recognized_1b += amount
            lines_1b.append({"asset_id": aid, "character": char, "gain_or_loss": usd(amount)})
            continue  # 1.737-1(c)(2)(iv): already recognized in this distribution.
        held.append(aid)
        by_char[char] = by_char.get(char, 0) + amount
    if own_received - ids:
        raise WorkpaperError("List each property the partner contributed and now receives.")

    basis_after_1b = basis + recognized_1b
    if basis_after_1b < 0:
        raise WorkpaperError("A section 704(c)(1)(B) loss cannot take the partner's basis below zero here.")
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
    return {"tax_year": 2025, "partner": partner,
            "section_704c_1b": {"properties": lines_1b, "net_gain_or_loss": usd(recognized_1b)},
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
                       "Raise the partnership's basis in each property distributed under 704(c)(1)(B) by its "
                       "gain (or lower it by its loss) immediately before the distribution (1.704-4(e)(2))."],
            "source": SOURCE}
