"""Form 1116 (2025), Foreign Tax Credit (individual, estate, trust): Part III (lines 9-24) per separate category and Part IV (lines 25-35).

Sources (pinned): f1116--2025 and i1116, data/irs-v1b-sources-sha256.json.
  Part III per category: line 11 = 9 + 10 (line 10 is blank for section 951A income); line 14 = 11 - 12 + 13; line 17 = 15 + 16
  (zero or less: line 19 = 0); line 19 = 17 / 18 rounded to four places (0.8756782 -> 0.8757), "1" when line 17 is more than line 18;
  line 21 = 20 x 19 (cent, half up); line 23 = 21 + 22; line 24 = smaller of 14 and 23.
  Part IV: line 32 = sum of the category line 24 amounts (lines 25-31); line 33 = smaller of line 20 and line 32;
  line 35 = 33 - 34 (Schedule 3 line 1).
Refused (ValueError): an unknown category; a category with taxes paid to a sanctioned country (flag); taxable income taxed at the lower
qualified dividend/capital gain rates or Form 8978 / lump-sum cases (the line 18 and line 20 adjustments aren't built); more than one
line 20 value across categories; negative amounts on lines 9, 10, 13, 18, 20; an unreviewed input.
Entered, not computed: Part I net foreign source income (line 15), line 12 reductions, line 16 adjustments, line 18 (taxable income
less Schedule 1-A), line 20 (regular tax), line 22 (section 960(c)), line 34 (boycott reduction).
Line 18 for individuals: line18_worksheet (i1116 2025 Line 18 and the Worksheet for Line 18, from the Qualified Dividends and
Capital Gain Tax Worksheet or the Schedule D Tax Worksheet, with the adjustment exception election). The matching line 1a
adjustments (0.4054 / 0.5405, Worksheets A and B) stay inside the entered line 15.
Not built: Part I/II source allocation, Schedule B carryover tracking, the line 1a rate adjustments, the de minimis exemption test.
"""
from decimal import Decimal

from taxora.money import CENT, money

ZERO = Decimal("0.00")
CATEGORIES = {"951a": "25", "foreign_branch": "26", "passive": "27", "general": "28", "901j": "29",
              "treaty_resourced": "30", "lump_sum": "31"}
FOUR = Decimal("0.0001")


def _a(label, v, signed=False):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0 and not signed:
        raise ValueError(f"Form 1116 {label} cannot be negative.")
    return m


def category_credit(*, category, taxes_paid_line9, carryover_line10="0", reduction_line12="0", reclassified_line13="0",
                    foreign_income_line15, adjustments_line16="0", taxable_income_line18, regular_tax_line20,
                    increase_line22="0", sanctioned_country_taxes=False, qdcg_adjustment_needed=False, reviewed):
    if reviewed is not True:
        raise ValueError("Form 1116 requires an explicitly reviewed input set.")
    if category not in CATEGORIES:
        raise ValueError("Form 1116 unknown category: " + str(category))
    if sanctioned_country_taxes:
        raise ValueError("Form 1116 taxes paid to sanctioned countries are excluded and not built.")
    if qdcg_adjustment_needed or category == "lump_sum":
        raise ValueError("Form 1116: figure line 18 with line18_worksheet (qualified dividends and capital gains); the "
                         "lump-sum distribution category is not built.")
    l9 = _a("line 9", taxes_paid_line9)
    l10 = ZERO if category == "951a" else _a("line 10", carryover_line10)
    l14 = l9 + l10 - _a("line 12", reduction_line12) + _a("line 13", reclassified_line13)
    l17 = _a("line 15", foreign_income_line15, True) + _a("line 16", adjustments_line16, True)
    l18 = _a("line 18", taxable_income_line18)
    if l17 <= 0 or l18 == 0:
        l19 = Decimal("0")
    elif l17 > l18:
        l19 = Decimal("1")
    else:
        l19 = (l17 / l18).quantize(FOUR, rounding="ROUND_HALF_UP")
    l20 = _a("line 20", regular_tax_line20)
    l21 = (l20 * l19).quantize(CENT, rounding="ROUND_HALF_UP")
    l23 = l21 + _a("line 22", increase_line22)
    return {"category": category, "line14": l14, "line17": l17, "line19": l19, "line20": l20, "line21": l21, "line23": l23,
            "line24": max(ZERO, min(l14, l23))}


def summary(categories, *, boycott_reduction_line34="0", reviewed):
    if reviewed is not True:
        raise ValueError("Form 1116 requires an explicitly reviewed input set.")
    if not categories:
        raise ValueError("Form 1116 needs at least one category.")
    if len({c["line20"] for c in categories}) > 1:
        raise ValueError("Form 1116 line 20 must be the same on every category.")
    seen = [c["category"] for c in categories]
    if len(set(seen)) != len(seen):
        raise ValueError("Form 1116 a category can be used only once.")
    rows = {CATEGORIES[c["category"]]: c["line24"] for c in categories}
    l32 = sum(rows.values(), ZERO)
    l33 = min(categories[0]["line20"], l32)
    l35 = l33 - _a("line 34", boycott_reduction_line34)
    if l35 < 0:
        raise ValueError("Form 1116 line 34 can't exceed line 33.")
    return {"lines25_31": rows, "line32": l32, "line33": l33, "line35": l35}


EXCEPTION_LIMIT = {"mfj": Decimal(394600), "qss": Decimal(394600), "mfs": Decimal(197300), "single": Decimal(197300),
                   "hoh": Decimal(197300)}


def line18_worksheet(*, form1040_line11b, form1040_line14, schedule1a_line37="0", filing_status, method, worksheet,
                     foreign_qd_and_net_capital_gain="0", elect_adjustment_exception=False):
    """Form 1116 line 18 for individuals (i1116 2025, Line 18 and the Worksheet for Line 18).
    method: "qdcgt" (worksheet = the Qualified Dividends and Capital Gain Tax Worksheet line_candidates: lines 5, 9, 17, 20,
    23, 24), "sdtw" (the Schedule D Tax Worksheet: lines 18, 22, 30, 33, 39, 42, 45, 46) or "ordinary".
    The worksheet is needed when QDCGT line 5 > 0 and line 23 < line 24 (SDTW line 18 > 0 and line 45 < line 46). With the
    adjustment exception (that line 5 / line 18 at most $394,600 MFJ/QSS or $197,300 otherwise, and foreign qualified
    dividends plus foreign net capital gain under $20,000) the filer may elect not to adjust: line 18 is then the plain
    amount (and the foreign amounts on line 1a must also be unadjusted, as entered). Returns (line 18, worksheet)."""
    if filing_status not in EXCEPTION_LIMIT:
        raise ValueError("Form 1116 line 18: unsupported filing status.")
    base = _a("Form 1040 line 11b", form1040_line11b, True) - _a("Form 1040 line 14", form1040_line14) \
        + _a("Schedule 1-A line 37", schedule1a_line37)
    plain = max(ZERO, base)
    if method == "ordinary":
        return plain, None
    if method not in ("qdcgt", "sdtw") or not isinstance(worksheet, dict):
        raise ValueError("Form 1116 line 18: method must be qdcgt, sdtw or ordinary, with that worksheet's lines.")
    w = {k: _a(f"worksheet line {k}", v) for k, v in worksheet.items() if k.isdigit()}
    g = lambda k: w.get(k, ZERO)
    if method == "qdcgt":
        needed = g("5") > 0 and g("23") < g("24")
        test_line = g("5")
        lines = {"2": ZERO, "4": ZERO, "6": g("20"), "8": g("17"), "10": g("9")}
    else:
        needed = g("18") > 0 and g("45") < g("46")
        test_line = g("18")
        lines = {"2": g("42"), "4": g("39"), "6": g("33"), "8": g("30"), "10": g("22")}
    if not needed:
        return plain, {"needed": False}
    exception = test_line <= EXCEPTION_LIMIT[filing_status] and _a("foreign qualified dividends and net capital gain",
                                                                   foreign_qd_and_net_capital_gain) < Decimal(20000)
    if elect_adjustment_exception:
        if not exception:
            raise ValueError("Form 1116: the adjustment exception doesn't apply (i1116 2025 Line 18 tests).")
        return plain, {"needed": True, "adjustment_exception": True}
    ws = {"1": base, **lines}
    ws["3"] = (ws["2"] * Decimal("0.2432")).quantize(CENT, rounding="ROUND_HALF_UP")
    ws["5"] = (ws["4"] * Decimal("0.3243")).quantize(CENT, rounding="ROUND_HALF_UP")
    ws["7"] = (ws["6"] * Decimal("0.4595")).quantize(CENT, rounding="ROUND_HALF_UP")
    ws["9"] = (ws["8"] * Decimal("0.5946")).quantize(CENT, rounding="ROUND_HALF_UP")
    ws["11"] = ws["3"] + ws["5"] + ws["7"] + ws["9"] + ws["10"]
    ws["12"] = max(ZERO, ws["1"] - ws["11"])
    return ws["12"], {"needed": True, "adjustment_exception": False, "exception_available": exception, "lines": ws}

