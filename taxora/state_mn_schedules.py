"""Minnesota 2025 schedules behind Form M1: M1M, M1MB, M1SA, M1NR, M1C, M1REF, M1CWFC, M1RENT, M1CD, M1MA, M1CR, M1LTI, M1W.

Sources (pinned in data/mn-2025-sources-sha256.json): the 2025 schedules with their instructions and m1-inst-25.pdf. Whole dollars.
  M1M 12: all taxable Social Security below $84,490 ($108,320 joint, $54,160 separate), else the larger of the alternative and
  simplified methods of its worksheet. M1M 11 = half of contributions above $500 when not itemizing.
  M1SA 26: 3% / 10% phase-out on everything but medical, investment interest and casualty, at most 80%.
  M1NR 30 = line 28 / line 29, five places, at most 1; zero below $14,950 of Minnesota gross income. Below $14,950 line 28 is 0;
  line 29 is line 15A less line 27A (line 15A when lines 16-26 are skipped), the amount credit worksheets use.
  M1CWFC: 4% of up to $9,480 earned + $1,000/$2,270/$2,710 + $1,750 per child, less 12% (9% without a child under 18) of the
  larger of AGI and earned income above $31,950 ($37,910 joint).
  M1RENT 13 and the M1MA table: worked by the formula that gives every printed table cell (all 2,670 and 690 checked 2026-12-23): the middle of
  the income and rent row. M1CD: 35% to 20% of up to $3,000/$6,000, less 5% of AGI above $64,150 from $600/$1,200.
Entered: other additions, subtractions and credits of M1M, M1MB, M1C and M1REF (M1NC, M1HOME, M1529, M1R, M1QPEN, M1ED, M1SLC,
M1PSC, M1CMD, M1MTC and certificates).
Refused: a credit whose income limit or filing status is not met, Wisconsin on Schedule M1CR (Schedule M1RCR), unknown lines.
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, nonneg, signed, whole
from taxora.entry_state_tables import grid, record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

MINIMUM = Decimal(14950)
SINGLE = (32570, 106990, 198630)
M1M_LINES = {
    "1": "other states' municipal bond interest", "2": "dividends from other states' bond funds", "3": "expenses of income not taxed here",
    "4": "capital gain of a lump-sum distribution", "5": "Schedule M1HOME addition", "6": "education savings used for K-12 tuition",
    "9": "Schedule M1NC addition", "13": "K-12 education expenses", "14": "U.S. bond interest", "15": "education savings contributions (M1529)",
    "16": "65 or older or disabled (M1R)", "17": "Railroad Retirement benefits", "18": "Michigan or North Dakota resident, refund only",
    "19": "reservation income", "20": "active-duty pay of a resident", "21": "National Guard and reserve pay",
    "22": "active-duty pay of a nonresident", "23": "organ donor", "24": "volunteer mileage", "25": "military pension",
    "26": "AmeriCorps education award", "27": "first-time homebuyer account interest", "28": "education loan discharge",
    "29": "public pension (M1QPEN)", "30": "harassment or abuse damages", "31": "long-term services workforce grants",
    "32": "nursing facility workforce grants", "33": "2021 one-time refund", "34": "coerced debt", "35": "consumer enforcement compensation",
    "36": "foreign service pension", "37": "SEIU stipend", "39": "Schedule M1NC subtraction"}
M1MB_LINES = {
    "1": "bonus depreciation addition (80%)", "2": "state income taxes passed through", "3": "foreign-derived intangible income deduction",
    "4": "suspended loss from bonus depreciation", "5": "2009 loss carryover adjustment", "6": "installment sales (M1AR)",
    "10": "bonus depreciation subtraction", "12": "gain from sale of farm property", "13": "2009 loss carryover adjustment",
    "14": "railroad maintenance expenses", "15": "prior-year sale of a partnership or S corporation", "16": "section 280E cannabis or hemp expenses",
    "17": "deferred foreign income", "18": "delayed business interest", "19": "delayed net operating loss", "21": "Employee Retention Credit"}
M1SA_LINES = {
    "1": "medical and dental expenses", "5": "real estate taxes", "6": "personal property taxes", "9": "other taxes",
    "11": "mortgage interest on Form 1098", "12": "mortgage interest not on Form 1098", "13": "investment interest",
    "15": "cash contributions", "16": "other contributions", "17": "contribution carryover", "19": "casualty or theft loss (M1CAT)",
    "20": "unreimbursed employee expenses (M1UE)", "24": "other miscellaneous deductions"}
M1NR_LINES = {
    "1": "wages", "2": "interest and dividends", "3": "business income or loss", "4": "capital gain or loss", "5": "IRA, pensions, annuities",
    "6": "rents, partnerships, S corporations, trusts", "7": "farm income or loss", "8": "other income", "9": "other states' bond income",
    "10": "bonus depreciation addition", "11": "pass-through entity tax addition", "12": "suspended loss", "13": "other adjustments",
    "14": "Schedule M1NC adjustments", "16": "educator, business and moving expenses", "17": "SEP, SIMPLE, IRA deductions",
    "18": "health savings account", "19": "half of self-employment tax and health insurance", "20": "alimony and student loan interest",
    "21": "early withdrawal penalty", "22": "other Schedule M1MB subtractions", "24": "bonus depreciation subtraction",
    "25": "U.S. bond interest and nonresident military pay (column A only)"}
M1C_LINES = {
    "3": "Wisconsin part (Schedule M1RCR)", "5": "employer transit pass", "6": "SEED capital investment", "7": "education savings contribution (M1529)", "8": "teacher master's degree (M1CMD)",
    "9": "student loan (M1SLC)", "10": "beginning farmer management", "11": "film production", "12": "agricultural asset owners",
    "13": "manufactured home park sales", "14": "short line railroad", "15": "state housing", "16d": "research activities used",
    "16e": "research credit not used", "16f": "research credit carried over", "17": "carryover credits", "18": "alternative minimum tax credit (M1MTC)"}
M1REF_LINES = {
    "3": "K-12 education (M1ED)", "3a": "K-12 qualifying children", "5": "parents of stillborn children (M1PSC)", "6": "Wisconsin taxes (M1RCR)",
    "7": "historic structure rehabilitation", "8": "enterprise zone", "9": "angel investment", "10": "pass-through entity tax",
    "11": "claim of right", "12": "sustainable aviation fuel", "13": "research activities, refundable"}


def _table(names, *boxes):
    return grid(tuple((k, f"Line {k}: {v}") for k, v in names.items()), *(boxes or (("amount", "Amount"),)))


M1M, M1MB, M1SA, M1C, M1REF = (_table(x) for x in (M1M_LINES, M1MB_LINES, M1SA_LINES, M1C_LINES, M1REF_LINES))
M1NR = _table(M1NR_LINES, ("a", "A: total"), ("b", "B: Minnesota part"))
SOCIAL_SECURITY = record(("taxable", "Taxable benefits (Form 1040 line 6b)"), ("benefits", "All benefits (line 6a)"),
                         ("total_income", "Total income (line 9)"), ("exempt_interest", "Tax-exempt interest (line 2a)"),
                         ("adjustments", "Adjustments (Schedule 1 line 26)"), ("student_loan_interest", "Student loan interest (Schedule 1 line 21)"),
                         ("tier1", "Tier 1 railroad benefits on Schedule M1M line 17"))
CHILD_CREDITS = record(("earned_income", "Line 2: earned income"), ("older_children", "Line 5: qualifying older children", "count"),
                       ("children", "Line 7: qualifying children under 18", "count"), ("advance_received", "Line A: advance payments received for 2025"),
                       ("prior_base", "Line B: minimum credit base from 2024"), ("prior_children", "Line C: 2024 qualifying children", "count"),
                       ("elect_advance", "Ask for advance payments of the 2026 credit", "bool"),
                       ("children_under_17", "Line 29: qualifying children under 17", "count"),
                       ("separate_exception", "Married filing separately: exception met", "bool"))
RENT = record(("rent", "Line 11: rent from line 3 of all CRPs"), ("spouse_agi", "Line 2: separate filer's spouse's AGI while together"),
              ("nonresident_income", "Line 4: income while a nonresident"), ("over_65_or_disabled", "Line 6: 65 or older or disabled", "bool"),
              ("seiu_stipend", "Line 8: SEIU stipend"), ("medical_assistance_rent", "Line 14: total of CRP line A"))
CHILD_CARE = record(("persons", "Qualifying persons", "count"), ("expenses", "Qualifying expenses, all persons"),
                    ("earned_income", "Line 2: your earned income"), ("spouse_earned_income", "Line 3: spouse's earned income"),
                    ("prior_year_credit", "Line 7: credit for 2024 expenses paid in 2025"), ("minnesota_earned_income", "Line 11: part of lines 2 and 3 taxed here"),
                    ("benefits", "Line 14: dependent care benefits"), ("benefits_from_2024", "Line 15: benefits carried from 2024"),
                    ("benefits_forfeited", "Line 16: forfeited or carried to 2026"), ("incurred", "Line 18: expenses incurred in 2025"),
                    ("business_benefits", "Line 24: benefits from your business"), ("separate_exception", "Married filing separately: exception met", "bool"))
MARRIAGE = _table({"1": "wages", "2": "self-employment income less half of its tax", "3": "taxable pensions", "4": "taxable Social Security"},
                  ("a", "A: you"), ("b", "B: spouse"))
OTHER_STATES = rows(("state", "State or province"), ("income", "Line 1: income taxed there while a resident here"),
                    ("tax", "Line 6: that state's tax"), ("state_income", "Line 8: all income that state taxed (part-year)"), limit=3)
LONG_TERM_CARE = grid((("a", "You"), ("b", "Spouse")), ("premiums", "Line 1: premiums"), ("itemized", "Line 2: part on Schedule M1SA line 1"))
_withheld = lambda who: rows(("payer", who), ("income", "State wages or income"), ("tax", "Minnesota tax withheld"), limit=5)
W2S, FORMS_1099, ENTITIES = _withheld("Employer"), _withheld("Payer"), _withheld("Partnership, S corporation or trust")


def _lines(name, amounts, known, may_be_negative=()):
    unknown = sorted(set(amounts or {}) - set(known))
    if unknown:
        raise refuse('State MN Schedules', 'see message', f"{name} has no entry line {unknown[0]}.", f"{name} has no entry line {unknown[0]}.")
    get = lambda k: (amounts or {}).get(k, {}).get("amount", "0") or "0"
    return {k: signed(get(k)) if k in may_be_negative else nonneg(name, "line " + k, get(k)) for k in known}


def five_places(top, bottom):
    require_state_package("MN")
    if top <= 0:
        return ZERO
    if bottom <= 0:
        return Decimal(1)
    return min(Decimal(1), (top / bottom).quantize(Decimal("0.00001"), ROUND_HALF_UP))


def rate_tax(income, brackets=SINGLE):
    """The rate schedule, not rounded."""
    require_state_package("MN")
    a, b, c = brackets
    t = max(ZERO, income)
    out = min(t, Decimal(a)) * Decimal("0.0535") + min(max(ZERO, t - a), Decimal(b - a)) * Decimal("0.068")
    return out + min(max(ZERO, t - b), Decimal(c - b)) * Decimal("0.0785") + max(ZERO, t - c) * Decimal("0.0985")


def social_security_subtraction(*, filing_status, federal_agi, taxable="0", benefits="0", total_income="0", exempt_interest="0",
                                adjustments="0", student_loan_interest="0", tier1="0"):
    """Schedule M1M line 12."""
    require_state_package("MN")
    n = lambda k, v: nonneg("Minnesota Schedule M1M line 12", k, v)
    kind = {"mfj": 0, "widowed": 0, "mfs": 2}.get(filing_status, 1)
    limit, threshold, most = ((108320, 88630, 5840), (84490, 69250, 4560), (54160, 44315, 2920))[kind]
    paid, rail = n("taxable benefits", taxable), n("tier 1 benefits", tier1)
    if n("benefits", benefits) and paid > n("benefits", benefits):
        raise refuse('State MN Schedules', '12', "Minnesota Schedule M1M line 12: taxable benefits are more than all benefits.", "Minnesota Schedule M1M line 12: taxable benefits are more than all benefits.")
    over = signed(federal_agi) - limit
    if over <= 0:
        return max(ZERO, paid - rail)
    if not n("benefits", benefits):
        raise refuse('State MN Schedules', '12', "Minnesota Schedule M1M line 12 above the income limit needs the whole worksheet (all benefits and total income).", "Minnesota Schedule M1M line 12 above the income limit needs the whole worksheet (all benefits and total income).")
    steps = min(Decimal(10), (over / (2000 if kind == 2 else 4000)).to_integral_value(ROUND_CEILING))
    simplified = max(ZERO, paid - whole(paid * steps / 10) - rail)
    income = signed(total_income) - paid + whole(n("benefits", benefits) / 2) + n("tax-exempt interest", exempt_interest)
    income = max(ZERO, income - max(ZERO, n("adjustments", adjustments) - n("student loan interest", student_loan_interest)))
    alternative = min(max(ZERO, most - whole(max(ZERO, income - threshold) / 5)), max(ZERO, paid - rail))
    return max(simplified, alternative)


def schedule_m1m(amounts=None, *, charitable="0", itemized=False, social_security=None, filing_status="single", federal_agi="0"):
    require_state_package("MN")
    l = _lines("Minnesota Schedule M1M", amounts, M1M_LINES)
    if l["9"] and l["39"]:
        raise refuse('State MN Schedules', '9', "Minnesota Schedule M1M takes line 9 or line 39 from Schedule M1NC, not both.", "Minnesota Schedule M1M takes line 9 or line 39 from Schedule M1NC, not both.")
    if l["22"] and l["20"]:
        raise refuse('State MN Schedules', '20', "Minnesota Schedule M1M: active-duty pay goes on line 20 or 22, not both.", "Minnesota Schedule M1M: active-duty pay goes on line 20 or 22, not both.")
    gifts = nonneg("Minnesota Schedule M1M", "charitable contributions", charitable)
    if gifts and itemized:
        raise refuse('State MN Schedules', '11', "Minnesota Schedule M1M line 11 is not allowed with Schedule M1SA.", "Minnesota Schedule M1M line 11 is not allowed with Schedule M1SA.")
    l["10"] = sum((l[str(k)] for k in (1, 2, 3, 4, 5, 6, 9)), ZERO)
    l["11"] = whole(max(ZERO, gifts - 500) / 2)
    l["12"] = ZERO if not social_security else social_security_subtraction(filing_status=filing_status, federal_agi=federal_agi,
                                                                          **{"tier1": "0", **social_security})
    l["40"] = sum((l[str(k)] for k in range(11, 40) if str(k) in l), ZERO)
    return l


def schedule_m1mb(amounts):
    require_state_package("MN")
    l = _lines("Minnesota Schedule M1MB", amounts, M1MB_LINES)
    l["9"] = sum((l[str(k)] for k in range(1, 7)), ZERO)
    l["22"] = sum((l[str(k)] for k in range(10, 22) if str(k) in l), ZERO)
    return l


def schedule_m1sa(amounts, *, filing_status, federal_agi):
    require_state_package("MN")
    l = _lines("Minnesota Schedule M1SA", amounts, M1SA_LINES)
    agi, half = signed(federal_agi), filing_status == "mfs"
    l["2"] = l["21"] = max(ZERO, agi)
    l["3"], l["22"] = whole(l["2"] * Decimal("0.10")), whole(l["21"] * Decimal("0.02"))
    l["4"], l["7"] = max(ZERO, l["1"] - l["3"]), l["5"] + l["6"]
    l["8"] = min(l["7"], Decimal(5000 if half else 10000))
    l["10"], l["14"] = l["8"] + l["9"], l["11"] + l["12"] + l["13"]
    l["18"], l["23"] = l["15"] + l["16"] + l["17"], max(ZERO, l["20"] - l["22"])
    l["25"] = l["4"] + l["10"] + l["14"] + l["18"] + l["19"] + l["23"] + l["24"]
    start, second = (119475, 165150) if half else (238950, 330300)
    limited, l["26"] = max(ZERO, l["25"] - l["4"] - l["13"] - l["19"]), ZERO
    if agi > 1083150:
        l["26"] = whole(limited * Decimal("0.80"))
    elif agi > start:
        cut = whole((min(agi, Decimal(second)) - start) * Decimal("0.03")) + whole(max(ZERO, agi - second) / 10)
        l["26"] = min(cut, whole(limited * Decimal("0.80")))
    l["27"] = l["25"] - l["26"]
    return l


def schedule_m1nr(amounts, *, minnesota_gross_income):
    """Lines as "1_A", "1_B"; lines 28-30 (31 and 32 need Form M1 line 12). "ratio_full" ignores the $14,950 minimum (credits)."""
    require_state_package("MN")
    name = "Minnesota Schedule M1NR"
    unknown = sorted(set(amounts or {}) - set(M1NR_LINES))
    if unknown:
        raise refuse('State MN Schedules', 'see message', f"{name} has no entry line {unknown[0]}.", f"{name} has no entry line {unknown[0]}.")
    l = {}
    for k in M1NR_LINES:
        for col in "ab":
            text = (amounts or {}).get(k, {}).get(col, "0") or "0"
            l[f"{k}_{col.upper()}"] = signed(text) if int(k) < 16 else nonneg(name, f"line {k}{col.upper()}", text)
    if l.pop("25_B"):
        raise refuse('State MN Schedules', '25', f"{name} line 25 is column A only; do not subtract U.S. bond interest or nonresident military pay in column B.", f"{name} line 25 is column A only; do not subtract U.S. bond interest or nonresident military pay in column B.")
    if l["20_A"] != l["20_B"]:
        raise refuse('State MN Schedules', '20', f"{name} line 20 is the same in both columns (zero for a full-year nonresident).", f"{name} line 20 is the same in both columns (zero for a full-year nonresident).")
    for col in "AB":
        l[f"15_{col}"] = sum((l[f"{k}_{col}"] for k in range(1, 15)), ZERO)
        l[f"27_{col}"] = sum((l.get(f"{k}_{col}", ZERO) for k in range(16, 26)), ZERO)
    here, total = max(ZERO, l["15_B"] - l["27_B"]), l["15_A"] - l["27_A"]
    below = nonneg(name, "Minnesota gross income", minnesota_gross_income) < MINIMUM
    l["28"] = ZERO if below else here
    l["29"] = total
    l["30"] = ZERO if below else five_places(here, total)
    l["ratio_full"] = five_places(here, total)
    return l


def credit_rent(household_income, rent_17_percent):
    """Schedule M1RENT line 13: the Renter's Credit Table, or the worksheet from $2,500."""
    require_state_package("MN")
    steps = (0, 2210, 4430, 6670, 8860, 11070, 13290, 15530, 17730, 19960, 22160, 24360, 26600, 28820, 31030, 33240, 35450, 37690, 39890,
             42110, 44320, 46540, 48760, 50970, 53180, 55400, 57620, 59840, 62060, 64260, 66480, 68720, 70920, 73140, 75350, 77570)
    table = ((0, 10, 95, 2720), (6670, 10, 90, 2720), (8860, 11, 90, 2640), (11070, 12, 90, 2580), (15530, 13, 85, 2500),
             (19960, 14, 85, 2440), (22160, 14, 80, 2380), (24360, 15, 80, 2300), (28820, 16, 80, 2240), (31030, 17, 75, 2240),
             (33240, 18, 75, 2240), (37690, 19, 70, 2240), (39890, 20, 70, 2240), (46540, 20, 65, 2240), (53180, 20, 60, 2240),
             (62060, 20, 55, 2040), (64260, 20, 55, 1830), (66480, 20, 55, 1550), (68720, 20, 50, 1360), (70920, 20, 50, 1220),
             (73140, 20, 50, 680), (75350, 20, 50, 270))
    income, rent = household_income, rent_17_percent
    if income >= steps[-1] or not rent:
        return ZERO
    _low, thousandths, percent, most = [r for r in table if r[0] <= income][-1]
    if rent < 2500:
        low = [s for s in steps if s <= income][-1]
        income = Decimal(low + steps[steps.index(low) + 1]) / 2
        rent = rent // 25 * 25 + Decimal("12.5")
        return whole(max(ZERO, min(Decimal(most), (rent - income * thousandths / 1000) * percent / 100)))
    return min(Decimal(most), whole(max(ZERO, rent - whole(income * thousandths / 1000)) * percent / 100))


def schedule_m1rent(*, federal_agi, filing_status, dependents, part_year=False, rent="0", spouse_agi="0", nonresident_income="0",
                    over_65_or_disabled=False, seiu_stipend="0", medical_assistance_rent="0"):
    require_state_package("MN")
    n = lambda k, v: nonneg("Minnesota Schedule M1RENT", "line " + k, v)
    l = {"1": signed(federal_agi), "2": n("2", spouse_agi), "4": n("4", nonresident_income), "6": Decimal(5200 if over_65_or_disabled else 0),
         "7": Decimal((0, 7280, 14040, 20280, 26000, 31200)[min(5, dependents)]), "8": n("8", seiu_stipend), "11": n("11", rent)}
    if l["2"] and filing_status != "mfs":
        raise refuse('State MN Schedules', '2', "Minnesota Schedule M1RENT line 2 is only for married filing separately.", "Minnesota Schedule M1RENT line 2 is only for married filing separately.")
    if l["4"] and not part_year:
        raise refuse('State MN Schedules', '4', "Minnesota Schedule M1RENT line 4 is only for part-year residents.", "Minnesota Schedule M1RENT line 4 is only for part-year residents.")
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    l["9"] = l["6"] + l["7"] + l["8"]
    l["10"] = max(ZERO, l["5"] - l["9"])
    l["12"] = whole(l["11"] * Decimal("0.17"))
    l["13"] = credit = credit_rent(l["10"], l["12"])
    if n("14", medical_assistance_rent):
        l["14"] = n("14", medical_assistance_rent)
        l["15"] = l["5"] + l["14"]
        l["16"] = five_places(l["5"], l["15"])
        l["17"] = credit = whole(l["13"] * l["16"])
    return l, credit


def schedule_m1cwfc(*, federal_agi, filing_status, earned_income="0", older_children=0, children=0, advance_received="0", prior_base="0",
                    prior_children=0, elect_advance=False, children_under_17=None, separate_exception=False, part_year_ratio=None):
    """(lines, credit for M1REF line 2, repayment for M1 line 14b)."""
    require_state_package("MN")
    name = "Minnesota Schedule M1CWFC"
    if filing_status == "mfs" and not separate_exception:
        raise refuse('State MN Schedules', 'n/a', f"{name} is not allowed for married filing separately without the exception.", f"{name} is not allowed for married filing separately without the exception.")
    older, kids = count(name, "older children", older_children, 20), count(name, "qualifying children", children, 20)
    l = {"1": signed(federal_agi), "2": nonneg(name, "line 2", earned_income), "7": Decimal(kids)}
    l["3"] = min(l["2"], Decimal(9480))
    l["4"], l["5"] = whole(l["3"] * Decimal("0.04")), Decimal((0, 1000, 2270, 2710)[min(3, older)])
    l["6"], l["8"] = l["4"] + l["5"], l["7"] * 1750
    l["9"], l["10"] = l["6"] + l["8"], max(l["1"], l["2"])
    l["11"] = Decimal(37910 if filing_status == "mfj" else 31950)
    l["12"] = l["14"] = ZERO
    if l["10"] >= l["11"]:
        l["12"] = l["10"] - l["11"]
        l["13"] = Decimal("0.09" if l["5"] and not l["8"] else "0.12")
        l["14"] = whole(l["12"] * l["13"])
    l["15"] = credit = max(ZERO, l["9"] - l["14"])
    if part_year_ratio is not None:
        l["16_ratio"], l["16"] = part_year_ratio, whole(l["15"] * part_year_ratio)
        credit = l["16"]
    received, repay = nonneg(name, "line A", advance_received), ZERO
    if received or elect_advance:
        l["17"] = five_places(l["8"], l["9"])
        l["18"] = whole(credit * l["17"])
    before = credit
    if received:
        l["a"], l["b"], l["c"] = received, nonneg(name, "line B", prior_base), Decimal(count(name, "line C", prior_children, 20))
        if not l["c"]:
            raise refuse('State MN Schedules', 'n/a', f"{name} line C is needed with advance payments (see the Summary Letter).", f"{name} line C is needed with advance payments (see the Summary Letter).")
        l["19"], l["20"] = before - l["18"], l["b"] if before else ZERO
        l["21"] = five_places(l["7"], l["c"])
        l["22"] = whole(l["20"] * l["21"])
        l["23"] = max(l["18"], l["22"]) if l["20"] else ZERO
        l["24"], l["25"] = l["19"] + l["23"], received
        credit = l["26"] = max(ZERO, l["24"] - received)
        repay = l["27"] = max(ZERO, received - l["24"])
    if elect_advance:
        young = kids if children_under_17 is None else count(name, "line 29 children", children_under_17, kids)
        if not l["18"] or not young:
            raise refuse('State MN Schedules', 'n/a', f"{name}: advance payments need a 2025 child tax credit and a child under 17.", f"{name}: advance payments need a 2025 child tax credit and a child under 17.")
        l["28"] = whole(l["18"] / 2)
        l["29"] = five_places(Decimal(young), l["7"])
        l["29_children"] = Decimal(young)
        l["30"] = whole(l["28"] * l["29"])
        l["31"] = whole(l["30"] / 3)
    return l, credit, repay


def schedule_m1cd(*, federal_agi, filing_status, persons=1, expenses="0", earned_income="0", spouse_earned_income="0", prior_year_credit="0",
                  minnesota_earned_income="0", benefits="0", benefits_from_2024="0", benefits_forfeited="0", incurred="0",
                  business_benefits="0", separate_exception=False, part_year_or_nonresident=False):
    require_state_package("MN")
    name = "Minnesota Schedule M1CD"
    n = lambda k, v: nonneg(name, "line " + k, v)
    people, agi, joint = count(name, "qualifying persons", persons, 20), signed(federal_agi), filing_status == "mfj"
    if filing_status == "mfs" and not separate_exception:
        raise refuse('State MN Schedules', 'n/a', f"{name} is not allowed for married filing separately without the exception.", f"{name} is not allowed for married filing separately without the exception.")
    if not people:
        raise refuse('State MN Schedules', 'n/a', f"{name} needs a qualifying person.", f"{name} needs a qualifying person.")
    most = Decimal(3000 if people == 1 else 6000)
    if agi >= (76150 if people == 1 else 88150):
        raise refuse('State MN Schedules', 'n/a', f"{name}: adjusted gross income is above the limit.", f"{name}: adjusted gross income is above the limit.")
    l = {"2": n("2", earned_income), "5": agi, "1": min(most, n("1", expenses))}
    l["3"] = n("3", spouse_earned_income) if joint else l["2"]
    if n("14", benefits) or n("15", benefits_from_2024):
        l["14"], l["15"], l["16"] = n("14", benefits), n("15", benefits_from_2024), -n("16", benefits_forfeited)
        l["17"], l["18"] = l["14"] + l["15"] + l["16"], n("18", incurred)
        l["19"], l["20"], l["21"] = min(l["17"], l["18"]), l["2"], l["3"]
        l["22"], l["23"], l["24"] = min(l["19"], l["20"], l["21"]), Decimal(5000), n("24", business_benefits)
        l["25"], l["26"] = l["17"] - l["24"], min(l["22"], l["23"], l["24"])
        l["27"] = max(ZERO, min(l["22"], l["23"]) - l["26"])
        l["28"], l["29"] = most, l["26"] + l["27"]
        l["30"], l["31"] = max(ZERO, most - l["29"]), n("31", expenses)
        l["32"] = l["1"] = min(l["30"], l["31"])
    l["4"] = min(l["1"], l["2"], l["3"])
    l["6"] = Decimal("0.35") - Decimal("0.01") * min(Decimal(15), max(ZERO, ((agi - 15000) / 2000).to_integral_value(ROUND_CEILING)))
    l["7"] = whole(l["4"] * l["6"]) + n("7", prior_year_credit)
    l["9"] = l["7"]
    if agi > 64150:
        l["8"] = max(ZERO, (600 if people == 1 else 1200) - whole((agi - 64150) * Decimal("0.05")))
        l["9"] = min(l["7"], l["8"])
    credit = l["9"]
    if part_year_or_nonresident:
        l["10"], l["11"] = l["2"] + (l["3"] if joint else ZERO), n("11", minnesota_earned_income)
        l["12"] = five_places(l["11"], l["10"])
        l["13"] = credit = whole(l["9"] * l["12"])
    return l, credit


def schedule_m1ma(amounts, *, taxable_income, tax_line_10, ratio=None):
    require_state_package("MN")
    name, l = "Minnesota Schedule M1MA", {}
    for col in "ab":
        for k in "1234":
            l[f"{k}_{col.upper()}"] = nonneg(name, f"line {k}", (amounts or {}).get(k, {}).get(col, "0") or "0")
        l[f"5_{col.upper()}"] = sum((l[f"{k}_{col.upper()}"] for k in "1234"), ZERO)
    l["6"], l["7"], credit = min(l["5_A"], l["5_B"]), taxable_income, ZERO
    if l["6"] >= 31000 and l["7"] >= 48000:
        if l["6"] < 123000:                                # the printed table: tax at the middle of its rows
            earned = (l["6"] - 31000) // 2000 * 2000 + 32000 - MINIMUM
            joint = min(Decimal(338000), (l["7"] - 48000) // 20000 * 20000 + 58000)
            l["8"] = credit = whole(max(ZERO, rate_tax(joint, (47620, 189180, 330410)) - rate_tax(earned) - rate_tax(joint - earned)))
        else:
            l["9"], l["11"] = l["6"], l["6"] - MINIMUM
            l["12"], l["13"], l["14"] = whole(rate_tax(l["11"])), l["7"], l["11"]
            l["15"] = max(ZERO, l["13"] - l["14"])
            if l["15"]:
                l["16"], l["17"] = whole(rate_tax(l["15"])), tax_line_10
                l["18"] = l["12"] + l["16"]
                l["19"] = credit = min(Decimal(1851), max(ZERO, l["17"] - l["18"]))
    if ratio is not None and credit:
        l["20"] = ratio
        l["21"] = credit = whole(credit * ratio)
    return l, credit


def schedule_m1cr(*, state, income="0", tax="0", state_income="0", base, tax_after_credits, line_4a, line_4b, part_year=False):
    require_state_package("MN")
    name = "Minnesota Schedule M1CR"
    if str(state).strip().upper() in ("WI", "WISCONSIN", ""):
        raise refuse('State MN Schedules', '3', f"{name} needs a state other than Wisconsin (Wisconsin uses Schedule M1RCR; enter it on Schedule M1C line 3).", f"{name} needs a state other than Wisconsin (Wisconsin uses Schedule M1RCR; enter it on Schedule M1C line 3).")
    l = {"1": nonneg(name, "line 1", income), "2": base, "4a": line_4a, "4b": line_4b, "4": max(ZERO, tax_after_credits),
         "6": nonneg(name, "line 6", tax)}
    l["3"] = five_places(l["1"], l["2"])
    l["5"] = whole(l["4"] * l["3"])
    if not part_year:
        l["7"] = credit = min(l["5"], l["6"])
        return l, credit
    l["8"] = nonneg(name, "line 8", state_income)
    l["9"] = five_places(l["1"], l["8"])
    l["10"] = whole(l["6"] * l["9"])
    l["11"] = credit = min(l["5"], l["10"])
    return l, credit


def schedule_m1lti(people, *, medical_deduction="0", ratio=None):
    require_state_package("MN")
    name, l, active = "Minnesota Schedule M1LTI", {}, [c for c in "ab" if (people or {}).get(c)]
    share = whole(signed(medical_deduction) / max(1, len(active)))
    for c in active:
        col = c.upper()
        l["1_" + col], l["2_" + col] = (nonneg(name, "line " + k, people[c].get(v, "0") or "0") for k, v in (("1", "premiums"), ("2", "itemized")))
        l["3_" + col] = share if l["2_" + col] else ZERO
        l["4_" + col] = min(l["2_" + col], l["3_" + col])
        l["5_" + col] = max(ZERO, l["1_" + col] - l["4_" + col])
        l["6_" + col] = whole(l["5_" + col] / 4)
        l["8_" + col] = min(l["6_" + col], Decimal(100))
    l["9"] = credit = sum((l["8_" + c.upper()] for c in active), ZERO)
    if ratio is not None:
        l["10"] = credit = whole(credit * ratio)
    return l, credit


def military_credit(people, federal_agi, ratio=None):
    """Schedule M1C line 4."""
    require_state_package("MN")
    persons, agi = count("Minnesota Schedule M1C", "line 4 persons", people, 2), signed(federal_agi)
    if persons and agi >= 37500:
        raise refuse('State MN Schedules', '4', "Minnesota Schedule M1C line 4: adjusted gross income must be under $37,500.", "Minnesota Schedule M1C line 4: adjusted gross income must be under $37,500.")
    each = Decimal(750) - whole(max(ZERO, agi - 30000) / 10)
    return (each if ratio is None else whole(each * ratio)) * persons


def schedule_m1w(*, w2s=(), forms_1099=(), entities=()):
    require_state_package("MN")
    l = {}
    for part, listed in (("1", w2s), ("2", forms_1099), ("3", entities)):
        if len(listed or ()) > 5:
            raise refuse('State MN Schedules', 'n/a', "Minnesota Schedule M1W has five rows for each kind; add the rest on a statement.", "Minnesota Schedule M1W has five rows for each kind; add the rest on a statement.")
        for i, row in enumerate(listed or (), 1):
            l[f"{part}_c{i}"] = nonneg("Minnesota Schedule M1W", f"line {part} income", row.get("income", "0"))
            l[f"{part}_d{i}"] = nonneg("Minnesota Schedule M1W", f"line {part} tax", row.get("tax", "0"))
        l[part] = sum((v for k, v in l.items() if k.startswith(part + "_d")), ZERO)
    l["4"] = l["1"] + l["2"] + l["3"]
    return l


def schedule_m1c(amounts, *, marriage=ZERO, long_term_care=ZERO, military=ZERO):
    """Lines before line 3 of the other states is known; finish with finish_m1c."""
    require_state_package("MN")
    l = _lines("Minnesota Schedule M1C", amounts, M1C_LINES)
    l["1"], l["2"], l["4"] = marriage, long_term_care, military
    return l


def finish_m1c(l, other_states):
    require_state_package("MN")
    l["3"] += other_states
    l["19"] = sum((l[str(k)] for k in (*range(1, 16), "16d", 17, 18)), ZERO)
    return l


def schedule_m1ref(amounts, *, child_care=ZERO, persons=0, child_credits=ZERO, children=0, older_children=0, rent=ZERO):
    require_state_package("MN")
    l = _lines("Minnesota Schedule M1REF", amounts, M1REF_LINES)
    l["1"], l["1a"], l["2"], l["2a"], l["2b"], l["4"] = child_care, Decimal(persons), child_credits, Decimal(children), Decimal(older_children), rent
    l["14"] = sum((l[str(k)] for k in range(1, 14)), ZERO)
    return l
