"""Form 1116 (2025), Foreign Tax Credit (individual, estate, trust): Part III (lines 9-24) per separate category and Part IV (lines 25-35).

Sources (pinned): f1116--2025 and i1116, data/irs-v1b-sources-sha256.json.
  Part III per category: line 11 = 9 + 10 (line 10 is blank for section 951A income); line 14 = 11 - 12 + 13; line 17 = 15 + 16
  (zero or less: line 19 = 0); line 19 = 17 / 18 rounded to four places (0.8756782 -> 0.8757), "1" when line 17 is more than line 18;
  line 21 = 20 x 19 (cent, half up); line 23 = 21 + 22; line 24 = smaller of 14 and 23.
  Part IV: line 32 = sum of the category line 24 amounts (lines 25-31); line 33 = smaller of line 20 and line 32;
  line 35 = 33 - 34 (Schedule 3 line 1).
Refused (ValueError): an unknown category; a category with taxes paid to a sanctioned country (flag); taxable income taxed at the lower
qualified dividend/capital gain rates or Form 8978 cases in category_credit (use line18_worksheet; lump-sum distributions use
lump_sum_credit, the i1116 Worksheet for Lump-Sum Distributions); more than one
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
                         "lump-sum distribution category uses lump_sum_credit.")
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


def lump_sum_credit(*, taxes_paid_line9, foreign_source_form4972_lines_6_12, form4972_line6, form4972_line12,
                    form4972_line30, reviewed):
    """Category g, lump-sum distributions taxed on Form 4972: the Worksheet for Lump-Sum Distributions (i1116 2025).
    Line 1 = Form 1116 line 8 (taxes_paid_line9, Part II taxes on the distribution only); line 2 = the foreign-source
    part of Form 4972 lines 6 + 12 (line 17); line 3 = Form 4972 lines 6 + 12 from all sources (line 18); line 4 =
    line 2 / line 3 to four places, 1 when line 2 is at least line 3 (line 19); line 5 = Form 4972 line 30 (line 20);
    line 6 = line 5 x line 4 (line 21); line 7 = smaller of lines 1 and 6 (line 24, marked LSD). Carryovers and the
    line 12 and 13 entries aren't on the worksheet, so they aren't taken here."""
    if reviewed is not True:
        raise ValueError("Form 1116 requires an explicitly reviewed input set.")
    w1 = _a("lump-sum worksheet line 1", taxes_paid_line9)
    w2 = _a("lump-sum worksheet line 2", foreign_source_form4972_lines_6_12)
    w3 = _a("Form 4972 line 6", form4972_line6) + _a("Form 4972 line 12", form4972_line12)
    if w2 > w3:
        raise ValueError("Form 1116 lump-sum worksheet: the foreign-source part can't be more than Form 4972 "
                         "lines 6 and 12.")
    if w3 == 0:
        w4 = Decimal("0")
    elif w2 >= w3:
        w4 = Decimal("1")
    else:
        w4 = (w2 / w3).quantize(FOUR, rounding="ROUND_HALF_UP")
    w5 = _a("Form 4972 line 30", form4972_line30)
    w6 = (w5 * w4).quantize(CENT, rounding="ROUND_HALF_UP")
    w7 = min(w1, w6)
    return {"category": "lump_sum", "line14": w1, "line17": w2, "line18": w3, "line19": w4, "line20": w5,
            "line21": w6, "line23": w6, "line24": w7, "worksheet": {"1": w1, "2": w2, "3": w3, "4": w4, "5": w5,
                                                                   "6": w6, "7": w7}}


def summary(categories, *, boycott_reduction_line34="0", reviewed):
    if reviewed is not True:
        raise ValueError("Form 1116 requires an explicitly reviewed input set.")
    if not categories:
        raise ValueError("Form 1116 needs at least one category.")
    if len({c["line20"] for c in categories if c["category"] not in ("lump_sum", "901j")}) > 1:
        raise ValueError("Form 1116 line 20 must be the same on every category (other than lump-sum "
                         "distributions, whose line 20 is Form 4972 line 30).")
    seen = [c["category"] for c in categories]
    if len(set(seen)) != len(seen):
        raise ValueError("Form 1116 a category can be used only once.")
    regular = [c for c in categories if c["category"] not in ("lump_sum", "901j")]
    if not regular:
        raise ValueError("Form 1116: Part IV goes on a Form 1116 other than category g or e (i1116 2025 Part IV, "
                         "Exception); a summary for g and e alone isn't built.")
    rows = {CATEGORIES[c["category"]]: c["line24"] for c in categories}
    l32 = sum(rows.values(), ZERO)
    l33 = min(regular[0]["line20"], l32)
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


AMT_EXCEPTION_LIMIT = {"mfs": Decimal(119550)}
AMT_EXCEPTION_DEFAULT = Decimal(239100)


def amt_line18_worksheet(*, form6251_line4, part3_lines=None, filing_status, foreign_qd_and_net_capital_gain="0",
                         elect_adjustment_exception=False):
    """AMT Form 1116 line 18 (i6251 2025, Line 8, Step 4 and the Instructions for AMT Worksheet for Line 18).
    Line 18 is Form 6251 line 4 unless Part III was completed with line 38 smaller than line 39 and line 17 more than
    zero; then the i1116 Worksheet for Line 18 is used with line 1 = Form 6251 line 4, lines 2-3 skipped, line 4 = Form
    6251 line 36 (x 0.1071), line 6 = line 33 (x 0.2857), line 8 = line 30 (x 0.4643) and line 10 = line 23. No worksheet
    is needed when the adjustment exception is elected and Form 6251 line 17 is at most $239,100 ($119,550 MFS).
    part3_lines: the Form 6251 Part III lines (amt_6251.part3()["lines"]), None when Part III wasn't completed."""
    if filing_status not in EXCEPTION_LIMIT:
        raise ValueError("AMT Form 1116 line 18: unsupported filing status.")
    l4 = _a("Form 6251 line 4", form6251_line4, True)
    plain = max(ZERO, l4)
    if not part3_lines:
        return plain, {"needed": False}
    p = {k: _a(f"Form 6251 line {k}", v) for k, v in part3_lines.items()}
    g = lambda k: p.get(k, ZERO)
    if not (g("38") < g("39") and g("17") > 0):
        return plain, {"needed": False}
    exception = (g("17") <= AMT_EXCEPTION_LIMIT.get(filing_status, AMT_EXCEPTION_DEFAULT)
                 and _a("foreign qualified dividends and net capital gain", foreign_qd_and_net_capital_gain) < 20000)
    if elect_adjustment_exception:
        if not exception:
            raise ValueError("AMT Form 1116: the adjustment exception doesn't apply (i6251 2025 Step 4 tests).")
        return plain, {"needed": True, "adjustment_exception": True}
    q = lambda v, r: (v * Decimal(r)).quantize(CENT, rounding="ROUND_HALF_UP")
    ws = {"1": l4, "4": g("36"), "6": g("33"), "8": g("30"), "10": g("23")}
    ws["5"], ws["7"], ws["9"] = q(ws["4"], "0.1071"), q(ws["6"], "0.2857"), q(ws["8"], "0.4643")
    ws["11"] = ws["5"] + ws["7"] + ws["9"] + ws["10"]
    ws["12"] = max(ZERO, ws["1"] - ws["11"])
    return ws["12"], {"needed": True, "adjustment_exception": False, "exception_available": exception, "lines": ws}


TRUST_AMT_EXCEPTION_LIMIT = Decimal(239100)


def trust_amt_line18_worksheet(*, schedule_i_line27, part_iv=None, foreign_qd_and_net_capital_gain="0",
                               elect_adjustment_exception=False):
    """Estate or trust AMT Form 1116 line 18 (i1041si 2025, Line 51, Step 6). Line 18 is Schedule I line 27 unless Part IV
    was completed with line 60 more than zero and line 81 smaller than line 82; then the AMT Worksheet for Line 18: line 1
    = Schedule I line 27, lines 2-3 skipped, line 4 = line 79 (x 0.1071), line 6 = line 76 (x 0.2857), line 8 = line 73
    (x 0.4643), line 10 = line 66. No worksheet is needed when the adjustment exception is elected and line 60 is at most
    $239,100. part_iv: the Schedule I Part IV lines (form1041_schedule_i.part_iv), None when it wasn't completed."""
    l27 = _a("Schedule I line 27", schedule_i_line27, True)
    plain = max(ZERO, l27)
    if not part_iv:
        return plain, {"needed": False}
    p = {k: _a(f"Schedule I line {k}", Decimal(str(v)).quantize(CENT, rounding="ROUND_HALF_UP"))
         for k, v in part_iv.items()}
    g = lambda k: p.get(k, ZERO)
    if not (g("60") > 0 and g("81") < g("82")):
        return plain, {"needed": False}
    exception = (g("60") <= TRUST_AMT_EXCEPTION_LIMIT
                 and _a("foreign qualified dividends and net capital gain", foreign_qd_and_net_capital_gain) < 20000)
    if elect_adjustment_exception:
        if not exception:
            raise ValueError("Trust AMT Form 1116: the adjustment exception doesn't apply (i1041si 2025 Step 6).")
        return plain, {"needed": True, "adjustment_exception": True}
    q = lambda v, r: (v * Decimal(r)).quantize(CENT, rounding="ROUND_HALF_UP")
    ws = {"1": l27, "4": g("79"), "6": g("76"), "8": g("73"), "10": g("66")}
    ws["5"], ws["7"], ws["9"] = q(ws["4"], "0.1071"), q(ws["6"], "0.2857"), q(ws["8"], "0.4643")
    ws["11"] = ws["5"] + ws["7"] + ws["9"] + ws["10"]
    ws["12"] = max(ZERO, ws["1"] - ws["11"])
    return ws["12"], {"needed": True, "adjustment_exception": False, "exception_available": exception, "lines": ws}

