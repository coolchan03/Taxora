"""California 2025 schedules behind Forms 540 and 540NR: Schedule CA, Schedule P (AMT), FTB 3506 and FTB 3514.

Sources (pinned in data/ca-2025-sources-sha256.json): 2025 Schedule CA (540), Schedule CA (540NR), Schedule P (540), FTB 3506,
FTB 3514 and its booklet, and the 540 and 540NR booklets. The FTB 3506 and Schedule P instructions are official web pages
(ftb.ca.gov/forms/2025/2025-3506-instructions.html, 2025-540-p-instructions.html), read 2026-12-23; web pages have no hash pin.
  Schedule CA income: 1z, 9a, 10, 25, 26 and 27 add up by column; a negative 27 in column B or C moves to the other line of the
  return; Form 540NR column D = A - B + C and column E is entered. Itemized: 7.5% medical floor, line 5e cap $40,000 ($20,000
  MFS) with 5e B = 5a B and 5e C = 5d - 5e, 2% floor on lines 19-21, and the worksheet for line 29 (smaller of 80% of the
  deductions that are not exempt and 6% of AGI over $252,203 / $378,310 / $504,411).
  FTB 3506: $3,000 / $6,000 limit, line 7 decimal .35 down to .20, line 9 decimal .50 / .43 / .34, none over $100,000; Part IV.
  FTB 3514: earned income and AGI below $32,901, investment income $4,814 or less, the EITC table, young child credit $1,189
  less $21.71 per $100 over $27,425, foster youth credit $1,189 each; part-year share by Form 540NR line 38.
  Schedule P Part I and II: exemption $92,749 / $123,667 / $61,830 less 25% of AMTI over the threshold, 7% rate.
Refused: FTB 3506 line 11 (2024 expenses paid in 2025) beyond an entered amount, FTB 3514 for a separate filer unless the
separated-spouse rule is confirmed, an AMT exemption for a child under 24, business credits in Schedule P Part III.
Not limited here: the federal reduction of the $40,000 tax cap at high income is not printed on Schedule CA; line 5e follows
the form as printed.
"""
from decimal import Decimal, ROUND_DOWN

from taxora._state_lines import ZERO, count, nonneg, signed, status, whole
from taxora.entry_state_tables import Box, call, grid, record
from taxora.release_scope import require_state_package
from taxora.state_ca_tables_2025 import EITC_ROWS
from .diagnostics import refuse

STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_OTHER = "abcdefghijklmnopqrstuv"
WAGES = tuple("A1" + c for c in "abcdefghi")
SECTION_A = ("A2b", "A3b", "A4b", "A5b", "A6b", "A7a")
SECTION_B = ("B1", "B2a", "B3", "B4", "B5", "B6", "B7")
OTHER_INCOME = tuple("B8" + c for c in _OTHER + "z")
LOSSES = ("9b1", "9b2", "9b3")
ADJUSTMENTS = tuple(str(n) for n in (11, 12, 13, 14, 15, 16, 17, 18)) + ("19a", "20", "21", "23")
OTHER_ADJUSTMENTS = tuple("24" + c for c in "abcdefghijkz")
INCOME_LINES = WAGES + SECTION_A + SECTION_B + OTHER_INCOME + LOSSES + ADJUSTMENTS + OTHER_ADJUSTMENTS
_MINUS = ("B8a", "B8d", "B8s")                              # printed in parentheses: entered as a positive amount
_SIGNED = {"A7a", "B3", "B4", "B5", "B6", "B8z", "24z", "B8j", "B8p"}
_CAPTIONS = {
    "A1a": "1a: W-2 box 1 wages", "A1b": "1b: household wages", "A1c": "1c: tips", "A1d": "1d: Medicaid waiver payments",
    "A1e": "1e: dependent care benefits", "A1f": "1f: adoption benefits", "A1g": "1g: Form 8919 wages",
    "A1h": "1h: other earned income", "A1i": "1i: combat pay election", "A2b": "2b: taxable interest",
    "A3b": "3b: ordinary dividends", "A4b": "4b: IRA distributions", "A5b": "5b: pensions and annuities",
    "A6b": "6b: Social Security benefits", "A7a": "7a: capital gain or loss", "B1": "B-1: State tax refund",
    "B2a": "B-2a: alimony received", "B3": "B-3: business income", "B4": "B-4: other gains", "B5": "B-5: rents, partnerships, S corporations",
    "B6": "B-6: farm income", "B7": "B-7: unemployment", "9b1": "9b1: disaster loss (FTB 3805V)", "9b2": "9b2: NOL (FTB 3805V)",
    "9b3": "9b3: NOL (FTB 3805Z, 3807, 3809)", "11": "11: educator expenses", "12": "12: reservists and performers",
    "13": "13: health savings account", "14": "14: moving expenses", "15": "15: self-employment tax", "16": "16: SEP, SIMPLE, plans",
    "17": "17: self-employed health insurance", "18": "18: early withdrawal penalty", "19a": "19a: alimony paid",
    "20": "20: IRA deduction", "21": "21: student loan interest", "23": "23: Archer MSA",
}


def _income_table(columns):
    lines = tuple((k, "Line " + _CAPTIONS.get(k, k.removeprefix("B"))) for k in INCOME_LINES)
    return grid(lines, *columns)


_ABC = (("A", "A: federal"), ("B", "B: subtractions"), ("C", "C: additions"))
RESIDENT_INCOME = _income_table(_ABC)
NONRESIDENT_INCOME = _income_table((*_ABC, ("E", "E: California amounts")))
ITEMIZED_GRID = ("5a", "5b", "5c", "6", "8a", "8b", "8c", "9", "11", "12", "13", "15", "16")
_ITEM = {"5a": "5a: State and local income or sales tax", "5b": "5b: real estate tax", "5c": "5c: personal property tax",
         "6": "6: other taxes", "8a": "8a: mortgage interest, Form 1098", "8b": "8b: mortgage interest, no Form 1098",
         "8c": "8c: points", "9": "9: investment interest", "11": "11: gifts by cash", "12": "12: gifts other than cash",
         "13": "13: gift carryover", "15": "15: casualty and theft", "16": "16: other"}
ITEMIZED = record(
    Box("lines", "Lines 5a-16", grid(tuple((k, "Line " + _ITEM[k]) for k in ITEMIZED_GRID), *_ABC)),
    Box("medical", "Line 1: medical and dental expenses"), Box("medical_b", "Line 4, column B"), Box("medical_c", "Line 4, column C"),
    Box("job_expenses", "Line 19: unreimbursed employee expenses"), Box("tax_preparation", "Line 20: tax preparation fees"),
    Box("other_expenses", "Line 21: other expenses"), Box("other_adjustments", "Line 27: other adjustments (may be negative)"),
    Box("exempt_from_limit", "Worksheet line 2: medical, investment interest, casualty and gambling losses on federal Schedule A"))


def _column_cells(entered, allowed, columns, prefix):
    unknown = sorted(set(entered or {}) - set(allowed))
    if unknown:
        raise refuse('State CA Schedules', 'see message', f"{prefix} has no line {unknown[0]}.", f"{prefix} has no line {unknown[0]}.")
    return {k: {c: (entered or {}).get(k, {}).get(c, "0") for c in columns} for k in allowed}


def schedule_ca_income(*, income, nonresident=False):
    """Schedule CA income section: {"A1a_A": amount, ..., "27_B": ...}. Column E is used on Form 540NR only."""
    require_state_package("CA")
    name = "California Schedule CA (540NR)" if nonresident else "California Schedule CA (540)"
    columns = ("A", "B", "C", "E") if nonresident else ("A", "B", "C")
    cells = _column_cells(income, INCOME_LINES, columns, name)
    show = columns if not nonresident else ("A", "B", "C", "D", "E")
    l, value = {}, {}
    for k in INCOME_LINES:
        for c in columns:
            label = f"line {k.lstrip('AB')} column {c}"
            read = signed(cells[k][c]) if k in _SIGNED and c in "AE" else nonneg(name, label, cells[k][c])
            if k in LOSSES and c in ("A", "C") and read:
                raise refuse('State CA Schedules', 'n/a', f"{name} {label} is not on the form; a loss deduction goes in column B.", f"{name} {label} is not on the form; a loss deduction goes in column B.")
            value[k, c] = -read if k in _MINUS and c in "AE" else read
        if nonresident:
            value[k, "D"] = value[k, "A"] - value[k, "B"] + value[k, "C"]
            if k in LOSSES:
                value[k, "E"] = -value[k, "E"]
        for c in show:
            l[f"{k}_{c}"] = value[k, c]
    for c in show:
        add = lambda keys: sum((value[k, c] for k in keys), ZERO)
        l["A1z_" + c] = add(WAGES)
        l["B9a_" + c] = add(OTHER_INCOME)
        l["10_" + c] = l["A1z_" + c] + add(SECTION_A) + add(SECTION_B) + l["B9a_" + c] + add(LOSSES)
        l["25_" + c] = add(OTHER_ADJUSTMENTS)
        l["26_" + c] = add(ADJUSTMENTS) + l["25_" + c]
        l["27_" + c] = l["10_" + c] - l["26_" + c]
    return l


def adjustments_from(l):
    """(subtractions, additions) for the return: a negative column total becomes a positive amount on the other line."""
    require_state_package("CA")
    b, c = l["27_B"], l["27_C"]
    return max(ZERO, b) + max(ZERO, -c), max(ZERO, c) + max(ZERO, -b)


def schedule_ca_itemized(*, filing_status, federal_agi, lines=None, medical="0", medical_b="0", medical_c="0", job_expenses="0",
                         tax_preparation="0", other_expenses="0", other_adjustments="0", exempt_from_limit="0"):
    """Schedule CA itemized deductions, lines 1-29; line 29 is the California itemized amount after the high-income limit."""
    require_state_package("CA")
    name = "California Schedule CA itemized deductions"
    status(name, filing_status, STATUSES)
    n = lambda label, v: nonneg(name, "line " + label, v)
    v = _column_cells(lines, ITEMIZED_GRID, "ABC", name)
    agi = signed(federal_agi)
    l = {f"{k}_{c}": n(f"{k} column {c}", v[k][c]) for k in ITEMIZED_GRID for c in "ABC"}
    l["1"], l["2"] = n("1", medical), agi
    l["3"] = whole(max(ZERO, agi) * Decimal("0.075"))
    l["4_A"], l["4_B"], l["4_C"] = max(ZERO, l["1"] - l["3"]), n("4 column B", medical_b), n("4 column C", medical_c)
    l["5d_A"] = l["5a_A"] + l["5b_A"] + l["5c_A"]
    l["5e_A"] = min(l["5d_A"], Decimal(20000 if filing_status == "mfs" else 40000))
    l["5e_B"], l["5e_C"] = l["5a_B"], l["5d_A"] - l["5e_A"]
    if l["5b_B"] or l["5b_C"] or l["5c_B"] or l["5c_C"] or l["5a_C"]:
        raise refuse('State CA Schedules', '5a', f"{name} lines 5a-5c take a column B amount on line 5a only.", f"{name} lines 5a-5c take a column B amount on line 5a only.")
    if l["5a_B"] > l["5a_A"]:
        raise refuse('State CA Schedules', '5a', f"{name} line 5a column B cannot exceed column A.", f"{name} line 5a column B cannot exceed column A.")
    for c in "ABC":
        l["7_" + c] = l["5e_" + c] + l["6_" + c]
        l["8e_" + c] = l["8a_" + c] + l["8b_" + c] + l["8c_" + c]
        l["10_" + c] = l["8e_" + c] + l["9_" + c]
        l["14_" + c] = l["11_" + c] + l["12_" + c] + l["13_" + c]
        l["17_" + c] = sum((l[k + "_" + c] for k in ("4", "7", "10", "14", "15", "16")), ZERO)
    l["18"] = l["17_A"] - l["17_B"] + l["17_C"]
    l["19"], l["20"], l["21"] = n("19", job_expenses), n("20", tax_preparation), n("21", other_expenses)
    l["22"], l["23"] = l["19"] + l["20"] + l["21"], agi
    l["24"] = whole(max(ZERO, agi) * Decimal("0.02"))
    l["25"] = max(ZERO, l["22"] - l["24"])
    l["26"], l["27"] = l["18"] + l["25"], signed(other_adjustments)
    l["28"] = l["26"] + l["27"]
    over = agi - {"mfj": 504411, "widowed": 504411, "hoh": 378310}.get(filing_status, 252203)
    subject = l["28"] - n("29 worksheet line 2", exempt_from_limit)
    l["limit"] = min(whole(subject * Decimal("0.80")), whole(over * Decimal("0.06"))) if over > 0 and subject > 0 else ZERO
    l["29"] = max(ZERO, l["28"] - l["limit"])
    return l


_CARE_STEPS = tuple(range(15000, 44000, 2000))


def care_credit_3506(*, filing_status, federal_agi, qualifying_persons, expenses, earned_income, spouse_earned_income=None,
                     benefits="0", benefits_carried_in="0", benefits_forfeited="0", benefits_from_own_business="0",
                     expenses_incurred=None, form_2441_line_31=None, prior_year_credit="0"):
    """FTB 3506 lines 3-12, and Part IV lines 13-33 when dependent care benefits were received."""
    require_state_package("CA")
    name = "California FTB 3506"
    status(name, filing_status, STATUSES)
    if filing_status == "mfs":
        raise refuse('State CA Schedules', 'n/a', f"{name} married filing separately needs the separated-spouse tests; not supported.", f"{name} married filing separately needs the separated-spouse tests; not supported.")
    n = lambda label, v: nonneg(name, "line " + label, v)
    people = count(name, "number of qualifying persons", qualifying_persons)
    if not people:
        raise refuse('State CA Schedules', 'n/a', f"{name} needs at least one qualifying person.", f"{name} needs at least one qualifying person.")
    joint = filing_status == "mfj"
    if joint and spouse_earned_income is None:
        raise refuse('State CA Schedules', '5', f"{name} line 5 needs the spouse's earned income on a joint return.", f"{name} line 5 needs the spouse's earned income on a joint return.")
    agi, cap = max(ZERO, signed(federal_agi)), Decimal(3000 if people == 1 else 6000)
    l = {"4": n("4", earned_income), "31": n("31", expenses)}
    l["5"] = n("5", spouse_earned_income) if joint else l["4"]
    l["13"], l["14"], l["15"] = n("13", benefits), n("14", benefits_carried_in), n("15", benefits_forfeited)
    if l["13"] or l["14"]:
        if form_2441_line_31 is None or expenses_incurred is None:
            raise refuse('State CA Schedules', '17', f"{name} Part IV needs the expenses incurred (line 17) and federal Form 2441 line 31.", f"{name} Part IV needs the expenses incurred (line 17) and federal Form 2441 line 31.")
        l["16"] = max(ZERO, l["13"] + l["14"] - l["15"])
        l["17"] = n("17", expenses_incurred)
        l["18"], l["19"], l["20"] = min(l["16"], l["17"]), l["4"], l["5"]
        l["21"], l["22"] = min(l["18"], l["19"], l["20"]), Decimal(5000)
        l["23"] = n("23", benefits_from_own_business)
        l["24"] = l["16"] - l["23"]
        l["25"] = min(l["21"], l["22"], l["23"])
        l["26"] = max(ZERO, min(l["21"], l["22"]) - l["25"])
        l["27"] = max(ZERO, l["24"] - l["26"])
        l["28"], l["29"] = cap, l["25"] + l["26"]
        l["30"] = max(ZERO, l["28"] - l["29"])
        l["32"] = n("32", form_2441_line_31)
        l["33"] = min(l["30"], l["31"], l["32"])
        l["3"] = l["33"]
    else:
        l["3"] = min(l["31"], cap)
    l["6"] = min(l["3"], l["4"], l["5"])
    l["7"] = Decimal(35 - sum(agi > step for step in _CARE_STEPS)) / 100
    l["8"] = whole(l["6"] * l["7"])
    l["9"] = Decimal("0.50") if agi <= 40000 else Decimal("0.43") if agi <= 70000 else Decimal("0.34") if agi <= 100000 else ZERO
    l["10"], l["11"] = whole(l["8"] * l["9"]), n("11", prior_year_credit)
    if l["9"] == 0 and l["11"]:
        raise refuse('State CA Schedules', 'n/a', f"{name} no credit is allowed with federal AGI over $100,000.", f"{name} no credit is allowed with federal AGI over $100,000.")
    l["12"] = l["10"] + l["11"]
    return l


def eitc_table(income, children):
    require_state_package("CA")
    row = (int(income) - 1) // 50
    return Decimal(EITC_ROWS[row][min(children, 3)]) if 0 <= row < len(EITC_ROWS) else ZERO


def _phase_out(credit, earned, each):
    over = max(ZERO, earned - 27425)
    if not over:
        return over, ZERO, ZERO, credit
    hundreds = (over / 100).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    cut = (hundreds * each).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    left = credit - cut
    return over, hundreds, cut, ZERO if left <= 0 else max(Decimal(1), whole(left))


def eitc_3514(*, filing_status, federal_agi, investment_income="0", wages="0", ihss_payments="0", other_excluded_pay="0",
              combat_pay="0", business_income="0", qualifying_children=0, child_under_6=False, foster_youth=0,
              identification_valid=False, meets_age_and_residency=False, separated_spouse_rule=False, total_wages=None,
              net_loss_over_limit=False, percent_line_38=None):
    """FTB 3514 lines 4-41. `percent_line_38` is Form 540NR line 38 for a part-year resident."""
    require_state_package("CA")
    name = "California FTB 3514"
    status(name, filing_status, STATUSES)
    if not identification_valid or not meets_age_and_residency:
        raise refuse('State CA Schedules', 'n/a', f"{name} confirm the SSN or ITIN rules and the age and residency rules (instructions, Steps 1 to 4).", f"{name} confirm the SSN or ITIN rules and the age and residency rules (instructions, Steps 1 to 4).")
    if filing_status == "mfs" and not separated_spouse_rule:
        raise refuse('State CA Schedules', 'n/a', f"{name} a separate return gets the credit only under the separated-spouse rule; confirm it.", f"{name} a separate return gets the credit only under the separated-spouse rule; confirm it.")
    n = lambda label, v: nonneg(name, "line " + label, v)
    kids = count(name, "number of qualifying children", qualifying_children)
    youths = count(name, "line 31", foster_youth, 2 if filing_status == "mfj" else 1)
    if child_under_6 and not kids:
        raise refuse('State CA Schedules', 'n/a', f"{name} the young child credit needs a qualifying child.", f"{name} the young child credit needs a qualifying child.")
    agi = signed(federal_agi)
    l = {"4": n("4", investment_income), "13": n("13", wages), "14": n("14", ihss_payments), "15": n("15", other_excluded_pay),
         "17": n("17", combat_pay), "18": signed(business_income)}
    l["16"] = l["13"] - l["14"] - l["15"]
    if l["16"] < 0:
        raise refuse('State CA Schedules', '14', f"{name} lines 14 and 15 cannot exceed line 13.", f"{name} lines 14 and 15 cannot exceed line 13.")
    l["19"] = l["16"] + l["17"] + l["18"]
    if l["4"] > 4814:
        raise refuse('State CA Schedules', 'n/a', f"{name} no credit is allowed with investment income over $4,814.", f"{name} no credit is allowed with investment income over $4,814.")
    allowed = agi < 32901 and l["19"] < 32901
    l["20"] = ZERO
    if allowed and l["19"] > 0:
        l["20"] = eitc_table(l["19"], kids)
        if agi != l["19"] and agi >= (4661, 6998, 9823)[min(kids, 2)]:
            l["20"] = min(l["20"], eitc_table(agi, kids))
    l["28"] = l["39"] = ZERO
    if child_under_6 and allowed and (l["20"] > 0 or l["19"] <= 0):
        fits = True
        if l["19"] <= 0:
            if total_wages is None:
                raise refuse('State CA Schedules', '23a', f"{name} line 23a total wages are needed when earned income is zero or less.", f"{name} line 23a total wages are needed when earned income is zero or less.")
            l["23a"] = n("23a", total_wages)
            fits = l["23a"] <= 35640 and not net_loss_over_limit
        if fits:
            l["23"], l["24"] = l["19"], Decimal(1189)
            l["25"], l["26"], l["27"], l["28"] = _phase_out(l["24"], l["23"], Decimal("21.71"))
    if youths and l["20"] > 0:
        l["34"], l["35"] = l["19"], Decimal(1189 * youths)
        l["36"], l["37"], l["38"], l["39"] = _phase_out(l["35"], l["34"], Decimal("21.71") * youths)
    if percent_line_38 is not None:
        share = Decimal(str(percent_line_38))
        l["21"] = l["29"] = l["40"] = share
        l["22"], l["30"], l["41"] = whole(l["20"] * share), whole(l["28"] * share), whole(l["39"] * share)
    return l


_AMT = {"single": (92749, 347808), "hoh": (92749, 347808), "mfj": (123667, 463745), "widowed": (123667, 463745),
        "mfs": (61830, 231868)}
AMT_BOXES = ("2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "16", "17", "20")
_AMT_NAMES = {"2": "medical (smaller of Schedule A line 4 or 2.5% of AGI)", "3": "property taxes", "4": "certain home mortgage interest",
              "5": "miscellaneous itemized deductions", "6": "refund of property taxes", "7": "investment interest", "8": "depreciation",
              "9": "adjusted gain or loss", "10": "stock options", "11": "passive activities", "12": "estates and trusts",
              "13": "other adjustments a-l", "16": "NOL deduction from Schedule CA", "17": "AMTI exclusion", "20": "AMT NOL deduction"}
SCHEDULE_P = record(*((f"line{k}", f"Line {k}: {_AMT_NAMES[k]}") for k in AMT_BOXES),
                    ("child_under_24", "The certain-children-under-24 rule applies", "bool"))


def schedule_p(*, filing_status, itemized_used, deduction_line_18, taxable_before_floor, itemized_limit, regular_tax_line_31,
               child_under_24=False, **boxes):
    """Schedule P (540) lines 1-26. Lines 2-13, 16, 17 and 20 are entered as `line2` ... `line20`."""
    require_state_package("CA")
    name = "California Schedule P (540)"
    status(name, filing_status, STATUSES)
    if child_under_24:
        raise refuse('State CA Schedules', 'n/a', f"{name} the exemption limit for certain children under age 24 is not supported.", f"{name} the exemption limit for certain children under age 24 is not supported.")
    unknown = sorted(set(boxes) - {"line" + k for k in AMT_BOXES})
    if unknown:
        raise refuse('State CA Schedules', 'n/a', f"{name} has no entry {unknown[0]}.", f"{name} has no entry {unknown[0]}.")
    l = {k: signed(boxes.get("line" + k, "0")) for k in AMT_BOXES}
    for k in ("2", "3", "5", "6", "16", "17", "20"):
        if l[k] < 0:
            raise refuse('State CA Schedules', 'see message', f"{name} line {k} is entered as a positive amount.", f"{name} line {k} is entered as a positive amount.")
    if not itemized_used and (l["2"] or l["3"] or l["4"] or l["5"]):
        raise refuse('State CA Schedules', '2', f"{name} lines 2-5 are for a return that itemizes.", f"{name} lines 2-5 are for a return that itemizes.")
    l["1"] = ZERO if itemized_used else signed(str(deduction_line_18))
    l["14"] = sum((l[k] for k in ("1", "2", "3", "4", "5", "7", "8", "9", "10", "11", "12", "13")), ZERO) - l["6"]
    l["15"] = signed(str(taxable_before_floor))
    l["18"] = signed(str(itemized_limit)) if itemized_used else ZERO
    l["19"] = l["14"] + l["15"] + l["16"] - l["17"] - l["18"]
    if l["20"] > max(ZERO, whole(l["19"] * Decimal("0.90"))):
        raise refuse('State CA Schedules', '20', f"{name} line 20 cannot exceed 90% of line 19.", f"{name} line 20 cannot exceed 90% of line 19.")
    l["21"] = l["19"] - l["20"]
    if filing_status == "mfs" and l["21"] > 479188:
        l["21"] += min(whole((l["21"] - 479188) * Decimal("0.25")), Decimal(61830))
    top, threshold = _AMT[filing_status]
    l["22"] = max(ZERO, top - whole(max(ZERO, l["21"] - threshold) * Decimal("0.25")))
    l["23"] = max(ZERO, l["21"] - l["22"])
    l["24"] = whole(l["23"] * Decimal("0.07"))
    l["25"] = signed(str(regular_tax_line_31))
    l["26"] = max(ZERO, l["24"] - l["25"])
    return l


def _entry_tables(nonresident=False):
    """The boxes of these schedules on the Form 540 and 540NR screens."""
    drop = ("filing_status", "federal_agi")
    out = {"income_schedule": NONRESIDENT_INCOME if nonresident else RESIDENT_INCOME, "itemized_schedule": ITEMIZED,
           "care_inputs": call(__name__, "care_credit_3506", drop),
           "eitc_inputs": call(__name__, "eitc_3514", (*drop, "percent_line_38"))}
    if not nonresident:
        out["amt_inputs"] = SCHEDULE_P
    return out


TABLES, NR_TABLES = _entry_tables(), _entry_tables(True)
CAPTIONS = {"income_schedule": "Schedule CA: income and adjustments (computes lines 14 and 16)",
            "itemized_schedule": "Schedule CA: itemized deductions (computes line 18)",
            "care_inputs": "FTB 3506: child and dependent care credit", "eitc_inputs": "FTB 3514: earned income, young child and foster youth credits",
            "amt_inputs": "Schedule P: alternative minimum tax"}


def not_both(form, line, typed, computed):
    require_state_package("CA")
    if computed is not None and signed(str(typed)):
        raise refuse('State CA Schedules', 'see message', f"{form} line {line} is computed from its schedule; clear the typed amount.", f"{form} line {line} is computed from its schedule; clear the typed amount.")


def attach(form, l, *, filing_status, federal_agi, income_schedule, itemized_schedule, typed, nonresident=False):
    """Run Schedule CA for a return: sets result["schedule_ca"] and returns (subtractions, additions, itemized)."""
    require_state_package("CA")
    subtractions, additions, itemized = typed
    page = {}
    if income_schedule is not None:
        not_both(form, "14", subtractions, income_schedule)
        not_both(form, "16", additions, income_schedule)
        page = schedule_ca_income(income=income_schedule, nonresident=nonresident)
        if page["27_A"] != signed(federal_agi):
            raise refuse('State CA Schedules', '27', f"{form} Schedule CA line 27 column A is {page['27_A']}, not the federal AGI {signed(federal_agi)}.", f"{form} Schedule CA line 27 column A is {page['27_A']}, not the federal AGI {signed(federal_agi)}.")
        subtractions, additions = (str(v) for v in adjustments_from(page))
    if itemized_schedule is not None:
        not_both(form, "18", itemized, itemized_schedule)
        block = schedule_ca_itemized(filing_status=filing_status, federal_agi=federal_agi, **itemized_schedule)
        page.update({"D" + k: v for k, v in block.items()})
        itemized = str(block["29"])
    if page:
        l["schedule_ca"] = page
    return subtractions, additions, itemized
