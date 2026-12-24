"""Form 709 (2025) Schedule D Computation of Generation-Skipping Transfer Tax: Part 1 column (e),
Part 2 lines 1-8 and Part 3 columns (d)-(g) with the totals, feeding Schedule A Part 4 line 10 and Part II
line 16.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f709--2025.pdf Schedule D;
i709--2025.pdf Schedule D ("Carry your computation to three decimal places (for example, 1.000)";
maximum GST exemption $13,990,000; annual exclusion per donee $19,000).
  Part 1: (e) = (c) - (d). Part 3: (d) = (c) / (b) to three decimals; (e) = 1.000 - (d);
  (f) = (e) x 40%; (g) = (b) x (f); totals: (c) -> Part 2 line 4, (g) -> Schedule A Part 4 line 10 and
  Part II line 16.
  Part 2: 3 = 1 - 2; 7 = 4 + 5 + 6; 8 = 3 - 7.
Rounding: column (d) is rounded half-up at the third decimal (the form says only to carry three
decimals); column (g) is rounded half-up to whole cents.

Items are entered with their net transfer (b = Part 1 column (e)) and the GST exemption allocated (c); the
nontaxable portion (column (d) of Part 1, the annual exclusion allocated gift by gift) is entered and
capped at $19,000 per donee across the items given the same donee.
Refused (ValueError): column (c) above column (b) or above Part 2 line 3; total exemption (Part 2 line 7)
above line 3; line 1 above $13,990,000; an item without a donee; a nontaxable portion above its value
or above $19,000 per donee in total; missing or negative entries; an unreviewed input set.
Part 2 line 5 (automatic allocation to indirect skips, section 2632(c); i709 2025 Schedule D line 5 and
Schedule A Part 3 column (n)) is figured when ``indirect_skips`` is given: in the order the gifts were
made, each indirect skip to a GST trust (or a trust treated as one under election 3) that isn't elected
out (elections 1 and 2) gets the unused exemption left after lines 4 and 6, up to its value ("to the extent
necessary to make the inclusion ratio zero"). A direct skip to a trust has a nontaxable portion only when
the section 2642(c)(2) trust rules are met (``to_trust`` with ``section_2642c2_met``).
ETIP (i709 2025 "Transfers Subject to an ETIP"): an item with etip_open is refused (no GST until the ETIP
closes); an item with etip_close takes its column (c) value at the close (timely return) or at filing (late
return), with no nontaxable portion. Not built: the election-out statement.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import CENT, money

ZERO = Decimal("0.00")
MAX_EXEMPTION_2025 = Decimal("13990000.00")
ANNUAL_EXCLUSION = Decimal("19000.00")
RATE = Decimal("0.40")
ONE = Decimal("1.000")
THOUSANDTH = Decimal("0.001")


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Form 709 Schedule D {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise ValueError(f"Form 709 Schedule D {label} can't be negative.")
    return amount


def schedule_d(*, line1, line2, line5, line6, items, reviewed, indirect_skips=None):
    """items: list of {"item", "donee", "value" (Part 1 c), "nontaxable" (Part 1 d),
    "exemption" (Part 3 c)[, "to_trust", "section_2642c2_met"]}; spouse (gift splitting) items belong
    in the same list. indirect_skips: Schedule A Part 3 gifts in the order made, each {"item",
    "value", "gst_trust": bool, "election": None, "1", "2" or "3"}; line5 is then None."""
    if reviewed is not True:
        raise ValueError("Form 709 Schedule D requires an explicitly reviewed input set.")
    l1 = _amt("Part 2 line 1", line1)
    if l1 > MAX_EXEMPTION_2025:
        raise ValueError("Form 709 Schedule D Part 2 line 1 can't be more than the maximum GST "
                         "exemption of $13,990,000.")
    l3 = l1 - _amt("Part 2 line 2", line2)
    if l3 < 0:
        raise ValueError("Form 709 Schedule D Part 2 line 2 can't be more than line 1.")
    rows = []
    by_donee = {}
    for it in items:
        if not it.get("donee"):
            raise ValueError("Form 709 Schedule D each item must name its donee.")
        if it.get("etip_open"):
            raise ValueError("Form 709 Schedule D: a transfer whose ETIP is still open isn't a GST yet; report the gift "
                             "on Schedule A and the GST on the Form 709 for the year the ETIP closes (i709 2025).")
        etip = it.get("etip_close")
        if etip is not None:
            # i709 2025 "How to report GSTs after the close of an ETIP": column (c) is the value at the close of
            # the ETIP on a timely return, or at the date filed on a late one; column (b) names the year and
            # Schedule A item that reported the gift portion.
            keys = {"closed_on", "value_at_close", "late_filed_value", "gift_year", "schedule_a_item"}
            if type(etip) is not dict or set(etip) != keys or "value" in it:
                raise ValueError("Form 709 Schedule D ETIP item needs etip_close with " + ", ".join(sorted(keys))
                                 + " (late_filed_value None on a timely return), and no separate value.")
            if not etip["closed_on"] or not etip["gift_year"] or not etip["schedule_a_item"]:
                raise ValueError("Form 709 Schedule D ETIP item: give the close date and the year and Schedule A item "
                                 "of the gift.")
            # The late-filed value applies only when GST exemption is being allocated on that late return.
            allocating = money(str(it.get("exemption") or "0")) > 0
            if etip["late_filed_value"] is not None and not allocating:
                raise ValueError("Form 709 Schedule D ETIP item: the value at filing applies only when GST exemption "
                                 "is allocated on a late return; otherwise use the value at the close.")
            raw_value = etip["late_filed_value"] if etip["late_filed_value"] is not None else etip["value_at_close"]
            if it.get("nontaxable") not in (None, "0", 0, "0.00"):
                raise ValueError("Form 709 Schedule D ETIP item: no annual exclusion here; it went with the gift "
                                 "portion when the gift was reported.")
            it = dict(it, value=raw_value, nontaxable="0")
        value = _amt(f"item {it.get('item')} value", it.get("value"))
        nontax = _amt(f"item {it.get('item')} nontaxable portion", it.get("nontaxable"))
        if nontax > value:
            raise ValueError("Form 709 Schedule D nontaxable portion can't be more than the value.")
        to_trust = it.get("to_trust", False)
        if type(to_trust) is not bool:
            raise ValueError("Form 709 Schedule D to_trust must be true or false.")
        if to_trust:
            met = it.get("section_2642c2_met")
            if type(met) is not bool:
                raise ValueError("Form 709 Schedule D: a direct skip to a trust needs section_2642c2_met (true or "
                                 "false).")
            if nontax and not met:
                raise ValueError("Form 709 Schedule D: a direct skip to a trust has no nontaxable portion unless the "
                                 "trust meets section 2642(c)(2) (income and corpus only for the skip person while "
                                 "alive, and included in that person's gross estate).")
        by_donee[it["donee"]] = by_donee.get(it["donee"], ZERO) + nontax
        if by_donee[it["donee"]] > ANNUAL_EXCLUSION:
            raise ValueError("Form 709 Schedule D nontaxable portions for a donee can't exceed "
                             "$19,000 in total.")
        b = value - nontax
        c = _amt(f"item {it.get('item')} exemption", it.get("exemption"))
        if c > b:
            raise ValueError("Form 709 Schedule D exemption allocated (column c) can't be more "
                             "than the net transfer (column b).")
        d = (c / b).quantize(THOUSANDTH, rounding=ROUND_HALF_UP) if b > 0 else ZERO
        e = ONE - d
        f = e * RATE
        g = (b * f).quantize(CENT, rounding=ROUND_HALF_UP)
        rows.append({"item": it.get("item"), "b": b, "c": c, "d": d, "e": e, "f": f, "g": g})
    l4 = sum((r["c"] for r in rows), ZERO)
    automatic = None
    if indirect_skips is not None:
        if line5 is not None:
            raise ValueError("Form 709 Schedule D Part 2 line 5 is figured from indirect_skips; leave line5 None.")
        if l4 > l3:
            raise ValueError("Form 709 Schedule D Part 2 line 4 can't be more than line 3.")
        # Line 6 (other allocations, entered) is taken out first, so line 7 never passes line 3.
        remaining = l3 - l4 - _amt("Part 2 line 6", line6)
        if remaining < ZERO:
            raise ValueError("Form 709 Schedule D Part 2 lines 4 and 6 can't be more than line 3.")
        automatic = []
        for i, sk in enumerate(indirect_skips, 1):
            if type(sk) is not dict or set(sk) != {"item", "value", "gst_trust", "election"}:
                raise ValueError(f"Form 709 indirect skip {i} needs item, value, gst_trust and election.")
            if type(sk["gst_trust"]) is not bool or sk["election"] not in (None, "1", "2", "3"):
                raise ValueError(f"Form 709 indirect skip {i}: gst_trust is true or false and election is None, "
                                 "1, 2 or 3 (i709 2025, column (n)).")
            value = _amt(f"indirect skip {i} value", sk["value"])
            applies = (sk["gst_trust"] or sk["election"] == "3") and sk["election"] not in ("1", "2")
            allocated = min(value, remaining) if applies else ZERO
            remaining -= allocated
            automatic.append({"item": sk["item"], "value": value, "allocated": allocated})
        l5 = sum((a["allocated"] for a in automatic), ZERO)
    else:
        l5 = _amt("Part 2 line 5", line5)
    l7 = l4 + l5 + _amt("Part 2 line 6", line6)
    if l7 > l3:
        raise ValueError("Form 709 Schedule D Part 2 line 7 can't be more than line 3.")
    total_g = sum((r["g"] for r in rows), ZERO)
    return {"part2": {"3": l3, "4": l4, "5": l5, "7": l7, "8": l3 - l7}, "rows": rows,
            "automatic_allocation": automatic,
            "total_exemption_claimed": l4, "total_gst_tax": total_g,
            "schedule_a_part4_line_10": total_g, "part2_line_16": total_g}
