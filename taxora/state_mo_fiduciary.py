"""Missouri Form MO-1041 (estates and trusts), 2025, with Form MO-NRF, the adjustment, allocation and federal tax deduction.

Official forms, hash-pinned in data/mo-2025-sources-sha256.json: MO-1041_2025.pdf and MO-NRF_2025.pdf. The tax chart is
the one of Form MO-1040.

MO-1041: entered Form MO-CR credit, Form MO-TC credits, other taxes, interest and additions to tax. A nonresident
estate or trust enters the Missouri taxable income from its Form MO-NRF on line 10, directly or as the `mo_nrf` result
from taxora.state_mo_fiduciary.compute_mo_nrf.

Form MO-NRF (Nonresident Fiduciary Form, revised 12-2025), read from its pinned pages:
  Part 1: federal distributable net income and Missouri-source distributable net income, lines 1-24 (line 4 = 4S + 4L;
    9 = lines 1-8; 16 = lines 10-15; 17 = 9 - 16; 23 = federal column 17 through 22; 24 = Missouri column 17 through 22).
  Part 2: additions and subtractions as printed ("Add Lines 1 and 2"): line 3 is the Missouri source fiduciary
    adjustment; enter a subtraction as a negative number.
  Part 3: line 1 federal income tax deduction from Form 5802 Part 2 line 5b; line 2 Missouri income percentage =
    Part 1 line 24 / line 23, rounded to a whole percent and capped at 100%; line 3 = line 1 x line 2.
  Part 4: shares of the Missouri source fiduciary adjustment (column 5) and distributable net income (column 6) for up
    to four beneficiaries, charitable beneficiaries and the estate or trust: percent x total, whole dollars, with the
    largest remainders taking the rounding dollars so the shares add back to the Part 2 line 3 and Part 1 line 24 totals.
    The percentages must total 100%.
  Part 5: nonresident estate or trust taxable income: line 5 = lines 1-4; line 6 = Part 3 line 3; line 8 = federal
    personal exemption (Form 1041 line 21) x Part 3 line 2 percentage; line 9 = line 5 less lines 6 through 8; line 9
    goes on Form MO-1041 line 10.
  Part 6 (beneficiary K-1 statements) is not calculated here.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.entry_state_tables import grid, rows
from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.state_mo_1040 import tax
from .diagnostics import refuse

FORM = "Form MO-1041"
NRF = "Form MO-NRF"
_PART1 = (
    ("1", "Interest income"), ("2a", "Total ordinary dividends"), ("3", "Business income or (loss)"),
    ("4s", "Capital gain or (loss): short-term"), ("4l", "Capital gain or (loss): long-term"),
    ("5", "Rents, royalties, partnerships, other estates and trusts, etc."), ("6", "Farm income or (loss)"),
    ("7", "Ordinary gain or (loss)"), ("8", "Other income (state nature of income)"), ("10", "Interest"),
    ("11", "Taxes"), ("12", "Fiduciary fees"), ("13", "Charitable deduction"),
    ("14", "Attorney, accountant, and return preparer fees"),
    ("15", "Total other deductions from federal Form 1041, lines 15a and 15b"),
    ("18", "Adjusted tax-exempt interest"),
    ("19", "Total net gain or loss on federal Form 1041, Schedule D, line 19, column (1)"),
    ("20", "Amount from federal Form 1041, Schedule A, line 4 (reduced by any allocable section 1202 exclusion)"),
    ("21", "Capital gains for the tax year included on federal Form 1041, Schedule A, line 1"),
    ("22", "Any gain from federal Form 1041, page 1, line 4 (enter a gain as a negative number)"),
)
_SIGNED = frozenset({"3", "4s", "4l", "5", "6", "7", "8", "18", "19", "20", "21", "22"})

ENTRY_TABLES = {
    "part1": grid(_PART1, ("f", "Federal column"), ("m", "Missouri column")),
    "beneficiaries": rows(("name", "Beneficiary name"), ("percent", "Percent of total (0 to 100)"), limit=4),
}
ENTRY_CAPTIONS = {
    "part1": "Form MO-NRF Part 1: federal and Missouri-source distributable net income lines",
    "beneficiaries": "Form MO-NRF Part 4: up to four beneficiaries (with the charitable and estate shares, total 100%)",
    "additions": "Part 2 line 1: additions",
    "subtractions": "Part 2 line 2: subtractions (enter a subtraction as a negative number)",
    "federal_tax_deduction": "Part 3 line 1: federal income tax deduction from Form 5802 Part 2 line 5b",
    "federal_exemption": "Federal Form 1041 line 21 personal exemption",
    "charitable_percent": "Part 4: charitable beneficiaries' percent",
    "estate_percent": "Part 4: estate or trust percent",
    "principal_gain": "Part 5 line 3: net gain or (loss) from Missouri property allocated to principal",
    "principal_mods": "Part 5 line 4: Missouri modifications related to principal",
    "other_deductions": "Part 5 line 7: other Missouri source deductions and exclusions",
    "mo_nrf": "Form MO-NRF result as JSON (from the MO-NRF screen), instead of entering line m10",
}


@sheet("MO", FORM, "1 federal taxable income; t7 total federal income tax form 5802 line 7; 3 low income housing gain; 4 healthcare sharing ministry; "
       "9 excess federal exemption; m10 nonresident missouri taxable income form monrf; 12 other state credit form mocr; 14 other taxes; "
       "16 credits form motc; 17 payments; 21 interest; 22 additions to tax; a1 state and local income taxes; a2 kansas city and st louis taxes; "
       "a4 other states bond interest; a5 expenses of that interest; a7 other additions; a8 food pantry contributions; a9 nonresident property tax; "
       "a11 exempt federal interest; a12 expenses of that federal interest; a14 state refund included; a15 other subtractions; a16 depreciation adjustment; "
       "a17 agriculture disaster relief; p5 distributable net income", nonresident=False, beneficiary_percents="", charitable_percent="0",
       mo_nrf=None)
def compute(l, nonresident, beneficiary_percents, charitable_percent, mo_nrf=None):
    """beneficiary_percents lists up to four shares of distributable net income, such as 40, 25; the rest belongs to the estate or trust."""
    require_state_package("MO")
    try:
        shares = [Decimal(t.strip()) for t in str(beneficiary_percents).split(",") if t.strip()]
        charity = Decimal(str(charitable_percent) or "0")
    except ArithmeticError:
        raise refuse(FORM, 'n/a', f"{FORM}: enter percents as numbers, such as 40, 25.", f"{FORM}: enter percents as numbers, such as 40, 25.") from None
    if len(shares) > 4 or any(not s.is_finite() or s < 0 for s in [*shares, charity]) or sum(shares, charity) > 100:
        raise refuse(FORM, 'n/a', f"{FORM}: enter up to four beneficiary percents that total 100 or less with the charitable share.", f"{FORM}: enter up to four beneficiary percents that total 100 or less with the charitable share.")
    monrf = l.pop("m10")
    if mo_nrf is not None:
        if not nonresident:
            raise refuse(FORM, '10', f"{FORM}: Form MO-NRF income is for a nonresident estate or trust.", f"{FORM}: Form MO-NRF income is for a nonresident estate or trust.")
        if monrf:
            raise refuse(FORM, '10', f"{FORM}: supply either line m10 or the Form MO-NRF result, not both.", f"{FORM}: supply either line m10 or the Form MO-NRF result, not both.")
        if not isinstance(mo_nrf, dict) or "p5_9" not in mo_nrf:
            raise refuse(FORM, '10', f"{FORM}: the Form MO-NRF result has no Missouri taxable income (line 9).", "Use the Form MO-NRF calculation result or enter line m10.")
        try:
            monrf = whole(money(str(mo_nrf["p5_9"])))
        except (ArithmeticError, ValueError):
            raise refuse(FORM, '10', f"{FORM}: the Form MO-NRF line 9 must be a dollar amount.", "Use the Form MO-NRF calculation result or enter line m10.") from None
    if nonresident:
        if any(l[n] for n in ("1", "t7", "3", "4", "9", "12")):
            raise refuse(FORM, '1', f"{FORM}: a nonresident estate or trust leaves lines 1 to 9 and 12 blank and uses Form MO-NRF.", f"{FORM}: a nonresident estate or trust leaves lines 1 to 9 and 12 blank and uses Form MO-NRF.")
    elif monrf:
        raise refuse(FORM, 'n/a', f"{FORM}: Form MO-NRF income is for a nonresident estate or trust.", f"{FORM}: Form MO-NRF income is for a nonresident estate or trust.")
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
    rows_ = [*((f"r{i}", s) for i, s in enumerate(shares, 1)), ("r5", charity)]
    if adjustment:
        left, dni_left = adjustment, dni
        for row, percent in rows_:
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
            raise refuse(FORM, '9', f"{FORM} line 9: the exemption is only for a zero line 1 with a positive line 8, up to that amount.", f"{FORM} line 9: the exemption is only for a zero line 1 with a positive line 8, up to that amount.")
        l["10"] = max(ZERO, l["8"] - l["9"])
    l["11"] = tax(str(l["10"]))
    at_most(FORM, l, "12", l["11"], "the tax on line 11")
    l["13"] = l["11"] - l["12"]
    l["15"] = l["13"] + l["14"]
    l["18"] = l["16"] + l["17"]
    l["19"], l["20"] = max(ZERO, l["18"] - l["15"]), max(ZERO, l["15"] - l["18"])
    l["23"] = total(l, "20", "21", "22")


def _amount(label, value, *, negative=True):
    try:
        out = whole(money(str(value).strip() if value not in (None, "") else "0"))
    except (ArithmeticError, ValueError):
        raise refuse(NRF, label, f"{NRF} {label} must be a dollar amount.", f"Enter {label} as a dollar amount.") from None
    if not negative and out < 0:
        raise refuse(NRF, label, f"{NRF} {label} cannot be negative.", f"Enter {label} as zero or a positive amount.")
    return out


def _percent(label, value):
    text = str(value).strip().rstrip("%") if value not in (None, "") else "0"
    try:
        out = Decimal(text)
    except ArithmeticError:
        raise refuse(NRF, label, f"{NRF} {label} must be a percentage from 0 to 100.", f"Enter {label} as a number from 0 to 100.") from None
    if not out.is_finite() or out < 0 or out > 100:
        raise refuse(NRF, label, f"{NRF} {label} must be a percentage from 0 to 100.", f"Enter {label} as a number from 0 to 100.")
    return out


def _shares(amount, weights):
    """Whole-dollar shares adding back to `amount`; the largest remainders take the rounding dollars."""
    weights = list(weights)
    if not weights or not any(weights):
        return [ZERO for _ in weights]
    sign = -1 if amount < 0 else 1
    pool = abs(amount)
    raw = [pool * weight / 100 for weight in weights]
    base = [int(value) for value in raw]
    left = int(pool - sum(base))
    order = sorted(range(len(raw)), key=lambda i: (raw[i] - base[i], -i), reverse=True)
    for i in order[:left]:
        base[i] += 1
    return [Decimal(sign * n) for n in base]


def compute_mo_nrf(*, part1=None, additions="0", subtractions="0", federal_tax_deduction="0", federal_exemption="0",
                   charitable_percent="0", estate_percent="0", principal_gain="0", principal_mods="0",
                   other_deductions="0", beneficiaries=None, reviewed=False):
    """Missouri Form MO-NRF (Nonresident Fiduciary Form), 2025, Parts 1-5.

    `part1` is {line: {"f": federal, "m": missouri}} from the Form MO-NRF Part 1 grid. `beneficiaries` are the Part 4
    rows with a `percent`. Returns line keys with the column as a suffix (for example `1f`, `1m`, `23f`, `24m`), Part 2
    keys `additions`, `subtractions`, `p2_3`; Part 3 `p3_1`-`p3_3`; Part 4 shares (`b1_pct` ... `est_dni`, totals) and
    Part 5 `p5_1`-`p5_9`. Line 9 (`p5_9`) goes on Form MO-1041 line 10. Part 6 beneficiary statements are not built.
    """
    require_state_package("MO")
    if not reviewed:
        raise refuse(NRF, "n/a", f"{NRF} input must be reviewed.", f"{NRF} input must be reviewed.")
    if part1 is None:
        part1 = {}
    if not isinstance(part1, dict):
        raise refuse(NRF, "Part 1", f"{NRF} Part 1 entries must be named line boxes.", "Use the Part 1 federal and Missouri boxes.")
    allowed = {line for line, _ in _PART1}
    cols = {"f": {}, "m": {}}
    for raw_line, values in part1.items():
        line = str(raw_line).lower()
        if line not in allowed:
            raise refuse(NRF, f"Part 1 line {raw_line}", f"{NRF} Part 1 has no line {raw_line}.", "Use the printed Part 1 lines.")
        if not isinstance(values, dict):
            raise refuse(NRF, f"Part 1 line {line}", f"{NRF} Part 1 line {line} needs a federal and a Missouri amount.", "Use the Part 1 grid.")
        for column in ("f", "m"):
            raw = values.get(column, "")
            if str(raw).strip() in ("", "None"):
                continue
            cols[column][line] = _amount(f"Part 1 line {line} column {column.upper()}", raw,
                                          negative=line in _SIGNED)
    for column in ("f", "m"):
        values = cols[column]
        values["4"] = values.get("4s", ZERO) + values.get("4l", ZERO)
        values["9"] = sum((values.get(name, ZERO) for name in ("1", "2a", "3", "4", "5", "6", "7", "8")), ZERO)
        values["16"] = sum((values.get(name, ZERO) for name in ("10", "11", "12", "13", "14", "15")), ZERO)
        values["17"] = values["9"] - values["16"]
    fed, mo = cols["f"], cols["m"]
    out = {}
    for column, values in (("f", fed), ("m", mo)):
        for line in ("1", "2a", "3", "4s", "4l", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15",
                     "16", "17", "18", "19", "20", "21", "22"):
            if line in values:
                out[f"{line}{column}"] = values[line]
    out["23f"] = sum((fed.get(name, ZERO) for name in ("17", "18", "19", "20", "21", "22")), ZERO)
    out["24m"] = sum((mo.get(name, ZERO) for name in ("17", "18", "19", "20", "21", "22")), ZERO)

    additions_v = _amount("Part 2 line 1 additions", additions)
    subtractions_v = _amount("Part 2 line 2 subtractions", subtractions)
    out["additions"], out["subtractions"] = additions_v, subtractions_v
    out["p2_3"] = additions_v + subtractions_v

    ftax = _amount("Part 3 line 1 federal income tax deduction", federal_tax_deduction, negative=False)
    if out["23f"] <= 0:
        if out["24m"] != 0:
            raise refuse(NRF, "Part 3 line 2", f"{NRF} Part 1 line 23 must be positive to figure the Missouri income percentage.", "Check the Part 1 federal and Missouri columns.")
        percent = ZERO
    else:
        percent = (out["24m"] * 100 / out["23f"]).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        percent = min(Decimal(100), max(ZERO, percent))
    out["p3_1"], out["p3_2"], out["p3_3"] = ftax, percent, whole(ftax * percent / 100)

    given = beneficiaries if beneficiaries is not None else []
    if isinstance(given, dict):
        given = [given[key] for key in sorted(given, key=lambda k: (len(str(k)), str(k)))]
    if not isinstance(given, list) or len(given) > 4:
        raise refuse(NRF, "Part 4", "Give at most four beneficiary rows.", "Enter four beneficiary rows or fewer.")
    percents, names = [], []
    for index, row in enumerate(given, 1):
        if not isinstance(row, dict):
            raise refuse(NRF, f"Part 4 beneficiary {index}", "A beneficiary row needs a percent.", "Use the beneficiary rows with a percent.")
        names.append(str(row.get("name", "")).strip())
        percents.append(_percent(f"Part 4 beneficiary {index} percent", row.get("percent", "0")))
    charity = _percent("Part 4 charitable beneficiaries percent", charitable_percent)
    estate = _percent("Part 4 estate or trust percent", estate_percent)
    weights = [*percents, charity, estate]
    total_pct = sum(weights, ZERO)
    if total_pct != 100:
        raise refuse(NRF, "Part 4 totals", f"{NRF} Part 4 percentages must total 100% (now {total_pct.normalize():f}%).", "Set the beneficiary, charitable and estate percentages to total 100%.")
    adj_shares = _shares(out["p2_3"], weights)
    dni_shares = _shares(out["24m"], weights)
    for index, (name, value) in enumerate(zip(names, percents), 1):
        if value == 0 and not name:
            continue
        out[f"b{index}_pct"], out[f"b{index}_adj"], out[f"b{index}_dni"] = value, adj_shares[index - 1], dni_shares[index - 1]
    out["char_pct"], out["char_adj"], out["char_dni"] = charity, adj_shares[len(percents)], dni_shares[len(percents)]
    out["est_pct"], out["est_adj"], out["est_dni"] = estate, adj_shares[-1], dni_shares[-1]
    out["tot_pct"], out["tot_adj"], out["tot_dni"] = total_pct, sum(adj_shares, ZERO), sum(dni_shares, ZERO)

    out["p5_1"] = out["est_dni"]
    out["p5_2"] = out["est_adj"]
    out["p5_3"] = _amount("Part 5 line 3 principal gain or (loss)", principal_gain)
    out["p5_4"] = _amount("Part 5 line 4 principal modifications", principal_mods)
    out["p5_5"] = total(out, "p5_1", "p5_2", "p5_3", "p5_4")
    out["p5_6"] = out["p3_3"]
    out["p5_7"] = _amount("Part 5 line 7 other deductions", other_deductions, negative=False)
    exemption = _amount("Federal Form 1041 line 21 exemption", federal_exemption, negative=False)
    out["p5_8"] = whole(exemption * percent / 100)
    out["p5_9"] = out["p5_5"] - out["p5_6"] - out["p5_7"] - out["p5_8"]
    return out
