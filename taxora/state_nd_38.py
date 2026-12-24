"""North Dakota 2025 Form 38, fiduciary income tax return, with the Tax Computation Schedule and Schedules BI and CR.

Sources (pinned in data/nd-2025-sources-sha256.json): 28707-form-38-2025.pdf (SFN 28707, 12-2025, with the 2025
estates and trusts tax rate schedule) and 2025-fiduciary-income-tax-instructions.pdf (with the line 4b worksheet).
  Tax Computation Schedule, Part 1: 3 = 1 + 2; 4e = 4a to 4d; 5 = 3 - 4e; 6 = the rate schedule (0% to $3,250;
  1.95% to $11,650; $163.80 + 2.50% over); nonresidents: 7a = Part 2 line 11 column A - line 4a; 7b = line 11
  column B; 7c = 7b / 7a to four decimals, 1 when 7b is more than 7a; 8 = 6 (residents) or 6 x 7c.
  Line 4b worksheet: 3 = the smaller of Schedule D (1041) lines 18a and 19, column (2) (none when either is zero or
  less); nonresidents: 4c = 4a + 4b (none when 4b or 4c is zero or less), 4d = the smaller of 4b and 4c, 5 = the
  smaller of 3 and 4d; 7 = 5 - 6; 8 = 40% of line 7. Line 4c: 40% of the qualified dividends allocated to the estate
  or trust (the North Dakota part for a nonresident).
  Part 2: 9 = 1 to 8; 11 = 9 - 10, in each column; column C = column A - column B.
  Schedule BI: column 6 (withholding) and column 7 (composite tax) = 2.50% of column 5 for a nonresident beneficiary;
  zero when column 5 is zero or less; none with Form PWA or PWE. Lines 3 and 4 go to page 1 lines 5 and 6.
  Schedule CR (residents): 3 = 2 / 1 to four decimals; 5 = 3 x 4; 7 = the smaller of 5 and 6.
  Page 1: 4 = 1 - 2 - 3; 7 = 4 + 5 + 6; 10 = 8 + 9; 11 = 10 - 7; 13 = 11 - 12; 14 = 7 - 10 (11, 13 and 14 are zero
  when under $5); 16 = 14 + 15 + 17.
Readings: whole dollars (the instructions allow rounding); line 4 not below zero; line 7c zero when 7b is zero or less;
  the Schedule CR ratio limited to 0 to 1.
Refused: unreviewed input; Part 2 columns B on a resident return or missing on a nonresident one; Schedule CR on a
  nonresident return; line 12 above line 11; unknown lines.
Entered, not computed: additions (line 2), U.S. interest and other subtractions (4a, 4d), Schedule 38-TC credits,
  Schedule 38-UT interest, penalty and interest. Not built: Schedule K-1 (Form 38), printing and a screen.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "North Dakota Form 38"
RESIDENCY = ("resident", "nonresident")
ENTRY_CHOICES = {"residency": RESIDENCY}
PASS_THROUGH_RATE = Decimal("0.025")
EXCLUSION = Decimal("0.40")
PART2 = ("1", "2", "3", "4", "5", "6", "7", "8", "10")
PART2_SIGNED = ("3", "4", "5", "6", "7", "8")
ENTERED = ("2", "4a", "4d", "3_credits", "8", "9", "12", "15", "17")


def tax(amount):
    require_state_package("ND")
    a = Decimal(amount)
    if a <= 3250:
        return ZERO
    if a <= 11650:
        return whole((a - 3250) * Decimal("0.0195"))
    return whole(Decimal("163.80") + (a - 11650) * Decimal("0.025"))


def _amt(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def _ratio(top, bottom):
    return (top / bottom).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def ltcg_exclusion(*, residency, d18a, d19, nd_short="0", nd_long="0", in_other_subtractions="0"):
    """The line 4b worksheet."""
    require_state_package("ND")
    out = {"1": _amt("worksheet line 1", d18a, True), "2": _amt("worksheet line 2", d19, True)}
    if out["1"] <= 0 or out["2"] <= 0:
        return dict(out, **{"8": ZERO})
    out["3"] = min(out["1"], out["2"])
    if residency == "resident":
        out["5"] = out["3"]
    else:
        out["4a"], out["4b"] = _amt("worksheet line 4a", nd_short, True), _amt("worksheet line 4b", nd_long, True)
        out["4c"] = out["4a"] + out["4b"]
        if out["4b"] <= 0 or out["4c"] <= 0:
            return dict(out, **{"8": ZERO})
        out["4d"] = min(out["4b"], out["4c"])
        out["5"] = min(out["3"], out["4d"])
    out["6"] = min(_amt("worksheet line 6", in_other_subtractions), out["5"])
    out["7"] = out["5"] - out["6"]
    out["8"] = whole(out["7"] * EXCLUSION)
    return out


def compute_form38(*, residency="resident", federal_taxable_income="0", lines=None, ltcg=None,
                   qualified_dividends="0", part2_a=None, part2_b=None, beneficiaries=(), schedule_cr=None,
                   reviewed=False):
    """lines: 2, 4a, 4d, 3_credits (page 1 line 3), 8, 9, 12, 15, 17. ltcg: the line 4b worksheet inputs (d18a, d19 and,
    for nonresidents, nd_short, nd_long; in_other_subtractions). qualified_dividends: the fiduciary's (North Dakota)
    qualified dividends. part2_a, part2_b: Part 2 lines 1-8 and 10 in columns A and B. beneficiaries: Schedule BI
    {"nd_share": column 5, "method": "withholding", "composite" or "pwa"} for each nonresident beneficiary.
    schedule_cr: {"2": other-state income, "6": other-state tax} for a resident.
    """
    require_state_package("ND")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if residency not in RESIDENCY:
        raise ValueError(f"{_P}: residency must be resident or nonresident.")
    ln = dict(lines or {})
    extra = set(ln) - set(ENTERED)
    if extra:
        raise ValueError(f"{_P}: unknown lines {sorted(extra)}.")
    out = {"T1": _amt("line 1", federal_taxable_income, True)}
    for k in ENTERED:
        out[k] = _amt(f"line {k}", ln.get(k))
    out["T2"], out["T4a"], out["T4d"] = out.pop("2"), out.pop("4a"), out.pop("4d")
    out["T3"] = out["T1"] + out["T2"]
    w = ltcg_exclusion(residency=residency, **dict(ltcg or {"d18a": "0", "d19": "0"}))
    out.update({f"W{k}": v for k, v in w.items()})
    out["T4b"] = w["8"]
    out["T4c"] = whole(_amt("qualified dividends", qualified_dividends) * EXCLUSION)
    out["T4e"] = out["T4a"] + out["T4b"] + out["T4c"] + out["T4d"]
    out["T5"] = out["T3"] - out["T4e"]
    out["T6"] = tax(out["T5"])
    cols = {"A": dict(part2_a or {})}
    if residency == "nonresident":
        if part2_b is None:
            raise ValueError(f"{_P}: a nonresident estate or trust completes Part 2 column B.")
        cols["B"] = dict(part2_b)
    elif part2_b:
        raise ValueError(f"{_P}: Part 2 columns B and C are for nonresident estates and trusts.")
    for col, vals in cols.items():
        if set(vals) - set(PART2):
            raise ValueError(f"{_P} Part 2 column {col}: unknown lines {sorted(set(vals) - set(PART2))}.")
        for k in PART2:
            out[f"P{k}{col}"] = _amt(f"Part 2 line {k} column {col}", vals.get(k), k in PART2_SIGNED)
        out[f"P9{col}"] = sum((out[f"P{k}{col}"] for k in PART2[:-1]), ZERO)
        out[f"P11{col}"] = out[f"P9{col}"] - out[f"P10{col}"]
    if residency == "nonresident":
        for k in PART2 + ("9", "11"):
            out[f"P{k}C"] = out[f"P{k}A"] - out[f"P{k}B"]
        out["T7a"], out["T7b"] = out["P11A"] - out["T4a"], out["P11B"]
        if out["T7b"] <= 0:
            out["T7c"] = ZERO
        elif out["T7b"] > out["T7a"]:
            out["T7c"] = Decimal(1)
        else:
            out["T7c"] = _ratio(out["T7b"], out["T7a"])
        out["T8"] = whole(out["T6"] * out["T7c"])
    else:
        out["T8"] = out["T6"]
    out["1"] = out["T8"]
    # Schedule CR
    if schedule_cr:
        if residency != "resident":
            raise ValueError(f"{_P}: Schedule CR is for resident estates and trusts.")
        cr = dict(schedule_cr)
        if set(cr) - {"2", "6"}:
            raise ValueError(f"{_P} Schedule CR: unknown lines {sorted(set(cr) - {'2', '6'})}.")
        out["CR1"], out["CR2"] = out["P11A"], _amt("Schedule CR line 2", cr.get("2"), True)
        out["CR3"] = min(max(_ratio(out["CR2"], out["CR1"]), ZERO), Decimal(1)) if out["CR1"] > 0 else ZERO
        out["CR4"] = out["1"]
        out["CR5"] = whole(out["CR3"] * out["CR4"])
        out["CR6"] = _amt("Schedule CR line 6", cr.get("6"))
        out["CR7"] = min(out["CR5"], out["CR6"])
    out["2"] = out.get("CR7", ZERO)
    out["3"] = out.pop("3_credits")
    out["4"] = max(out["1"] - out["2"] - out["3"], ZERO)
    # Schedule BI
    withheld = composite = ZERO
    for i, b in enumerate(beneficiaries, 1):
        b = dict(b)
        method = b.get("method")
        if method not in ("withholding", "composite", "pwa"):
            raise ValueError(f"{_P} Schedule BI beneficiary {i}: method must be withholding, composite or pwa.")
        c5 = _amt(f"Schedule BI beneficiary {i} column 5", b.get("nd_share"), True)
        amount = whole(max(c5, ZERO) * PASS_THROUGH_RATE)
        out[f"BI5_{i}"] = c5
        out[f"BI6_{i}"] = amount if method == "withholding" else ZERO
        out[f"BI7_{i}"] = amount if method == "composite" else ZERO
        withheld += out[f"BI6_{i}"]
        composite += out[f"BI7_{i}"]
    out["BI3"] = out["5"] = withheld
    out["BI4"] = out["6"] = composite
    out["7"] = out["4"] + out["5"] + out["6"]
    out["10"] = out["8"] + out["9"]
    over = out["10"] - out["7"]
    out["11"] = over if over >= 5 else ZERO
    if out["12"] > out["11"]:
        raise ValueError(f"{_P} line 12 cannot be more than the overpayment on line 11.")
    refund = out["11"] - out["12"]
    out["13"] = refund if refund >= 5 else ZERO
    out["14"] = -over if -over >= 5 else ZERO
    out["16"] = out["14"] + out["15"] + out["17"]
    return out
