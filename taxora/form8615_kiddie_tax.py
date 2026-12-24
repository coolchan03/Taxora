"""Form 8615 (2025), Tax for Certain Children Who Have Unearned Income: Parts I-III (lines 1-18).

Sources (pinned): f8615--2025 and i8615, data/irs-v1-sources-sha256.json; tax on lines 9, 15 and 17 comes from the reviewed
2025 IRS Tax Table / Tax Computation Worksheet in taxora/individual_regular_tax.py (ordinary_tax), in whole cents.
  line 2 = 2,700 when the child did not itemize; line 3 = 1 - 2 (zero or less: stop); line 5 = smaller of 3 and line 4
  (zero: stop); line 8 = 5 + 6 + 7; line 9 = tax on line 8 at the parent's filing status; line 10 = parent's tax entered;
  line 11 = 9 - 10; line 12a = 5 + 7 and 12b = 5 / 12a (to 6 places; line 7 blank means line 13 = line 11);
  line 13 = 11 x 12b; line 14 = 4 - 5; line 15 = tax on line 14 at the child's status (zero when lines 4 and 5 are equal);
  line 16 = 13 + 15; line 17 = tax on line 4 at the child's status; line 18 = larger of 16 and 17 (to Form 1040 line 16).
Qualified dividends and net capital gain (i8615 2025, read 2026-12-24, sha256 902ca736...166fc780): the child's amounts on
  line 5 come from Line 5 Worksheet #1 (lines 3 and 5 the same: $2,700 shared by the line 1 ratios) or #3 (line 5 less than
  line 3: the child's standard deduction shared by the AGI ratio, no itemized deductions), ratios rounded to three places and
  capped at 1.000; line 8 adds the parent's and other children's amounts (entered); line 9 is the Qualified Dividends and
  Capital Gain Tax Worksheet on line 8 at the parent's status; the child's amounts on line 14 are the worksheet's lines 1 and 2
  less its last two lines, and line 15 and line 17 use the worksheet at the child's status.
A child who itemized: line 2 is the larger of 1,350 plus the directly connected Schedule A line 17 amount and 2,700, and
  Line 5 Worksheet #2 (line 2 over 2,700) or #3 takes the itemized deductions connected and not connected with the income.
Schedule D Tax Worksheet route (sdtw, i8615 2025 "Using the Schedule D Tax Worksheet for line 9 tax" and "for line 15
  tax"): when the child, the parent or another child has 28% rate gain or unrecaptured section 1250 gain (or a Form 4952
  line 4g amount), line 9 uses the worksheet on line 8 with lines 3 and 4 from all Forms 4952, line 11 from Worksheets 1
  and 2 (the child's gain times the Line 5 Worksheet's last line over its line 2, plus the other children's and the
  parent's), and line 35 against all the Schedule D line 19 amounts; line 15 uses it on line 14 when the child has such
  gain (line 11 = each worksheet's line 1 less line 5), and line 17 is the child's own Schedule D Tax Worksheet.
Form 2555 (form_2555 "child", "parent" or "both", i8615 2025 Lines 4, 6, 10 and 18), with no qualified dividends or net
  capital gain: line 4 is the child's Foreign Earned Income Tax Worksheet line 3, line 6 and line 10 are the parent's
  worksheet lines 3 and 4 (entered), and line 18 goes on the child's worksheet line 4.
Line 9 by Schedule J (worksheet_route=True, parent_schedule_j: the parent's Schedule J lines 2a-2c, 8, 12, 16 and
  19-21): line 1 = line 8, line 3 = 1 - 2a, line 4 = tax on line 3 at the parent's status (with the line 8 qualified
  dividends and net capital gain), line 17 = 4 + 8 + 12 + 16, line 22 = 19 + 20 + 21, line 23 = 18 - 22 -> line 9.
Refused (ValueError): Schedule J with lines 2b/2c or with the Schedule D Tax Worksheet; Schedule J for line 15; Form 2555 with qualified dividends or net capital gain; a parent's or child's status outside single/mfj/mfs/hoh/qss; negative amounts; an
unreviewed input.
Entered, not computed: line 1 (unearned income), line 4, line 6, line 7, line 10 (parent's tax net of AMT and special taxes), the
parent's and other children's qualified dividends and net capital gain.
Line 1 is figured by form1040_from_data (AGI, the Child's Unearned Income Worksheet or the Alternate Worksheet).
Not built: Schedule J for line 15 (the child's own farm income) and line 9 Schedule J with 2b/2c or the Schedule D Tax Worksheet, Form 2555 with qualified dividends or net capital gain.
"""
from decimal import Decimal

from taxora.individual_regular_tax import ordinary_tax, preferential_tax
from taxora.schedule_d_tax_worksheet import schedule_d_tax, schedule_d_tax_lines
from taxora.money import CENT, money

ZERO = Decimal("0.00")
FRAC = Decimal("0.000001")
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
SJ_KEYS = ("2a", "2b", "2c", "8", "12", "16", "19", "20", "21")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 8615 {label} cannot be negative.")
    return m


def _tax(amount, status, qd=ZERO, cg=ZERO):
    cents = int((amount * 100).to_integral_value())
    if qd or cg:
        return (Decimal(preferential_tax(cents, int(qd * 100), int(cg * 100), status)[0]) / 100).quantize(CENT)
    return (Decimal(ordinary_tax(cents, status)[0]) / 100).quantize(CENT)


R3 = Decimal("0.001")


def _ratio(a, b):
    if b <= 0:
        return ZERO
    return min((a / b).quantize(R3, rounding="ROUND_HALF_UP"), Decimal("1.000"))


def line5_worksheet(*, l1, l2, l3, l5, qd, cg, child_standard_deduction=None, child_agi=None, itemized=None):
    """i8615 2025 Line 5 Worksheet #1 (line 2 2,700, lines 3 and 5 equal), #2 (line 2 over 2,700, lines 3
    and 5 equal) or #3 (line 5 less than line 3). itemized: None for a child who didn't itemize, else
    {"connected_qdcg": deductions directly connected with the qualified dividends and net capital gain
    (worksheets #2 and #3 line 5), "not_connected": deductions not directly connected (#3 line 11)}.
    Returns (worksheet, qualified dividends on line 5, net capital gain on line 5)."""
    if l5 == l3 and l2 > Decimal("2700"):
        w = {"form": "#2", "1": qd, "2": cg, "3": qd + cg}
        w["4"] = (qd / w["3"]).quantize(R3, rounding="ROUND_HALF_UP") if w["3"] else ZERO
        w["5"] = _a("itemized deductions connected with the dividends and gain", (itemized or {}).get("connected_qdcg", "0"))
        w["6"] = (w["4"] * w["5"]).quantize(CENT, rounding="ROUND_HALF_UP")
        w["7"] = w["5"] - w["6"]
        w["8"] = w["2"] - w["7"]
        w["9"] = w["1"] - w["6"]
        w["10"] = l1
        w["11"] = _ratio(qd, l1)
        w["12"] = min(_ratio(cg, l1), Decimal("1.000") - w["11"])
        w["13"] = (Decimal("1350") * w["11"]).quantize(CENT, rounding="ROUND_HALF_UP")
        w["14"] = (Decimal("1350") * w["12"]).quantize(CENT, rounding="ROUND_HALF_UP")
        w["15"] = min(max(w["9"] - w["13"], ZERO), l5)
        w["16"] = min(max(w["8"] - w["14"], ZERO), l5 - w["15"])
        return w, w["15"], w["16"]
    if l5 == l3:
        w = {"form": "#1", "1": qd, "2": cg, "3": l1, "4": _ratio(qd, l1), "5": _ratio(cg, l1)}
        w["6"] = (Decimal("2700") * w["4"]).quantize(CENT, rounding="ROUND_HALF_UP")
        w["7"] = (Decimal("2700") * w["5"]).quantize(CENT, rounding="ROUND_HALF_UP")
        w["8"] = min(max(w["1"] - w["6"], ZERO), l5)
        w["9"] = min(max(w["2"] - w["7"], ZERO), l5 - w["8"])
        return w, w["8"], w["9"]
    if (itemized is None and child_standard_deduction in (None, "")) or child_agi in (None, ""):
        raise ValueError("Form 8615 Line 5 Worksheet #3 needs the child's standard deduction and AGI.")
    w = {"form": "#3", "1": qd, "2": cg, "3": qd + cg}
    w["4"] = _ratio(qd, w["3"])
    w["5"] = _a("itemized deductions connected with line 3", itemized.get("connected_qdcg", "0")) if itemized else ZERO
    w["6"] = (w["4"] * w["5"]).quantize(CENT, rounding="ROUND_HALF_UP")
    w["7"] = w["5"] - w["6"]
    w["8"], w["9"] = w["2"] - w["7"], w["1"] - w["6"]
    w["10"] = ZERO
    w["11"] = (_a("itemized deductions not directly connected", itemized.get("not_connected", "0")) if itemized
               else _a("child's standard deduction", child_standard_deduction))
    w["12"] = w["10"] + w["11"]
    w["13"] = _a("child's AGI", child_agi)
    w["14"] = _ratio(w["3"], w["13"])
    w["15"] = (w["12"] * w["14"]).quantize(CENT, rounding="ROUND_HALF_UP")
    w["16"] = (w["15"] * w["4"]).quantize(CENT, rounding="ROUND_HALF_UP")
    w["17"] = w["15"] - w["16"]
    w["18"] = min(max(w["9"] - w["16"], ZERO), l5)
    w["19"] = min(max(w["8"] - w["17"], ZERO), l5 - w["18"])
    return w, w["18"], w["19"]


SDTW_KEYS = ("child_28", "child_1250", "parent_28", "parent_1250", "other_children_28_included",
             "other_children_1250_included", "other_children_28", "other_children_1250", "form4952_4g", "form4952_4e",
             "child_sd15", "child_sd16")


def _cents(x):
    return int((x * 100).to_integral_value())


def _dollars(c):
    return (Decimal(c) / 100).quantize(CENT)


def _gain_share(amount, w5):
    """i8615 2025 Worksheets 1 and 2 for line 11 of the Schedule D Tax Worksheet, lines 1-5: the child's 28% rate gain or
    unrecaptured section 1250 gain times (last line of the Line 5 Worksheet / its line 2)."""
    if not amount or not w5 or not w5.get("2"):
        return ZERO
    last = w5[max((k for k in w5 if k.isdigit()), key=int)]
    return (amount * last / w5["2"]).quantize(CENT, rounding="ROUND_HALF_UP")


def kiddie_tax(*, unearned_income, child_taxable_income, parent_taxable_income, other_children_line5="0",
               parent_tax_line10, parent_status, child_status, child_itemized=False, worksheet_route=False,
               form_2555=False, reviewed, child_qualified_dividends="0", child_net_capital_gain="0",
               parent_qualified_dividends="0", parent_net_capital_gain="0", other_children_qualified_dividends="0",
               other_children_net_capital_gain="0", child_standard_deduction=None, child_agi=None,
               directly_connected_itemized="0", itemized_connected_qdcg="0", itemized_not_connected="0",
               sdtw=None, parent_schedule_j=None):
    if reviewed is not True:
        raise ValueError("Form 8615 requires an explicitly reviewed input set.")
    sj = None
    if worksheet_route:
        # i8615 2025 "Using Schedule J (Form 1040) for line 9 tax": the parent's Schedule J lines 2a-2c, 5-16 and
        # 19-22 go on a worksheet Schedule J whose line 1 is Form 8615 line 8.
        if not isinstance(parent_schedule_j, dict) or set(parent_schedule_j) - set(SJ_KEYS):
            raise ValueError("Form 8615 line 9 by Schedule J needs parent_schedule_j with lines "
                             + ", ".join(SJ_KEYS) + " from the parent's Schedule J.")
        sj = {k: _a(f"parent's Schedule J line {k}", parent_schedule_j.get(k, "0")) for k in SJ_KEYS}
        if sj["2b"] or sj["2c"]:
            raise ValueError("Form 8615 by Schedule J with capital gain in the elected farm income (lines 2b, 2c) "
                             "isn't built; refused.")
    elif parent_schedule_j is not None:
        raise ValueError("parent_schedule_j is used only with worksheet_route=True.")
    sd = None
    if sdtw is not None:
        if not isinstance(sdtw, dict) or not set(sdtw) <= set(SDTW_KEYS):
            raise ValueError("Form 8615 sdtw takes " + ", ".join(SDTW_KEYS) + ".")
        sd = {k: _a(f"Schedule D Tax Worksheet {k}", sdtw.get(k, "0")) for k in SDTW_KEYS}
    if form_2555 not in (False, "child", "parent", "both"):
        raise ValueError("Form 8615 form_2555 is False, 'child', 'parent' or 'both' (who files Form 2555).")
    if form_2555 and (sd is not None or any(_a("amount", v) for v in (
            child_qualified_dividends, child_net_capital_gain, parent_qualified_dividends, parent_net_capital_gain,
            other_children_qualified_dividends, other_children_net_capital_gain))):
        raise ValueError("Form 8615 with Form 2555 and qualified dividends or net capital gain (the modified "
                         "worksheets in i8615 2025) isn't built; refused.")
    for s in (parent_status, child_status):
        if s not in STATUSES:
            raise ValueError("Form 8615 filing status must be single, mfj, mfs, hoh or qss.")
    l1 = _a("line 1", unearned_income)
    # Line 2: 2,700, or for a child who itemized the larger of 1,350 plus the Schedule A line 17 amount
    # directly connected with the unearned income, and 2,700 (i8615 2025, Line 2).
    l2 = Decimal("2700.00")
    if child_itemized:
        l2 = max(Decimal("1350.00") + _a("directly connected itemized deductions", directly_connected_itemized), l2)
    l3 = l1 - l2
    r = {"line1": l1, "line2": l2, "line3": max(ZERO, l3)}
    if l3 <= 0:
        r["line18"] = None
        r["stopped"] = "line 3 is zero or less"
        return r
    l4 = _a("line 4", child_taxable_income)
    l5 = min(l3, l4)
    r.update(line4=l4, line5=l5)
    if l5 == 0:
        r["line18"] = None
        r["stopped"] = "line 5 is zero"
        return r
    cqd, ccg = _a("child's qualified dividends", child_qualified_dividends), _a("child's net capital gain",
                                                                                 child_net_capital_gain)
    pqd, pcg = _a("parent's qualified dividends", parent_qualified_dividends), _a("parent's net capital gain",
                                                                                   parent_net_capital_gain)
    oqd, ocg = (_a("other children's qualified dividends", other_children_qualified_dividends),
                _a("other children's net capital gain", other_children_net_capital_gain))
    q5 = g5 = ZERO
    if cqd or ccg:
        w5, q5, g5 = line5_worksheet(l1=l1, l2=l2, l3=l3, l5=l5, qd=cqd, cg=ccg,
                                     child_standard_deduction=child_standard_deduction, child_agi=child_agi,
                                     itemized=({"connected_qdcg": itemized_connected_qdcg,
                                                "not_connected": itemized_not_connected} if child_itemized else None))
        r["line5_worksheet"] = w5
    l6, l7 = _a("line 6", parent_taxable_income), _a("line 7", other_children_line5)
    l8 = l5 + l6 + l7
    q8, g8 = q5 + pqd + oqd, g5 + pcg + ocg
    if q8 or g8:
        r.update(line8_qualified_dividends=q8, line8_net_capital_gain=g8)
    any_rate = sd is not None and any(sd[k] for k in ("child_28", "child_1250", "parent_28", "parent_1250",
                                                         "other_children_28", "other_children_1250", "form4952_4g"))
    w1 = w2 = None
    if any_rate and sj is not None:
        raise ValueError("Form 8615 line 9 by Schedule J with the Schedule D Tax Worksheet isn't built; refused.")
    if any_rate:
        # Line 9 by the Schedule D Tax Worksheet (i8615 2025, Using the Schedule D Tax Worksheet for line 9 tax).
        w5 = r.get("line5_worksheet")
        w1 = {"1": sd["child_28"], "5": _gain_share(sd["child_28"], w5), "6": sd["other_children_28_included"],
              "7": sd["parent_28"]}
        w1["8"] = w1["5"] + w1["6"] + w1["7"]
        w2 = {"1": sd["child_1250"], "5": _gain_share(sd["child_1250"], w5), "6": sd["other_children_1250_included"],
              "7": sd["parent_1250"]}
        w2["8"] = w2["5"] + w2["6"] + w2["7"]
        has28 = bool(sd["child_28"] or sd["parent_28"] or sd["other_children_28"])
        t9, ws9 = schedule_d_tax_lines(
            line1=_cents(l8), line2=_cents(q8), line3=_cents(sd["form4952_4g"]), line4=_cents(sd["form4952_4e"]),
            line7=_cents(g8), line11=_cents(w1["8"] + w2["8"]),
            line35_schedule_d_19=_cents(sd["child_1250"] + sd["parent_1250"] + sd["other_children_1250"]),
            has_28_rate_gain=has28, status=parent_status)
        l9 = _dollars(t9)
        r.update(line9_worksheet=ws9, worksheet1_28=w1, worksheet2_1250=w2, line9_box="Schedule D Tax Worksheet")
    elif sj is not None:
        if sj["2a"] > l8:
            raise ValueError("Form 8615 worksheet Schedule J: line 2a can't be more than line 1 (Form 8615 line 8).")
        w = {"1": l8, "2a": sj["2a"], "3": l8 - sj["2a"]}
        w["4"] = _tax(w["3"], parent_status, q8, g8)
        w["17"] = w["4"] + sj["8"] + sj["12"] + sj["16"]
        w["18"] = w["17"]
        w["22"] = sj["19"] + sj["20"] + sj["21"]
        w["23"] = w["18"] - w["22"]
        l9 = w["23"]
        r.update(line9_worksheet=w, line9_box="Schedule J")
    else:
        l9 = _tax(l8, parent_status, q8, g8)
    l10 = _a("line 10", parent_tax_line10)
    l11 = l9 - l10
    if l7 == 0:
        l13 = l11
        r.update(line12a=l5 + l7)
    else:
        l12a = l5 + l7
        l12b = (l5 / l12a).quantize(FRAC)
        l13 = (l11 * l12b).quantize(CENT, rounding="ROUND_HALF_UP")
        r.update(line12a=l12a, line12b=l12b)
    l14 = l4 - l5
    q14, g14 = cqd - q5, ccg - g5      # worksheet lines 1 and 2 less its last two lines
    child_rate = sd is not None and bool(sd["child_28"] or sd["child_1250"])
    if l4 == l5:
        l15 = ZERO
    elif child_rate and (q14 or g14):
        # Line 15 by the Schedule D Tax Worksheet (i8615 2025, Using the Schedule D Tax Worksheet for line 15 tax):
        # line 11 is each worksheet's line 1 less its line 5.
        t15, ws15 = schedule_d_tax_lines(
            line1=_cents(l14), line2=_cents(q14), line7=_cents(g14),
            line11=_cents((w1["1"] - w1["5"]) + (w2["1"] - w2["5"])),
            line35_schedule_d_19=_cents(sd["child_1250"]), has_28_rate_gain=bool(sd["child_28"]),
            status=child_status)
        l15 = _dollars(t15)
        r["line15_worksheet"] = ws15
    else:
        l15 = _tax(l14, child_status, q14, g14)
    l16 = l13 + l15
    if child_rate:
        # Line 17: the child's actual Schedule D Tax Worksheet on line 4.
        t17, ws17 = schedule_d_tax(_cents(l4), _cents(cqd), _cents(sd["child_sd15"]), _cents(sd["child_sd16"]),
                                   _cents(sd["child_28"]), _cents(sd["child_1250"]), child_status)
        l17 = _dollars(t17)
        r["line17_worksheet"] = ws17
    else:
        l17 = _tax(l4, child_status, cqd, ccg)
    r.update(line7=l7, line8=l8, line9=l9, line10=l10, line11=l11, line13=l13, line14=l14, line15=l15, line16=l16,
             line17=l17, line18=max(l16, l17))
    if form_2555 in ("child", "both"):
        # i8615 2025 Line 18: line 18 goes on line 4 of the child's Foreign Earned Income Tax Worksheet, not on
        # Form 1040 line 16.
        r["to_foreign_earned_income_tax_worksheet_line4"] = r["line18"]
    return r
