"""Illinois 2025 schedules behind Form IL-1040: Schedule M, Schedule CR, Schedule NR by line, and the Use Tax worksheet.

Sources (pinned in data/il-2025-sources-sha256.json): the R-12/25 forms and instructions of each schedule and il-1040-instr.pdf.
  Schedule M: 12 = lines 1-11 (IL-1040 line 3); lines 13 and 20 limited to $10,000 each, $20,000 on a joint return;
  32 = 13-31; 42 = 33-41 (IL-1040 line 7).
  Schedule CR: 16 = 1-15; 32 = 18-31; 33 = 17 - 32; 36 = 33 + 34 + 35; 40 = 37 + 38 + 39; 41 = 36 - 40, not below zero;
  43 = column B / column A, three places, at most 1.000; part-year 45-49; 55 = smaller of tax paid and 52 x 53.
  Schedule NR: 20 = column B 5-19; 36 = 22-35; 38 = 21 - 36; 41 = 38 + 39 + 40; 45 = 42 + 43 + 44; 46 = 41 - 45; 48-52.
  UT worksheet: 6.25% and 1%; UT table by AGI; a tax over $600 ($1,200 joint) belongs on Form ST-44.
Refused: column B of Schedule CR where the instructions say no entry (lines 4, 9, 10, 14, 38), a use tax over the limit, a
column A that does not add up to IL-1040 line 1, negative amounts on lines that cannot be a loss.
Column B amounts are entered: the IAF and PST worksheets of the instructions are not built.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATE = Decimal("0.0495")
_INCOME = ("wages (1040 line 1z)", "taxable interest", "ordinary dividends", "state tax refunds", "alimony received",
           "business income or loss", "capital gain or loss", "other gains or losses", "taxable IRA distributions",
           "pensions and annuities", "rents, partnerships, S corporations, trusts", "farm income or loss",
           "unemployment compensation", "taxable Social Security benefits", "other income")
_ADJUST = ("educator expenses", "reservists, artists, officials", "health savings account", "moving, Armed Forces",
           "self-employment tax", "SEP, SIMPLE, plans", "self-employed health insurance", "early withdrawal penalty",
           "alimony paid", "IRA deduction", "student loan interest", None, "Archer MSA", "other adjustments")
_LOSS_ROWS = (5, 6, 7, 10, 11, 14)                                       # positions in _INCOME that may be negative
CR_INCOME = tuple(str(n) for n in range(1, 16))
CR_ADJUST = tuple(str(n) for n in range(18, 32) if n != 29)
NR_INCOME = tuple(str(n) for n in range(5, 20))
NR_ADJUST = tuple(str(n) for n in range(22, 36) if n != 33)
_ADJ_NAMES = [name for name in _ADJUST if name]


def _lines(income, adjust, extra):
    names = list(zip(income, _INCOME)) + list(zip(adjust, _ADJ_NAMES)) + list(extra)
    return tuple((k, f"Line {k}: {name}") for k, name in names)


CR_TABLE = grid(_lines(CR_INCOME, CR_ADJUST, (("34", "tax-exempt interest"), ("35", "other additions"),
                                              ("37", "Social Security and retirement"), ("39", "other subtractions"))),
                ("A", "A: total"), ("B", "B: non-Illinois portion"))
NR_TABLE = grid(_lines(NR_INCOME, NR_ADJUST, (("39", "tax-exempt interest"), ("40", "other additions"),
                                              ("42", "Social Security and retirement"), ("43", "Illinois refund"),
                                              ("44", "other subtractions"))),
                ("A", "A: federal total"), ("B", "B: Illinois portion"))
M_ADDITIONS = {"1": "child's income, Form 8814", "2": "K-1-P and K-1-T additions", "3": "Lloyd's plan loss",
               "4": "529 and ABLE earnings", "5": "special depreciation (IL-4562)", "6": "business expense recapture (nonresident)",
               "7": "plan transferred out of state", "8": "Student-Assistance credit", "9": "nonqualified withdrawals", "11": "other"}
M_SUBTRACTIONS = {"13a": "Bright Start, Bright Directions, College Illinois", "14": "K-1-P and K-1-T subtractions",
                  "15": "claim of right", "16": "job training project", "17": "expenses of federal credits or exempt income",
                  "18": "medical debt relief", "19": "special depreciation (IL-4562)", "20a": "Illinois ABLE account",
                  "21": "military pay", "22": "U.S. bonds and agency interest", "23": "August 1, 1969 valuation",
                  "24": "zone and high impact dividends", "25": "recovery of itemized deductions", "26": "ridesharing",
                  "27": "life insurance, endowment, annuity", "28": "Lloyd's plan income", "29": "pre-need trusts",
                  "30": "health care loan repayments", "31": "Nazi persecution reparations", **{f"34{c}": "Illinois authority bond interest" for c in "abcdefghijklmnopqrstuvwxyz"},
                  "35a": "Guam bonds", "35b": "Puerto Rico bonds", "35c": "Virgin Islands bonds", "35d": "American Samoa bonds",
                  "35e": "Northern Mariana Islands bonds", "35f": "mutual mortgage insurance bonds", "36": "child's U.S. interest", "37": "railroad sick and unemployment pay",
                  "38": "unjust imprisonment", "39": "college plan distributions", "40": "section 280E, cannabis", "41": "fertility fraud awards"}
M_TABLE = grid(tuple((k, f"Line {k}: {v}") for k, v in {**M_ADDITIONS, **M_SUBTRACTIONS}.items()), ("amount", "Amount"))


def _known(name, entered, allowed):
    for k in entered or {}:
        if k not in allowed:
            raise refuse('State IL Schedules', 'see message', f"{name} has no entry line {k}.", f"{name} has no entry line {k}.")


def schedule_m(*, filing_status, amounts):
    """Schedule M lines from {line: {"amount": value}}; 12 goes to IL-1040 line 3 and 42 to line 7."""
    require_state_package("IL")
    name = "Illinois Schedule M"
    _known(name, amounts, {**M_ADDITIONS, **M_SUBTRACTIONS})
    n = lambda k: nonneg(name, "line " + k, (amounts.get(k) or {}).get("amount", "0"))
    l = {k: n(k) for k in (*M_ADDITIONS, *M_SUBTRACTIONS)}
    l["12"] = sum((l[k] for k in M_ADDITIONS), ZERO)
    cap = Decimal(20000 if filing_status == "mfj" else 10000)
    l["13"], l["20"] = min(l["13a"], cap), min(l["20a"], cap)
    l["32"] = l["33"] = sum((l[str(k)] for k in range(13, 32)), ZERO)
    l["42"] = l["33"] + sum((l[k] for k in M_SUBTRACTIONS if int(k[:2]) > 33), ZERO)
    return l


def _columns(name, entered, income, adjust, extra):
    _known(name, entered, (*income, *adjust, *extra))
    out = {}
    for c in "AB":
        for k in (*income, *adjust, *extra):
            v = (entered.get(k) or {}).get(c, "0")
            loss = k in income and income.index(k) in _LOSS_ROWS
            out[f"{k}_{c}"] = signed(v) if loss else nonneg(name, f"line {k} column {c}", v)
    return out


def _decimal(part, base):
    if part <= 0 or base <= 0:
        return ZERO if part <= 0 else Decimal("1.000")
    return min(Decimal("1.000"), (part / base).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


def schedule_cr(*, columns, tax_paid, il_tax_line_12, part_year=False, base_income_line_9=None, exemption_line_10=None):
    """Schedule CR; line 55 goes to IL-1040 line 15. A part-year resident's column A is Schedule NR column B."""
    require_state_package("IL")
    name = "Illinois Schedule CR"
    l = _columns(name, columns, CR_INCOME, CR_ADJUST, ("34", "35", "37", "39"))
    for k in ("4", "9", "10", "14"):
        if l[k + "_B"]:
            raise refuse('State IL Schedules', 'see message', f"{name} line {k} column B takes no entry (instructions).", f"{name} line {k} column B takes no entry (instructions).")
    for c in "AB":
        s = lambda keys: sum((l[f"{k}_{c}"] for k in keys), ZERO)
        l["16_" + c] = l["17_" + c] = s(CR_INCOME)
        l["32_" + c] = s(CR_ADJUST)
        l["33_" + c] = l["17_" + c] - l["32_" + c]
        l["36_" + c] = l["33_" + c] + l["34_" + c] + l["35_" + c]
        l["38_" + c] = nonneg(name, "line 38", (columns.get("4") or {}).get("A", "0")) if c == "A" else ZERO
        l["40_" + c] = l["37_" + c] + l["38_" + c] + l["39_" + c]
        l["41_" + c] = l["42_" + c] = max(ZERO, l["36_" + c] - l["40_" + c])
    l["43"] = _decimal(l["42_B"], l["42_A"])
    l["52"] = signed(str(il_tax_line_12))
    if part_year:
        l["44"], l["46"] = signed(str(base_income_line_9)), nonneg(name, "line 46", str(exemption_line_10))
        l["45"] = _decimal(l["42_A"], l["44"])
        l["47"] = whole(l["45"] * l["46"])
        l["48"] = max(ZERO, l["42_A"] - l["47"])
        l["49"] = l["52"] = whole(l["48"] * RATE)
    l["51"], l["53"] = nonneg(name, "line 51", tax_paid), l["43"]
    l["54"] = whole(l["52"] * l["53"])
    l["55"] = min(l["51"], l["54"])
    return l


def schedule_nr_lines(*, columns, federal_agi, base_income_line_9, exemption_line_10):
    """Schedule NR Steps 3 to 5 by line; 51 and 52 go to IL-1040 lines 11 and 12."""
    require_state_package("IL")
    name = "Illinois Schedule NR"
    l = _columns(name, columns, NR_INCOME, NR_ADJUST, ("39", "40", "42", "43", "44"))
    s = lambda keys, c: sum((l[f"{k}_{c}"] for k in keys), ZERO)
    l["20"] = l["21"] = s(NR_INCOME, "B")
    l["36"], l["37"] = s(NR_ADJUST, "B"), signed(federal_agi)
    column_a = s(NR_INCOME, "A") - s(NR_ADJUST, "A")
    if column_a != l["37"]:
        raise refuse('State IL Schedules', '1', f"{name} column A adds up to {column_a}, not to IL-1040 line 1 ({l['37']}).", f"{name} column A adds up to {column_a}, not to IL-1040 line 1 ({l['37']}).")
    l["38"] = l["21"] - l["36"]
    l["41"] = l["38"] + l["39_B"] + l["40_B"]
    l["45"] = l["42_B"] + l["43_B"] + l["44_B"]
    l["46"] = max(ZERO, l["41"] - l["45"])
    l["47"], l["49"] = signed(str(base_income_line_9)), nonneg(name, "line 49", str(exemption_line_10))
    l["48"] = _decimal(l["46"], l["47"])
    l["50"] = whole(l["49"] * l["48"])
    l["51"] = max(ZERO, l["46"] - l["50"])
    l["52"] = whole(l["51"] * RATE)
    return l


def use_tax_worksheet(*, filing_status, federal_agi="0", general_merchandise="0", food_and_drugs="0", tax_paid_elsewhere="0",
                      use_table=False):
    """IL-1040 line 21 from the UT worksheet, plus the UT table for unrecorded purchases when `use_table` is set."""
    require_state_package("IL")
    name = "Illinois UT worksheet"
    n = lambda k, v: nonneg(name, "line " + k, v)
    l = {"1a": n("1a", general_merchandise), "2a": n("2a", food_and_drugs), "4": n("4", tax_paid_elsewhere)}
    l["1b"], l["2b"] = whole(l["1a"] * Decimal("0.0625")), whole(l["2a"] * Decimal("0.01"))
    l["3"] = l["1b"] + l["2b"]
    l["5"] = max(ZERO, l["3"] - l["4"])
    agi, l["table"] = max(ZERO, signed(federal_agi)), ZERO
    if use_table:
        l["table"] = next((Decimal(tax) for top, tax in ((10000, 3), (20000, 8), (30000, 13), (40000, 18), (50000, 23),
                                                        (75000, 31), (100000, 44)) if agi <= top), whole(agi * Decimal("0.0005")))
    l["total"] = l["5"] + l["table"]
    if l["total"] > (1200 if filing_status == "mfj" else 600):
        raise refuse('State IL Schedules', 'n/a', f"{name} the use tax is over the Form IL-1040 limit; file Form ST-44.", f"{name} the use tax is over the Form IL-1040 limit; file Form ST-44.")
    return l
