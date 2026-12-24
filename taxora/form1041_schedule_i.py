"""Schedule I (Form 1041) 2025: alternative minimum tax for estates and trusts.

Sources (pinned, official IRS 2025 text):
  f1041si--2025.pdf: Part I lines 1-27 (line 27 thresholds $30,700 and $225,300), Part II
    lines 28-42, Part III lines 43-54 (exemption $30,700, phase-out $102,500 at 25%, 26% to
    $239,100 then 28% less $4,782), Part IV lines 55-83 (0% to $3,250, 15% to $15,900, 20%,
    25% on unrecaptured section 1250 gain).
  i1041si--2025.pdf: line 1 (Form 1041 line 17; the section 199A deduction goes on line 21 as
    a negative amount), line 6, line 22 (ATNOLD limited to 90% of AMTI figured without it),
    line 28 (line 23 plus the 199A deduction; the loss rules), line 29, line 39 (same method
    as Schedule B line 12), lines 56-58 and 63/70 (amounts from Schedule D Part V, the
    Schedule D Tax Worksheet or the Qualified Dividends Tax Worksheet).

ESBT S-portion Schedule I (esbt=True in schedule_i; form1041_esbt_s_portion.s_portion_schedule_i):
no Part II, line 27 to line 49, line 53 from ESBT Tax Worksheet line 14a less line 15a, line 54
to ESBT line 14b (i1041si 2025, "ESBTs" and "Line 53/54"). Refused for the S portion: qualified
dividends or capital gain (Part IV), an estate tax deduction, line 6/22/199A entries.

Not built, refused (ValueError): ATNOLs from the
disaster and other losses that escape the 90% limit; AMT refigured capital gain amounts that
differ from the regular tax (lines 56-58 are entered or taken from the regular-tax Part V).
Exact Decimal money; lines 50 and 54 round half up to cents.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
EXEMPTION = Decimal("30700")
NO_AMT_LIMIT = Decimal("30700")
FULL_PHASE_OUT = Decimal("225300")
PHASE_OUT = Decimal("102500")
RATE_BREAK = Decimal("239100")
RATE_BREAK_SUBTRACT = Decimal("4782")
ZERO_RATE_TOP = Decimal("3250")
FIFTEEN_RATE_TOP = Decimal("15900")

SIGNED_LINES = ("2", "3", "5", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16",
                "17", "18", "20", "21")
SUBTRACTED_LINES = ("4", "19")  # printed in parentheses: entered as positive amounts


def _amt(label, value, *, signed=False):
    if value is None:
        raise ValueError(f"Missing Schedule I (Form 1041) entry: {label}.")
    if isinstance(value, Decimal):
        value = str(value)
    amount = money(value)
    if not signed and amount < 0:
        raise ValueError(f"Schedule I (Form 1041) {label} can't be negative.")
    return amount


def _round(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def tentative_minimum_rate(amount):
    """26% up to $239,100; above it 28% less $4,782 (lines 50, 61, 82)."""
    if amount <= RATE_BREAK:
        return amount * Decimal("0.26")
    return amount * Decimal("0.28") - RATE_BREAK_SUBTRACT


def part_i(*, line1, adjustments=None, nol_deduction="0.00", atnol_carryover="0.00",
           section199a_deduction="0.00"):
    """Lines 1-23. adjustments: lines 2-21 (4 and 19 as positive amounts that are subtracted).

    section199a_deduction is added to line 21 as a negative amount (i1041si line 1 note).
    """
    adj = dict(adjustments or {})
    extra = set(adj) - set(SIGNED_LINES) - set(SUBTRACTED_LINES) - {"6", "22"}
    if extra:
        raise ValueError(f"Unknown Schedule I Part I lines: {sorted(extra)}.")
    if "6" in adj or "22" in adj:
        raise ValueError("Give line 6 as nol_deduction and line 22 as atnol_carryover.")
    out = {"1": _amt("line 1 (Form 1041 line 17)", line1, signed=True)}
    for line in SIGNED_LINES:
        out[line] = _amt(f"line {line}", adj.get(line, "0"), signed=True)
    for line in SUBTRACTED_LINES:
        out[line] = _amt(f"line {line}", adj.get(line, "0"))
    out["6"] = _amt("line 6 (NOL deduction)", nol_deduction)
    q199a = _amt("section 199A deduction (Form 1041 line 20)", section199a_deduction)
    out["21"] = out["21"] - q199a
    out["section199a_deduction"] = q199a
    tentative = (out["1"] + sum((out[k] for k in SIGNED_LINES), ZERO) + out["6"]
                 - out["4"] - out["19"])
    carry = _amt("ATNOL carryover", atnol_carryover)
    out["22"] = min(carry, max(tentative * Decimal("0.90"), ZERO))
    out["23"] = tentative - out["22"]
    return out


def part_ii(*, part_i_result, page1_line4, tax_exempt_interest_29="0.00",
            schedule_d_19_col1="0.00", line31="0.00", line32="0.00", line33="0.00",
            line34="0.00", required_current="0.00", other_amounts="0.00", line39=None):
    """Lines 28-42. line39 defaults to the tax-exempt-interest-only method."""
    added = part_i_result["23"] + part_i_result["section199a_deduction"]
    line4 = _amt("Form 1041 line 4", page1_line4, signed=True)
    if added < 0:
        l28 = max(line4, added) if line4 < 0 else ZERO
    else:
        l28 = added
    l29 = _amt("line 29", tax_exempt_interest_29)
    l30 = max(_amt("Schedule D line 19 column (1)", schedule_d_19_col1, signed=True), ZERO)
    l31, l32, l33, l34 = (_amt(f"line {n}", v) for n, v in
                          (("31", line31), ("32", line32), ("33", line33), ("34", line34)))
    l35 = max(l28 + l29 + l30 + l31 + l32 - l33 + l34, ZERO)
    l36 = _amt("line 36 (Schedule B line 9)", required_current)
    l37 = _amt("line 37 (Schedule B line 10)", other_amounts)
    l38 = l36 + l37
    if line39 is None:
        l39 = l29 if l35 <= l38 else (_round(l29 * l38 / l35) if l35 else ZERO)
    else:
        l39 = _amt("line 39", line39)
    l40 = l38 - l39
    l41 = max(l35 - l29, ZERO)
    l42 = min(l40, l41)
    return {"28": l28, "29": l29, "30": l30, "31": l31, "32": l32, "33": l33, "34": l34,
            "35": l35, "36": l36, "37": l37, "38": l38, "39": l39, "40": l40, "41": l41,
            "42": l42}


def part_iv(*, line55, line56, line57, line63, line70, sdtw_line10=None):
    """Lines 55-83. sdtw_line10 is given only when the Schedule D Tax Worksheet was used."""
    l55 = _amt("line 55", line55)
    l56, l57, l63, l70 = (_amt(f"line {n}", v) for n, v in
                          (("56", line56), ("57", line57), ("63", line63), ("70", line70)))
    if sdtw_line10 is None:
        if l57 != 0:
            raise ValueError("Line 57 needs the Schedule D Tax Worksheet line 10 (sdtw_line10).")
        l58 = l56
    else:
        l58 = min(l56 + l57, _amt("Schedule D Tax Worksheet line 10", sdtw_line10))
    l59 = min(l55, l58)
    l60 = l55 - l59
    l61 = tentative_minimum_rate(l60)
    l62 = ZERO_RATE_TOP
    l64 = max(l62 - l63, ZERO)
    l65 = min(l55, l56)
    l66 = min(l64, l65)
    l67 = l65 - l66
    l68 = FIFTEEN_RATE_TOP
    l69 = l64
    l71 = l69 + l70
    l72 = max(l68 - l71, ZERO)
    l73 = min(l67, l72)
    l74 = l73 * Decimal("0.15")
    l75 = l66 + l73
    l76 = l77 = l78 = l79 = l80 = ZERO
    if l75 != l55:
        l76 = l65 - l75
        l77 = l76 * Decimal("0.20")
        if l57 != 0:
            l78 = l60 + l75 + l76
            l79 = l55 - l78
            l80 = l79 * Decimal("0.25")
    l81 = l61 + l74 + l77 + l80
    l82 = tentative_minimum_rate(l55)
    l83 = min(l81, l82)
    names = locals()
    return {str(n): names[f"l{n}"] for n in range(55, 84)}


def schedule_i(*, part_i_result, part_ii_result=None, estate_tax_deduction="0.00",
               schedule_g_1a, schedule_g_2a="0.00", amt_foreign_tax_credit="0.00",
               capital_gain_rates=None, esbt=False, amt_form1116=None):
    """Lines 24-27 and Part III lines 43-54.

    capital_gain_rates: Part IV inputs (line56, line57, line63, line70, sdtw_line10) when the
    trust has qualified dividends or a Schedule D column (2) gain on lines 18a and 19.

    esbt=True is the S-portion Schedule I of an ESBT (i1041si 2025: "ESBTs. Use a separate
    Schedule I"; "Do not complete Part II"; line 27 goes to line 49). Then part_ii_result is None,
    lines 24-25 are zero, there is no Part IV (refused here), and schedule_g_1a / schedule_g_2a
    carry the ESBT Tax Worksheet lines 14a and 15a (i1041si line 53 for ESBTs).
    """
    if esbt:
        if part_ii_result is not None:
            raise ValueError("ESBT S-portion Schedule I doesn't complete Part II; refused.")
        if capital_gain_rates is not None:
            raise ValueError("ESBT S-portion Part IV (qualified dividends or capital gain) isn't "
                             "built; refused.")
        if _amt("line 25 (ESBT estate tax deduction)", estate_tax_deduction) != 0:
            raise ValueError("ESBT S portion has no estate tax deduction; refused.")
        out = {"23": part_i_result["23"], "24": ZERO, "25": ZERO}
    else:
        if part_ii_result is None:
            raise ValueError("Schedule I (Form 1041) needs Part II (line 42) for a non-ESBT trust.")
        out = {"23": part_i_result["23"], "24": part_ii_result["42"],
               "25": _amt("line 25 (Form 1041 line 19)", estate_tax_deduction)}
    out["26"] = out["24"] + out["25"]
    out["27"] = out["23"] - out["26"]
    if out["27"] <= NO_AMT_LIMIT:
        out["54"] = ZERO
        return out
    if out["27"] >= FULL_PHASE_OUT:
        out["49"] = out["27"]
    else:
        out["43"] = EXEMPTION
        out["44"] = out["27"]
        out["45"] = PHASE_OUT
        out["46"] = max(out["44"] - out["45"], ZERO)
        out["47"] = _round(out["46"] * Decimal("0.25"))
        out["48"] = max(out["43"] - out["47"], ZERO)
        out["49"] = out["44"] - out["48"]
    if capital_gain_rates is not None:
        out["part_iv"] = part_iv(line55=out["49"], **capital_gain_rates)
        out["50"] = _round(out["part_iv"]["83"])
    else:
        out["50"] = _round(tentative_minimum_rate(out["49"]))
    if amt_form1116 is not None:
        # i1041si 2025 Line 51, Steps 1-8: an AMT Form 1116 per category with line 18 from Step 6 and line 20 = line 50;
        # line 35 of the first AMT Form 1116 goes on line 51.
        from taxora.form1116_foreign_tax_credit import (category_credit, summary, trust_amt_line18_worksheet)
        if _amt("line 51 (AMT foreign tax credit)", amt_foreign_tax_credit) != 0:
            raise ValueError("Give line 51 or amt_form1116, not both.")
        if esbt:
            raise ValueError("The ESBT S-portion AMT Form 1116 isn't built; refused.")
        if not isinstance(amt_form1116, dict) or set(amt_form1116) - {
                "categories", "foreign_qd_and_net_capital_gain", "elect_adjustment_exception",
                "boycott_reduction_line34", "reviewed"}:
            raise ValueError("amt_form1116 takes categories, foreign_qd_and_net_capital_gain, "
                             "elect_adjustment_exception, boycott_reduction_line34 and reviewed.")
        l18, ws18 = trust_amt_line18_worksheet(
            schedule_i_line27=out["27"], part_iv=out.get("part_iv"),
            foreign_qd_and_net_capital_gain=amt_form1116.get("foreign_qd_and_net_capital_gain", "0"),
            elect_adjustment_exception=amt_form1116.get("elect_adjustment_exception", False) is True)
        reviewed = amt_form1116.get("reviewed") is True
        cats = amt_form1116.get("categories")
        if not isinstance(cats, list) or not cats:
            raise ValueError("amt_form1116 needs a list of categories.")
        rows = []
        for c in cats:
            if not isinstance(c, dict) or {"taxable_income_line18", "regular_tax_line20", "reviewed"} & set(c):
                raise ValueError("AMT Form 1116 lines 18 and 20 come from Schedule I; don't enter them.")
            if c.get("category") == "lump_sum":
                raise ValueError("An AMT Form 1116 for lump-sum distributions isn't built; refused.")
            rows.append(category_credit(**c, taxable_income_line18=str(l18), regular_tax_line20=str(out["50"]),
                                        reviewed=reviewed))
        summ = summary(rows, boycott_reduction_line34=amt_form1116.get("boycott_reduction_line34", "0"),
                       reviewed=reviewed)
        out["amt_form1116"] = {"line18": l18, "line18_worksheet": ws18, "line20": out["50"], "categories": rows,
                               "summary": summ}
        out["51"] = summ["line35"]
    else:
        out["51"] = _amt("line 51 (AMT foreign tax credit)", amt_foreign_tax_credit)
    out["52"] = out["50"] - out["51"]
    out["53"] = (_amt("Schedule G line 1a", schedule_g_1a)
                 - _amt("Schedule G line 2a", schedule_g_2a))
    out["54"] = max(out["52"] - out["53"], ZERO)
    return out


def part_iv_inputs_from_part_v(part_v_result):
    """Lines 56, 57, 63 and 70 from the regular-tax Schedule D Part V (no AMT refigure)."""
    return {"line56": part_v_result["26"], "line57": ZERO, "line63": part_v_result["27"],
            "line70": part_v_result["27"]}
