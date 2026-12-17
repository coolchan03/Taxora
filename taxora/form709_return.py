"""Form 709 (2025) return core: Schedules A, B, C and D and the Part II tax. Core math only.

Sources, read in full from the 2025 IRS PDFs (kept outside the repo):
  - f709--2025.pdf: Schedule A Parts 1-3 columns (g) value, (h) half for split gifts,
    (i) net transfer = (g) - (h); Part 4 lines 1-11; Schedule B lines 1-3; Schedule C
    lines 1-5; Schedule D Parts 1-3; Part II Tax Computation lines 1-20a.
  - i709--2025.pdf:
      * annual exclusion $19,000 per donee, present interests only; $190,000 for a
        spouse who is not a U.S. citizen; none for future interests;
      * gift splitting: if elected, all gifts to third parties made during the year
        must be split; a split gift's exclusion is no more than the smaller of your
        half or $19,000 (Part 4, line 2);
      * line 4 marital deduction: gifts to a U.S. citizen spouse with column (l)
        checked (Parts 1 and 3 only; never a spouse who is not a citizen);
        line 5 the exclusions on those gifts; line 7 charitable gifts (column (k))
        less their exclusions; line 10 GST tax on direct skips (section 2515);
      * Schedule B line 2 = the part of total specific exemption over $30,000;
      * Schedule C: basic exclusion $13,990,000 + DSUE + restored exclusion, and the
        tentative tax on that total goes to Part II line 7 ($5,541,800 with neither);
      * Schedule D: GST exemption $13,990,000 for 2025; the nontaxable portion of a
        direct skip is the annual exclusion allocated gift by gift in chronological
        order; column (d) is carried to three decimal places; inclusion ratio =
        1.000 - (d); applicable rate = ratio x 40%; GST tax = net transfer x rate;
        Part 3 column (c) total may not exceed Part 2 line 3.
      * Part II line 10: 20% of the specific exemption allowed for gifts made after
        September 8, 1976 and before January 1, 1977.

The caller lists each gift in chronological order and says which Schedule A part it
belongs on, who the donee is and what kind of donee, whether it is a present or future
interest, and whether it is split. Valuation, trust qualification, QTIP elections,
indirect skip and ETIP rules, and Notices of Allocation stay with the caller and are
listed in KNOWN_ISSUES.md (E-8 onward).
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.form709_tax import BASIC_EXCLUSION_2025, gift_tax, tentative_tax
from taxora.money import CENT, arithmetic_context, money

FORM = "Form 709"
ZERO = Decimal("0.00")
ANNUAL_EXCLUSION_2025 = Decimal("19000.00")
NONCITIZEN_SPOUSE_EXCLUSION_2025 = Decimal("190000.00")
GST_EXEMPTION_2025 = BASIC_EXCLUSION_2025
GST_RATE = Decimal("0.40")
SPECIFIC_EXEMPTION_FLOOR = Decimal("30000.00")
DONEE_KINDS = ("individual", "us_citizen_spouse", "noncitizen_spouse", "charity")
SPOUSE_KINDS = ("us_citizen_spouse", "noncitizen_spouse")


def _m(value, name):
    try:
        result = money(value if isinstance(value, (str, int)) else str(value))
    except ValueError as exc:
        raise ValueError(f"{name}: {exc}") from None
    if result < ZERO:
        raise ValueError(f"{name} must not be negative.")
    return result


def _half(value):
    with localcontext(arithmetic_context()):
        return (value / 2).quantize(CENT, rounding=ROUND_HALF_UP)


def _rows(gifts, gift_splitting):
    rows = []
    for n, g in enumerate(gifts, start=1):
        part = g.get("part")
        if part not in (1, 2, 3):
            raise ValueError(f"Gift {n}: part must be 1, 2 or 3.")
        donee = g.get("donee")
        if not donee:
            raise ValueError(f"Gift {n}: name the donee.")
        kind = g.get("donee_kind", "individual")
        if kind not in DONEE_KINDS:
            raise ValueError(f"Gift {n}: donee_kind must be one of {DONEE_KINDS}.")
        interest = g.get("interest")
        if interest not in ("present", "future"):
            raise ValueError(f"Gift {n}: interest must be 'present' or 'future'.")
        split = bool(g.get("split"))
        from_spouse = bool(g.get("from_spouse"))
        marital = bool(g.get("marital"))
        if split and from_spouse:
            raise ValueError(f"Gift {n}: a gift is either the donor's split gift or the spouse's, not both.")
        if (split or from_spouse) and not gift_splitting:
            raise ValueError(f"Gift {n}: split gifts need the gift-splitting election.")
        if kind in SPOUSE_KINDS and (split or from_spouse):
            raise ValueError(f"Gift {n}: a gift to the spouse cannot be split.")
        if gift_splitting and kind not in SPOUSE_KINDS and not (split or from_spouse):
            raise ValueError(f"Gift {n}: with gift splitting elected, every gift to a third party must be split.")
        if marital and kind != "us_citizen_spouse":
            raise ValueError(f"Gift {n}: the marital deduction (column (l)) is only for a U.S. citizen spouse.")
        if part == 2 and (kind != "individual"):
            raise ValueError(f"Gift {n}: Part 2 direct skips go to individual skip persons only.")
        g_value = _m(g.get("value"), f"Gift {n} value")
        h_value = _half(g_value) if (split or from_spouse) else ZERO
        rows.append({"item": n, "part": part, "donee": donee, "kind": kind, "interest": interest,
                     "split": split, "from_spouse": from_spouse, "marital": marital,
                     "gst_exclusion_allowed": bool(g.get("gst_exclusion_allowed", True)),
                     "gst_allocated": g.get("gst_allocated"),
                     "g": g_value, "h": h_value, "i": g_value - h_value})
    return rows


def _exclusions(rows):
    """Allocate each donee's exclusion to its present-interest gifts in listed order."""
    by_donee = {}
    for r in rows:
        d = by_donee.setdefault(r["donee"], {"kind": r["kind"], "parts": set(), "marital": set(),
                                             "rows": []})
        if d["kind"] != r["kind"]:
            raise ValueError(f"Donee {r['donee']!r} is listed with two donee kinds.")
        d["parts"].add(r["part"])
        d["marital"].add(r["marital"])
        d["rows"].append(r)
    out = {}
    for donee, d in by_donee.items():
        if 2 in d["parts"] and len(d["parts"]) > 1:
            raise ValueError(f"Donee {donee!r} is on Part 2 and another part; list a skip person on Part 2 only.")
        if len(d["marital"]) > 1:
            raise ValueError(f"Gifts to {donee!r} mix marital and non-marital items; enter them separately.")
        cap = NONCITIZEN_SPOUSE_EXCLUSION_2025 if d["kind"] == "noncitizen_spouse" else ANNUAL_EXCLUSION_2025
        left = cap
        for r in d["rows"]:
            take = min(r["i"], left) if r["interest"] == "present" else ZERO
            r["exclusion"] = take
            left -= take
        out[donee] = cap - left
    return out


def schedule_a(gifts, *, gift_splitting=False, gst_tax_line10=ZERO):
    """Schedule A Parts 1-3 rows and Part 4 lines 1-9 (line 10/11 need Schedule D)."""
    rows = _rows(gifts, gift_splitting)
    exclusions = _exclusions(rows)
    totals = {p: sum((r["i"] for r in rows if r["part"] == p), ZERO) for p in (1, 2, 3)}
    l1 = totals[1] + totals[2] + totals[3]
    l2 = sum(exclusions.values(), ZERO)
    l3 = l1 - l2
    marital = [r for r in rows if r["marital"]]
    l4 = sum((r["i"] for r in marital), ZERO)
    l5 = sum((r["exclusion"] for r in marital), ZERO)
    l6 = l4 - l5
    charity = [r for r in rows if r["kind"] == "charity"]
    l7 = sum((r["i"] - r["exclusion"] for r in charity), ZERO)
    l8 = l6 + l7
    l9 = l3 - l8
    l10 = _m(gst_tax_line10, "Line 10 GST tax")
    part4 = {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8": l8, "9": l9,
             "10": l10, "11": l9 + l10}
    return {"rows": rows, "exclusions_by_donee": exclusions,
            "part_totals": {"1": totals[1], "2": totals[2], "3": totals[3]}, "part4": part4}


def schedule_b(prior_periods):
    """Schedule B lines 1-3. prior_periods: dicts with credit, specific_exemption, taxable_gifts."""
    c = d = e = ZERO
    for n, p in enumerate(prior_periods, start=1):
        c += _m(p.get("credit", "0"), f"Prior period {n} credit")
        d += _m(p.get("specific_exemption", "0"), f"Prior period {n} specific exemption")
        e += _m(p.get("taxable_gifts", "0"), f"Prior period {n} taxable gifts")
    l2 = max(d - SPECIFIC_EXEMPTION_FLOOR, ZERO)
    return {"1c": c, "1d": d, "1e": e, "2": l2, "3": e + l2}


def schedule_c(*, dsue_applied="0", restored_exclusion="0"):
    """Schedule C lines 1-5: applicable credit on basic exclusion + DSUE + restored amount."""
    l1 = BASIC_EXCLUSION_2025
    l2 = _m(dsue_applied, "DSUE applied")
    l3 = _m(restored_exclusion, "Restored exclusion amount")
    l4 = l1 + l2 + l3
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5": tentative_tax(l4)}


def schedule_d(rows, *, prior_gst_used="0", automatic_allocation_part3="0", other_allocation="0"):
    """Schedule D Parts 1-3 for the direct skips on Schedule A Part 2.

    Column (c) GST exemption allocated: the caller's gst_allocated per gift, or, when none
    is given, the automatic allocation for direct skips (section 2632(b)) of the exemption
    still unused, enough to bring the inclusion ratio to zero, in listed order.
    """
    l1 = GST_EXEMPTION_2025
    l2 = _m(prior_gst_used, "GST exemption used before this return")
    if l2 > l1:
        raise ValueError("Prior GST exemption use exceeds the maximum allowable exemption.")
    l3 = l1 - l2
    l5 = _m(automatic_allocation_part3, "Automatic allocation to Part 3 transfers")
    l6 = _m(other_allocation, "Other allocation (Notice of Allocation)")
    available = l3 - l5 - l6
    if available < ZERO:
        raise ValueError("GST exemption allocated on lines 5 and 6 exceeds the exemption available.")
    part1, part3 = [], []
    for r in (r for r in rows if r["part"] == 2):
        nontaxable = r["exclusion"] if r["gst_exclusion_allowed"] else ZERO
        net = r["i"] - nontaxable
        part1.append({"item": r["item"], "c": r["i"], "d": nontaxable, "e": net})
        if r["gst_allocated"] is None:
            alloc = min(net, available)
        else:
            alloc = _m(r["gst_allocated"], f"Gift {r['item']} GST exemption allocated")
            if alloc > net:
                raise ValueError(f"Gift {r['item']}: GST exemption allocated exceeds the net transfer.")
        if alloc > available:
            raise ValueError("GST exemption allocated exceeds the exemption available (Part 2, line 3).")
        available -= alloc
        with localcontext(arithmetic_context()):
            ratio_d = (alloc / net).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP) if net else Decimal("1.000")
            inclusion = Decimal("1.000") - ratio_d
            rate_f = inclusion * GST_RATE
            tax = (net * rate_f).quantize(CENT, rounding=ROUND_HALF_UP)
        part3.append({"item": r["item"], "b": net, "c": alloc, "d": ratio_d, "e": inclusion,
                      "f": rate_f, "g": tax})
    l4 = sum((p["c"] for p in part3), ZERO)
    l7 = l4 + l5 + l6
    part2 = {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8": l3 - l7}
    return {"part1": part1, "part2": part2, "part3": part3,
            "gst_tax": sum((p["g"] for p in part3), ZERO)}


def form709(gifts, *, gift_splitting=False, prior_periods=(), dsue_applied=None,
            restored_exclusion=None, nonresident_noncitizen=False, specific_exemption_1976="0",
            foreign_gift_tax_credit="0", prepaid="0", prior_gst_used="0",
            automatic_allocation_part3="0", other_gst_allocation="0") -> dict:
    """Form 709 (2025) Schedules A-D and Part II lines 1-20a from the listed gifts."""
    a = schedule_a(gifts, gift_splitting=gift_splitting)
    d = schedule_d(a["rows"], prior_gst_used=prior_gst_used,
                   automatic_allocation_part3=automatic_allocation_part3,
                   other_allocation=other_gst_allocation)
    a = schedule_a(gifts, gift_splitting=gift_splitting, gst_tax_line10=d["gst_tax"])
    b = schedule_b(prior_periods)
    c = None
    if nonresident_noncitizen:
        if dsue_applied is not None or restored_exclusion is not None:
            raise ValueError("A nonresident who is not a citizen cannot use DSUE or a restored exclusion.")
        line7 = ZERO
    elif dsue_applied is not None or restored_exclusion is not None:
        c = schedule_c(dsue_applied=dsue_applied or "0", restored_exclusion=restored_exclusion or "0")
        line7 = c["5"]
    else:
        line7 = None
    line10 = _m(specific_exemption_1976, "Specific exemption after Sept 8, 1976") * Decimal("0.20")
    with localcontext(arithmetic_context()):
        line10 = line10.quantize(CENT, rounding=ROUND_HALF_UP)
    tax = gift_tax(sched_a_line11_current_taxable=str(a["part4"]["11"]),
                   sched_b_line3_prior_taxable=str(b["3"]),
                   line7_applicable_credit=None if line7 is None else str(line7),
                   line8_prior_credits=str(b["1c"]), line10_specific_exemption=str(line10),
                   line13_foreign_credit=str(_m(foreign_gift_tax_credit, "Foreign gift tax credit")),
                   line16_gst_tax=str(d["gst_tax"]), line18_prepaid=str(_m(prepaid, "Prepaid tax")))
    l17 = tax["17"]
    l18 = _m(prepaid, "Prepaid tax")
    part2 = dict(tax)
    part2.update({"1": a["part4"]["11"], "2": b["3"], "8": b["1c"], "10": line10,
                  "13": _m(foreign_gift_tax_credit, "Foreign gift tax credit"),
                  "16": d["gst_tax"], "18": l18, "20a": max(l18 - l17, ZERO)})
    return {"schedule_a": a, "schedule_b": b, "schedule_c": c, "schedule_d": d, "part2": part2}
