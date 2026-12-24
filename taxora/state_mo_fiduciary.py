"""Missouri Form MO-1041 (estates and trusts), 2025, with its adjustment, allocation and the Form 5802 Part 1 federal tax deduction.

Official form with instructions, hash-pinned in data/mo-2025-sources-sha256.json. The tax chart is the one of Form MO-1040.
Entered: Form MO-CR credit, Form MO-TC credits, other taxes, interest and additions to tax. A nonresident estate or trust enters the
Missouri taxable income of its Form MO-NRF, or gives the form's amounts as monrf (state_mo_monrf) to have it figured.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from taxora.state_mo_1040 import tax

FORM = "Form MO-1041"


@sheet("MO", FORM, "1 federal taxable income; t7 total federal income tax form 5802 line 7; 3 low income housing gain; 4 healthcare sharing ministry; "
       "9 excess federal exemption; m10 nonresident missouri taxable income form monrf; 12 other state credit form mocr; 14 other taxes; "
       "16 credits form motc; 17 payments; 21 interest; 22 additions to tax; a1 state and local income taxes; a2 kansas city and st louis taxes; "
       "a4 other states bond interest; a5 expenses of that interest; a7 other additions; a8 food pantry contributions; a9 nonresident property tax; "
       "a11 exempt federal interest; a12 expenses of that federal interest; a14 state refund included; a15 other subtractions; a16 depreciation adjustment; "
       "a17 agriculture disaster relief; p5 distributable net income", nonresident=False, beneficiary_percents="", charitable_percent="0", monrf=None)
def compute(l, nonresident, beneficiary_percents, charitable_percent, monrf):
    """beneficiary_percents lists up to four shares of distributable net income, such as 40, 25; the rest belongs to the estate or trust."""
    require_state_package("MO")
    try:
        shares = [Decimal(t.strip()) for t in str(beneficiary_percents).split(",") if t.strip()]
        charity = Decimal(str(charitable_percent) or "0")
    except ArithmeticError:
        raise ValueError(f"{FORM}: enter percents as numbers, such as 40, 25.") from None
    if len(shares) > 4 or any(not s.is_finite() or s < 0 for s in [*shares, charity]) or sum(shares, charity) > 100:
        raise ValueError(f"{FORM}: enter up to four beneficiary percents that total 100 or less with the charitable share.")
    nrf = monrf
    monrf = l.pop("m10")
    if nrf is not None:
        from taxora.state_mo_monrf import compute_monrf
        given = dict(nrf)
        if not nonresident or monrf or {"percents", "charitable_percent"} & set(given):
            raise ValueError(f"{FORM}: Form MO-NRF is figured for a nonresident estate or trust, with the beneficiary percents of "
                             "this form and no typed line 10.")
        l["monrf"] = compute_monrf(percents=shares, charitable_percent=str(charity), **given)
        monrf = l["monrf"]["P5_9"]
    if nonresident:
        if any(l[n] for n in ("1", "t7", "3", "4", "9", "12")):
            raise ValueError(f"{FORM}: a nonresident estate or trust leaves lines 1 to 9 and 12 blank and uses Form MO-NRF.")
    elif monrf:
        raise ValueError(f"{FORM}: Form MO-NRF income is for a nonresident estate or trust.")
    for expense in ("a5", "a12"):
        if l[expense] < 500:
            l[expense] = ZERO
    for net, gross, less in (("a3", "a1", "a2"), ("a6", "a4", "a5"), ("a13", "a11", "a12")):
        at_most(FORM, l, less, l[gross], f"line {gross}")
        l[net] = l[gross] - l[less]
    l["a10"] = total(l, "a3", "a6", "a7", "a8", "a9")
    l["a18"] = total(l, "a13", "a14", "a15", "a16", "a17")
    l["a19"], l["a20"] = max(ZERO, l["a10"] - l["a18"]), max(ZERO, l["a18"] - l["a10"])
    adjustment = l["a19"] + l["a20"]
    dni = l.pop("p5")
    rows = [*((f"r{i}", s) for i, s in enumerate(shares, 1)), ("r5", charity)]
    if adjustment:
        left, dni_left = adjustment, dni
        for row, percent in rows:
            if percent:
                l[row + "p"], l[row + "d"], l[row + "a"] = percent, whole(dni * percent / 100), whole(adjustment * percent / 100)
                left -= l[row + "a"]
                dni_left -= l[row + "d"]
        # The estate or trust takes the rest, so the column adds up.
        l["r6p"], l["r6d"], l["r6a"], l["r7d"], l["r7a"] = 100 - sum(shares, charity), dni_left, left, dni, adjustment
    share = l.get("r6a", ZERO)
    if nonresident:
        l["10"] = monrf
    else:
        l["5"], l["7"] = (share, ZERO) if l["a20"] else (ZERO, share)
        # Form 5802 Part 1: line 4 income, line 8a percent of the federal tax, line 8b at most 5,000.
        agi = l["1"] - l["5"] + l["7"]
        percent = next((p for top, p in ((25000, 35), (50000, 25), (100000, 15), (125000, 5)) if agi <= top), 0)
        l["2"] = min(Decimal(5000), whole(l["t7"] * percent / 100))
        l["6"] = total(l, "2", "3", "4", "5")
        l["8"] = l["1"] - l["6"] + l["7"]
        if l["9"] and (l["1"] or l["8"] <= 0 or l["9"] > l["8"]):
            raise ValueError(f"{FORM} line 9: the exemption is only for a zero line 1 with a positive line 8, up to that amount.")
        l["10"] = max(ZERO, l["8"] - l["9"])
    l["11"] = tax(str(l["10"]))
    at_most(FORM, l, "12", l["11"], "the tax on line 11")
    l["13"] = l["11"] - l["12"]
    l["15"] = l["13"] + l["14"]
    l["18"] = l["16"] + l["17"]
    l["19"], l["20"] = max(ZERO, l["18"] - l["15"]), max(ZERO, l["15"] - l["18"])
    l["23"] = total(l, "20", "21", "22")


from taxora.entry_state_tables import grid as _grid, record as _record  # noqa: E402
from taxora.state_mo_monrf import DEDUCTIONS as _DED, INCOME as _INC, OTHER as _OTH  # noqa: E402

ENTRY_TABLES = {"monrf": _record(
    ("part1", "MO-NRF Part 1", _grid(tuple((k, f"Line {k}") for k in _INC + _DED + _OTH), ("f", "Federal"), ("m", "Missouri"))),
    ("additions", "Part 2 line 1: additions"), ("subtractions", "Part 2 line 2: subtractions"),
    ("form5802_line5b", "Part 3 line 1: Form 5802 Part 2 line 5b"), ("principal_gain", "Part 5 line 3"),
    ("principal_modifications", "Part 5 line 4"), ("other_deductions", "Part 5 line 7"),
    ("federal_exemption", "Part 5 line 8: federal Form 1041 line 21"))}
