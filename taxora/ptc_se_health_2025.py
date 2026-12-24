"""Self-employed health insurance deduction and the premium tax credit together, 2025: Pub. 974 (2025) Worksheets W and X
and the Iterative Calculation Method (Steps 1-6).

Source: Publication 974 (2025), Catalog Number 66452Q (irs.gov/pub/irs-pdf/p974.pdf, read 2026-12-24, sha256 e17265a7..., data/irs-v1-sources-sha256.json), "Self-Employed Health
Insurance Deduction and PTC", pages 47-55.
  Worksheet W (one trade or business, all premiums specified): 3 = 1 - 2; 4 = the business's net profit and other earned
    income; 5 = 4 (one profitable business), 6 = 1; 7 = Schedule 1 line 15; 8 = 4 - 7; 9 = the business's Schedule 1 line 16;
    10 = 8 - 9; 13 = 10; 14 = 0 (no nonspecified premiums); 15 = 13; 16 = smaller of 3 and 15; 17 = 14 + 16; 19 = 15 - 16.
  Worksheet X (APTC paid): Part I line 8 = Form 1040 lines 2a + 9 + (6a over 6b) + Form 2555 lines 45 and 50, less
    Schedule 1 lines 11-16, 18 and 19a and Worksheet W lines 14 and 16; Part II = Form 8962 line 2b (entered there);
    Part III lines 14-25 (repayment limitation, 200/300/400% of the poverty line, $750/$1,950/$3,250, single $375/$975/$1,625);
    Part IV 26 = 6 + 25, 28 = smaller of 26 and W1, 30 = smaller of 28 and W15, 31 = 5 + 30.
  Iterative method: Step 1 deduction = X line 31 (W line 17 without APTC); Step 2 PTC (Form 8962 line 24) on it; Step 3
    deduction = smaller of (W1 - PTC x specified months / enrolled months) and X line 30 (W line 16); Steps 4-5 repeat with
    the new figures; Step 6 stops when both change by less than $1.00. When column (e) isn't the same every month and fewer
    than 12 months had specified premiums, the PTC part is the column (e) total for those months.
  Simplified method (pages 55-56): Steps 1-3 as above once, then Step 4 the final Form 8962 on the Step 3 deduction.
    By default the iterative method is tried first and the simplified method is used when it doesn't settle (the
    percentage steps of Table 2 can make it swing between two values, as the Step 6 caution allows for).
Special instructions (pages 56-58): an IRA deduction while covered by a plan and the student loan interest deduction
(special_deductions "ira", "student_loan" or both, figured in the list's order, with Worksheets Y and Z when Worksheet X
was completed).
Refused: more than one trade or business, nonspecified premiums (Worksheet P / Form 7206), an S corporation, Form 2555, the
other special instructions (passive rental losses, Form 8815), Form 8962 Part IV or V and the annual calculation.
"""
from decimal import Decimal

from taxora.form1040_from_data import FromDataError, form1040_from_data
from taxora.form8962_ptc import line5_percent, poverty_line
from taxora.money import money

ZERO = Decimal("0.00")
ONE = Decimal("1.00")
LIMITS = ((200, Decimal(375), Decimal(750)), (300, Decimal(975), Decimal(1950)), (400, Decimal(1625), Decimal(3250)))


def _need(ok, msg):
    if not ok:
        raise FromDataError(f"Pub. 974 self-employed health insurance and PTC: {msg}")


def _m(v):
    return money(v if isinstance(v, str) else str(v))


def _run(kwargs, line17):
    kw = dict(kwargs)
    s1 = dict(kw.get("schedule1") or {})
    part2 = dict(s1.get("part2") or {})
    part2["17"] = f"{line17:.2f}"
    s1["part2"] = part2
    kw["schedule1"] = s1
    kw["premium_tax_credit"] = dict(kw["premium_tax_credit"], pub974_line17=True)
    return form1040_from_data(**kw)


def _repayment_limit(household, fpl, w19, single, w2):
    """Worksheet X lines 15-25."""
    x = {}
    for n, (pct, s_amt, o_amt) in enumerate(LIMITS):
        cap = s_amt if single else o_amt
        take = min(w19, cap)
        rest = max(ZERO, household - take)
        p = line5_percent(rest, fpl)
        x[f"step{n + 1}"] = {"limit": take, "income": rest, "percent": p}
        if p < pct:
            return cap, x
    return w2, x


def iterative(*, se, method="iterative_then_simplified", _start=None, _second_round=False, **kwargs):
    """Run form1040_from_data with the self-employed health insurance deduction (Schedule 1 line 17) and Form 8962 settled
    together by the Pub. 974 Iterative Calculation Method. `se`: specified_premiums (Worksheet W line 1), aptc_attributable
    (line 2), business_income (line 4), sep_line16 (the business's Schedule 1 line 16 amount, default 0), specified_months
    (list of months 1-12 with specified premiums), special_deductions (must be False). kwargs: the form1040_from_data
    arguments, with premium_tax_credit (monthly calculation) and no Schedule 1 line 17 or se_health."""
    _need(type(se) is dict and set(se) <= {"specified_premiums", "aptc_attributable", "business_income", "sep_line16",
                                          "specified_months", "special_deductions", "one_business"},
          "se takes specified_premiums, aptc_attributable, business_income, sep_line16, specified_months, "
          "special_deductions and one_business.")
    special = se.get("special_deductions")
    order = [special] if isinstance(special, str) else list(special) if isinstance(special, (list, tuple)) else None
    _need(special is False or (order and set(order) <= set(OPTION_LINE) and len(set(order)) == len(order)),
          "special_deductions is False, or \"ira\", \"student_loan\" or both in a list (the special instructions "
          "for passive rental losses and Form 8815 aren't built).")
    if order:
        order = [k for k in OPTION_LINE if k in order]
    _need(se.get("one_business", True) is True, "more than one trade or business isn't built.")
    _need(kwargs.get("tax_year", 2025) == 2025, "built for 2025 only.")
    ptc = kwargs.get("premium_tax_credit")
    _need(type(ptc) is dict and ptc.get("calculation") == "monthly" and not ptc.get("part_iv_policies")
          and not ptc.get("alternative_marriage"), "give premium_tax_credit with the monthly calculation and no Part IV or V.")
    _need(not kwargs.get("foreign_earned"), "Form 2555 isn't built here.")
    s1 = kwargs.get("schedule1") or {}
    _need("17" not in (s1.get("part2") or {}) and "se_health" not in (s1.get("options") or {}),
          "leave Schedule 1 line 17 to this method.")
    opts = s1.get("options") or {}
    for k, line in OPTION_LINE.items():
        _need(_second_round or not _m((s1.get("part2") or {}).get(line, "0")),
              f"give Schedule 1 line {line} as schedule1 options['{k}'] (figured here), not as an amount.")
        _need(_second_round or bool(opts.get(k)) == bool(order and k in order),
              f"schedule1 options['{k}'] goes with special_deductions naming \"{k}\" (the Pub. 974 special "
              "instructions), and only with it.")
    if order and not _second_round:
        return _special(se, method, kwargs, order)
    months = se.get("specified_months")
    _need(isinstance(months, (list, tuple)) and months and all(type(m) is int and 1 <= m <= 12 for m in months)
          and len(set(months)) == len(months), "specified_months lists the months (1-12) with specified premiums.")
    w = {"1": _m(se["specified_premiums"]), "2": _m(se["aptc_attributable"])}
    _need(w["1"] >= 0 and w["2"] >= 0 and w["2"] <= w["1"], "Worksheet W lines 1 and 2 must be zero or more, line 2 no more than line 1.")
    w["3"] = w["1"] - w["2"]

    first = _run(kwargs, ZERO)
    s1l = first["trace"]["schedule1"]["lines"]
    w["4"] = _m(se["business_income"])
    w["5"], w["6"] = w["4"], ONE
    w["7"] = _m(s1l["15"])
    w["8"] = w["4"] - w["7"]
    w["9"] = _m(se.get("sep_line16", "0"))
    w["10"] = w["8"] - w["9"]
    w["13"] = max(ZERO, w["10"])
    w["14"] = ZERO
    w["15"] = w["13"] - w["14"]
    w["16"] = min(w["3"], w["15"])
    w["17"] = w["14"] + w["16"]
    x = None
    if w["2"] == 0:
        start, cap = w["17"], w["16"]
    else:
        w["19"] = w["15"] - w["16"]
        # Worksheet X with the Worksheet W line 16 deduction.
        run = _run(kwargs, w["17"])
        f = run["form1040"]
        lines = run["trace"]["schedule1"]["lines"]
        ws11 = run["trace"]["form8962"]["worksheet_1_1"]
        x = {"1": _m(ws11["2"]) + _m(f["9"]) + _m(ws11["4"]), "2": _m(ws11["3"])}
        x["3"] = x["1"] + x["2"]
        x["4"] = sum((_m(lines.get(k, "0")) for k in ("11", "12", "13", "14", "15", "16", "18", "19a")), ZERO)
        x["5"], x["6"] = w["14"], w["16"]
        x["7"] = x["4"] + x["5"] + x["6"]
        x["8"] = x["3"] - x["7"]
        x["13"] = _m(ptc.get("dependents_modified_agi", "0"))
        x["14"] = x["8"] + x["13"]
        fpl = poverty_line(ptc["family_size"], ptc["region"])
        x["25"], x["part3"] = _repayment_limit(x["14"], fpl, w["19"], kwargs["filing_status"] == "single", w["2"])
        x["26"] = x["6"] + x["25"]
        x["28"] = min(x["26"], w["1"])
        x["30"] = min(x["28"], w["15"])
        x["31"] = x["5"] + x["30"]
        start, cap = x["31"], x["30"]
    if _start is not None:
        start, cap = _start          # Worksheet Y line 22 and line 20 (special instructions)

    rows_a = [_m(r["a"]) for r in ptc["months"]]
    enrolled = sum(1 for a in rows_a if a > 0)
    _need(enrolled > 0, "no month with an enrollment premium on Form 8962.")
    _need(all(rows_a[m - 1] > 0 for m in months), "a month with specified premiums has no Form 8962 premium.")

    def deduction(result):
        f8962 = result["trace"]["form8962"]
        total = f8962["line24"]
        es = [r["e"] for r in f8962.get("rows", [])]
        if len(months) < 12 and len(set(es)) > 1:
            share = sum((es[m - 1] for m in months), ZERO)
        else:
            share = (Decimal(len(months)) / Decimal(enrolled) * total).quantize(Decimal("0.01"))
        return max(ZERO, min(w["1"] - share, cap)), total

    if method not in ("iterative", "simplified", "iterative_then_simplified"):
        _need(False, "method must be iterative, simplified or iterative_then_simplified.")
    base = {"worksheet_w": w, "worksheet_x": x}
    if method == "simplified":
        return _simplified(kwargs, start, deduction, base)
    steps = []
    d = start
    result = _run(kwargs, d)                         # Step 2
    ptc_prev = result["trace"]["form8962"]["line24"]
    d_new, _ = deduction(result)                     # Step 3
    steps.append({"step": "1-3", "deduction": d, "ptc": ptc_prev, "next_deduction": d_new})
    for _ in range(50):
        result = _run(kwargs, d_new)                 # Step 4
        ptc_now = result["trace"]["form8962"]["line24"]
        d_next, _ = deduction(result)                # Step 5
        steps.append({"step": "4-5", "deduction": d_new, "ptc": ptc_now, "next_deduction": d_next})
        if abs(d_next - d_new) < 1 and abs(ptc_now - ptc_prev) < 1:   # Step 6
            final = _run(kwargs, d_next) if d_next != d_new else result
            final["trace"]["pub974"] = {"method": "iterative", "worksheet_w": w, "worksheet_x": x, "steps": steps,
                                        "line17": d_next + w["14"]}
            return final
        d_new, ptc_prev = d_next, ptc_now
    _need(method == "iterative_then_simplified",
          "the Iterative Calculation Method didn't settle (Step 6); use the Simplified Calculation Method.")
    return _simplified(kwargs, start, deduction, dict(base, iterative_did_not_settle=steps))


def _simplified(kwargs, start, deduction, base):
    """Simplified Calculation Method: Step 1 deduction X line 31 (W line 17); Step 2 PTC; Step 3 Worksheet line 11 =
    smaller of (W1 - the PTC part) and X line 30 (W line 16), plus W line 14; Step 4 the final Form 8962 on it."""
    step2 = _run(kwargs, start)
    d, ptc2 = deduction(step2)
    final = _run(kwargs, d)
    final["trace"]["pub974"] = dict(base, method="simplified", step1_deduction=start, step2_ptc=ptc2,
                                    line17=d + base["worksheet_w"]["14"])
    return final


OPTION_LINE = {"ira": "20", "student_loan": "21"}     # Pub. 974 list order: IRA (2) before student loan interest (4)


def _with_figured(kwargs, figured, drop):
    """kwargs with the deductions already figured entered as fixed Schedule 1 lines and the options in `drop` taken
    out, so they are figured again later (or not at all)."""
    kw = dict(kwargs)
    s1 = dict(kw.get("schedule1") or {})
    opts = {k: v for k, v in (s1.get("options") or {}).items() if k not in drop and k not in figured}
    s1["options"] = opts
    s1["part2"] = dict(s1.get("part2") or {}, **{OPTION_LINE[k]: f"{v:.2f}" for k, v in figured.items()})
    kw["schedule1"] = s1
    return kw


def _special(se, method, kwargs, order):
    """Pub. 974 (2025) "Special Instructions for Self-Employed Individuals Who Claim Certain Deductions/Exclusions" for
    an IRA deduction while covered by a plan and the student loan interest deduction, figured in the list's order:
    (1) the method without them (the iterative method through Step 6, or the simplified method through Step 3);
    (2) the first deduction figured with that self-employed health insurance deduction; (4) with Worksheet X, Worksheet
    Y (lines 1-22) and the method again from its line 22, or (5) without it, the method again; for a second deduction,
    the same with Worksheet Z (line 1 = Worksheet Y line 3). Figured deductions stay in AGI, modified AGI and household
    income. Refused: an interim Form 8962 line 5 of 400 or more (the "400" entry isn't built)."""
    se0 = dict(se, special_deductions=False)
    figured, sheets, start = {}, [], None
    rnd = iterative(se=se0, method=method, _second_round=True, **_with_figured(kwargs, {}, set(order)))
    p0 = rnd["trace"]["pub974"]
    w, x = p0["worksheet_w"], p0["worksheet_x"]
    household = x["14"] if x is not None else None
    rounds = []
    for k in order:
        _need(rnd["trace"]["form8962"].get("line5", 0) < 400,
              "an interim Form 8962 line 5 of 400 or more needs the \"400\" entry, which isn't built.")
        p = rnd["trace"]["pub974"]
        d = p["steps"][-1]["next_deduction"] if p["method"] == "iterative" else p["line17"]
        probe = _run(_with_figured(kwargs, figured, set(order) - {k}), d)
        amount = _m(probe["trace"]["schedule1"]["lines"][OPTION_LINE[k]])
        figured[k] = amount
        rounds.append({"deduction": k, "se_health_used": d, "amount": amount})
        if x is not None:
            y = {"1": household, "2": amount}
            y["3"] = y["1"] - y["2"]
            fpl = poverty_line(kwargs["premium_tax_credit"]["family_size"], kwargs["premium_tax_credit"]["region"])
            y["14"], y["steps"] = _repayment_limit(y["3"], fpl, w["19"], kwargs["filing_status"] == "single", w["2"])
            y["15"] = x["6"]
            y["16"] = y["14"] + y["15"]
            y["17"] = w["1"]
            y["18"] = min(y["16"], y["17"])
            y["19"] = w["15"]
            y["20"] = min(y["18"], y["19"])
            y["21"] = x["5"]
            y["22"] = y["20"] + y["21"]
            household = y["3"]
            sheets.append(y)
            start = (y["22"], y["20"])
        rnd = iterative(se=se0, method=method, _start=start, _second_round=True,
                        **_with_figured(kwargs, figured, set(order)))
    rnd["trace"]["pub974"].update(special=list(order), rounds=rounds,
                                  worksheet_y=sheets[0] if sheets else None, worksheets_z=sheets[1:])
    return rnd
