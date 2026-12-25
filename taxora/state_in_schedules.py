"""Indiana 2025 schedules for Forms IT-40 and IT-40PNR, Form IT-40PNR itself, CT-40PNR, IN-EIC, CC-40 and SC-40.

Sources (pinned in data/in-2025-sources-sha256.json): the 2025 Schedules 1, 2, 4, 5, 6 (IT-40) and A to G (IT-40PNR), CT-40PNR, IN-EIC,
CC-40, SC-40, Form IT-40PNR, and the IT-40 and IT-40PNR booklets (R24 / 9-25). Whole dollars.
  Renter's deduction: rent up to $3,000 ($1,500 married filing separately). Homeowner's property tax: up to $2,500 ($1,250).
  Offset credits: lines 1-3 together at most the county tax, lines 4-7 at most the State tax; the last entry is the one to cut back.
  Schedule A line 21D = 21B / 21A (or 21C for nonresident military), three decimals, 0 when 21B is a loss, 1.000 at most.
  Schedule D line 9 = exemptions x 21D. Schedule F line 6 = Indiana earned income credit x 21D.
  CT-40PNR Section 1: income x home county rate; Section 2 (not an Indiana county resident on January 1, worked there): work income less
  deductions and exemptions x the county of work rate. IT-40PNR line 7 is taxed at 3.00%.
  IN-EIC: 10% of the federal credit; income must be under $68,675 (the schedule; the booklets print $68,650, so an amount between the two is refused).
  Unified elderly credit (income under $10,000): $140 / $90 / $80 when both are 65, $100 / $50 / $40 for one.
  Lake County credit: property tax up to $300 ($150 separately), phased out from $18,000 to $18,600 ($9,000 to $9,300) at 50 cents a dollar.
Refused: unreviewed input, amounts above those limits, Perry County (Kentucky localities), both the homeowner's deduction and the Lake
County credit, a county code outside 01-92.
Entered, not computed: the net operating loss (IT-40NOL), IN-H, IN-CR, IN-OCC, IN-EDGE and IT-2210 amounts.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import REQUIRED, at_most, sheet, span, total
from taxora.release_scope import require_state_package
from taxora.state_in_it40 import COUNTY_RATES, STATE_RATE, STATUSES, county_tax, exemptions
from .diagnostics import refuse

DEDUCTIONS = ("1 rent paid; 2 homeowner property tax paid; 3 state tax refund; 4 us government interest; 5 taxable social security; "
              "6 taxable railroad retirement; 7 active military service; 8 private school homeschool; 9 indiana nol; 10 nontaxable unemployment; "
              "11a-11c other deduction")
CREDITS = ("1 state tax withheld; 2 county tax withheld; 3 pass through entity tax credit; 4 estimated tax paid; 5 unified elderly credit; "
           "6 earned income credit; 7 lake county credit; 8 edge credit; 9 edge retention credit; 10 headquarters relocation; 11 adoption credit")
OFFSETS = ("1 local taxes paid outside indiana; 2 community revitalization; 3a-3b other local credit; 4 college credit; "
           "5 taxes paid to other states; 6a-6d other credit; 7 schedule in occ")


def _status(filing_status):
    if filing_status not in STATUSES:
        raise refuse('State IN Schedules', 'n/a', "Indiana filing status must be one of " + ", ".join(STATUSES) + ".", "Indiana filing status must be one of " + ", ".join(STATUSES) + ".")


def _deductions(name, l, filing_status):
    _status(filing_status)
    half = 2 if filing_status == "mfs" else 1
    l["rent"], l["property tax"] = l["1"], l["2"]
    l["1"], l["2"] = min(l["1"], Decimal(3000 // half)), min(l["2"], Decimal(2500 // half))
    if l["8"] % 1000:
        raise refuse('State IN Schedules', '8', f"{name} line 8 is $1,000 for each qualifying child.", f"{name} line 8 is $1,000 for each qualifying child.")
    l["12"] = span(l, "1", "11c")


def _offsets(name, l, county, state):
    l["8"] = span(l, "1", "7")
    if span(l, "1", "3b") > whole(Decimal(county)):
        raise refuse('State IN Schedules', '1', f"{name} lines 1 through 3 cannot be more than the county tax. Reduce the last credit entered.", f"{name} lines 1 through 3 cannot be more than the county tax. Reduce the last credit entered.")
    if span(l, "4", "7") > whole(Decimal(state)):
        raise refuse('State IN Schedules', '4', f"{name} lines 4 through 7 cannot be more than the state income tax. Reduce the last credit entered.", f"{name} lines 4 through 7 cannot be more than the state income tax. Reduce the last credit entered.")


@sheet("IN", "Indiana Schedule 1", "1 tax addback; 2 federal nol carryforward; 3 out of state municipal interest; 4 bonus depreciation; "
       "5 section 179 excess; 6a-6o other addback", signed="4 5")
def compute_schedule_1(l):
    require_state_package("IN")
    l["7"] = span(l, "1", "6o")


@sheet("IN", "Indiana Schedule 2", DEDUCTIONS, filing_status=REQUIRED)
def compute_schedule_2(l, filing_status):
    require_state_package("IN")
    _deductions("Indiana Schedule 2", l, filing_status)


def _exemption_lines(filing_status, agi, dependents, qualifying_children, age_65_or_blind_boxes, age_65_boxes, adopted_children):
    total_ = exemptions(filing_status=filing_status, federal_agi=agi, dependents=dependents, qualifying_children=qualifying_children,
                        age_65_or_blind_boxes=age_65_or_blind_boxes, age_65_boxes=age_65_boxes, adopted_children=adopted_children)
    l = {"1": Decimal(2000 if filing_status == "mfj" else 1000), "2 count": Decimal(dependents), "2": Decimal(1000 * dependents),
         "3 count": Decimal(qualifying_children), "3": Decimal(1500 * qualifying_children), "4 count": Decimal(age_65_or_blind_boxes),
         "4": Decimal(1000 * age_65_or_blind_boxes), "5 count": Decimal(age_65_boxes), "6 count": Decimal(adopted_children),
         "6": Decimal(3000 * adopted_children)}
    l["5"] = total_ - total(l, "1", "2", "3", "4", "6")
    l["7"] = total_
    return l


@sheet("IN", "Indiana Schedule 3", "", filing_status=REQUIRED, it40_line_1="0", dependents=0, qualifying_children_count=0, age_65_or_blind_boxes=0,
       age_65_boxes=0, adopted_children_count=0)
def compute_schedule_3(l, filing_status, it40_line_1, dependents, qualifying_children_count, age_65_or_blind_boxes, age_65_boxes, adopted_children_count):
    require_state_package("IN")
    return _exemption_lines(filing_status, it40_line_1, dependents, qualifying_children_count, age_65_or_blind_boxes, age_65_boxes, adopted_children_count)


@sheet("IN", "Indiana Schedule 4", "1 sales or use tax; 2 household employment taxes; 3 recapture of offset credits")
def compute_schedule_4(l):
    require_state_package("IN")
    l["4"] = total(l, "1", "2", "3")


@sheet("IN", "Indiana Schedule 5", CREDITS)
def compute_schedule_5(l):
    require_state_package("IN")
    l["13"] = span(l, "1", "11")


@sheet("IN", "Indiana Schedule 6", OFFSETS, it40_line_8_state_tax=REQUIRED, it40_line_9_county_tax=REQUIRED)
def compute_schedule_6(l, it40_line_8_state_tax, it40_line_9_county_tax):
    require_state_package("IN")
    _offsets("Indiana Schedule 6", l, it40_line_9_county_tax, it40_line_8_state_tax)


@sheet("IN", "Indiana Schedule CT-40", "1a your line 7 income; 1b spouse line 7 income", signed="1a 1b", county=REQUIRED, spouse_county=0)
def compute_ct40(l, county, spouse_county):
    require_state_package("IN")
    _county_lines("Indiana CT-40", l, "1", "2", "3", county, spouse_county)
    l["4"] = l["7"] = l["3a"] + l["3b"]


def _county_lines(name, l, income, rate, tax, county, spouse_county):
    for c, code in (("a", county), ("b", spouse_county)):
        l[tax + c] = ZERO
        if code:
            l[tax + c] = county_tax(code, str(l[income + c]))
            l[rate + c] = Decimal(COUNTY_RATES[code])
        elif l[income + c]:
            raise refuse('State IN Schedules', 'n/a', f"{name} column {c.upper()} needs the 2-digit county code.", f"{name} column {c.upper()} needs the 2-digit county code.")


@sheet("IN", "Indiana Schedule IN-EIC", "1 federal earned income credit; 2 earned income; 3 indiana agi", signed="3")
def compute_in_eic(l):
    require_state_package("IN")
    if l["1"] and l["3"] >= 68675:
        raise refuse('State IN Schedules', 'n/a', "Indiana Schedule IN-EIC is only for income under $68,675.", "Indiana Schedule IN-EIC is only for income under $68,675.")
    if l["1"] and l["3"] >= 68650:
        raise refuse('State IN Schedules', 'n/a', "Indiana Schedule IN-EIC: the schedule says under $68,675 and the booklet says under $68,650. Ask the Department.", "Indiana Schedule IN-EIC: the schedule says under $68,675 and the booklet says under $68,650. Ask the Department.")
    return {"a-1": l["1"], "a-2": l["2"], "a-3": whole(l["1"] * Decimal("0.10"))}


@sheet("IN", "Indiana Schedule CC-40", "1 contributions to indiana colleges; 5 state income tax", filing_status=REQUIRED)
def compute_cc40(l, filing_status):
    require_state_package("IN")
    _status(filing_status)
    c = " b" if filing_status == "mfj" else " a"
    out = {"1" + c: l["1"], "2" + c: whole(l["1"] / 2)}
    out["4" + c] = min(out["2" + c], Decimal(200 if filing_status == "mfj" else 100))
    out["5" + c] = l["5"]
    out["6" + c] = min(out["4" + c], l["5"])
    return out


def elderly_credit(income, both_65):
    """Unified tax credit for the elderly, Tables A (both 65 or older) and B."""
    require_state_package("IN")
    if income >= 10000:
        return ZERO
    row = 0 if income < 1000 else 1 if income < 3000 else 2
    return Decimal(((100, 50, 40), (140, 90, 80))[bool(both_65)][row])


@sheet("IN", "Indiana Form SC-40", "1 wages and unemployment; 2 dividends and interest; 3 rental or business income; 4 pensions", signed="3",
       both_65_and_joint=False)
def compute_sc40(l, both_65_and_joint):
    require_state_package("IN")
    out = dict(zip("abcd", (l["1"], l["2"], l["3"], l["4"])))
    out["e"] = sum(out.values(), ZERO)
    out["f"] = elderly_credit(out["e"], both_65_and_joint)
    if not out["f"]:
        raise refuse('State IN Schedules', 'n/a', "Indiana Form SC-40 is only for total income under $10,000.", "Indiana Form SC-40 is only for total income under $10,000.")
    return out


@sheet("IN", "Indiana Lake County credit worksheet", "1 line 7 adjusted gross income; 2 property tax paid", signed="1", filing_status=REQUIRED,
       homeowner_deduction_claimed=False)
def compute_lake_county_credit(l, filing_status, homeowner_deduction_claimed):
    require_state_package("IN")
    _status(filing_status)
    if homeowner_deduction_claimed:
        raise refuse('State IN Schedules', 'n/a', "Indiana: the Lake County credit cannot be claimed with the homeowner's property tax deduction.", "Indiana: the Lake County credit cannot be claimed with the homeowner's property tax deduction.")
    half = 2 if filing_status == "mfs" else 1
    if l["1"] < 18000 // half:
        l["credit"] = min(l["2"], Decimal(300 // half))
    else:
        l["credit"] = min(l["2"], whole(max(ZERO, 18600 // half - l["1"]) / 2))


COLUMNS_1 = ("1 wages; 2 spouse wages; 3 interest; 4 dividends; 5 state tax refunds; 6 alimony received; 7 schedule c; 8 capital gain or loss; "
             "9 form 4797; 10 ira distributions; 11 pensions; 12 rents and royalties; 13 partnerships; 14 trusts and estates; 15 s corporations; "
             "16 farm; 17 unemployment; 18 social security; 20 other income")
COLUMNS_2 = ("22 educator expenses; 23 reservists and artists; 24 health savings account; 25 moving expenses; 26 self employment tax; "
             "27 sep simple plans; 28 self employed health insurance; 29 early withdrawal penalty; 30 alimony paid; 31 ira deduction; "
             "32 student loan interest; 34 other")


def _two(text):
    out = []
    for part in text.split(";"):
        line, _sep, words = part.strip().partition(" ")
        out += [f"{line}a {words} federal", f"{line}b {words} indiana"]
    return "; ".join(out)


@sheet("IN", "Indiana Schedule A", _two(COLUMNS_1).replace("; 20a", "; 19b apportioned income it40pnra; 20a") + "; " + _two(COLUMNS_2),
       signed=" ".join(f"{n}{c}" for n in (7, 8, 9, 12, 13, 14, 15, 16, 20) for c in "ab") + " 19b", nonresident_military_income="0")
def compute_schedule_a(l, nonresident_military_income):
    require_state_package("IN")
    for c in "ab":
        l["21" + c] = sum((l.get(f"{n}{c}", ZERO) for n in range(1, 21)), ZERO)
        l["35" + c] = sum((l.get(f"{n}{c}", ZERO) for n in range(22, 35)), ZERO)
        l["36" + c] = l["21" + c] - l["35" + c]
    base = l["21a"]
    military = whole(Decimal(nonresident_military_income or 0))
    if not 0 <= military <= l["1a"] + l["2a"]:
        raise refuse('State IN Schedules', '1A', "Indiana Schedule A: the nonresident military income must be part of the wages on lines 1A and 2A.", "Indiana Schedule A: the nonresident military income must be part of the wages on lines 1A and 2A.")
    if military:
        base = l["21c"] = l["21a"] - military
    if l["21b"] <= 0:
        l["21d"] = ZERO
    elif base <= 0:
        l["21d"] = Decimal(1)
    else:
        l["21d"] = min(Decimal(1), (l["21b"] / base).quantize(Decimal("0.001"), rounding="ROUND_HALF_UP"))


@sheet("IN", "Indiana Schedule B", "1 tax addback; 2 out of state municipal interest; 3 bonus depreciation; 4 section 179 excess; 5a-5o other addback", signed="3 4")
def compute_schedule_b(l):
    require_state_package("IN")
    l["6"] = span(l, "1", "5o")


@sheet("IN", "Indiana Schedule C", DEDUCTIONS, filing_status=REQUIRED)
def compute_schedule_c(l, filing_status):
    require_state_package("IN")
    _deductions("Indiana Schedule C", l, filing_status)


@sheet("IN", "Indiana Schedule D", "", filing_status=REQUIRED, schedule_a_line_36a="0", schedule_a_line_21d=REQUIRED, dependents=0,
       qualifying_children_count=0, age_65_or_blind_boxes=0, age_65_boxes=0, adopted_children_count=0)
def compute_schedule_d(l, filing_status, schedule_a_line_36a, schedule_a_line_21d, dependents, qualifying_children_count, age_65_or_blind_boxes, age_65_boxes,
                       adopted_children_count):
    require_state_package("IN")
    out = _exemption_lines(filing_status, schedule_a_line_36a, dependents, qualifying_children_count, age_65_or_blind_boxes, age_65_boxes, adopted_children_count)
    out["8"] = _proration(schedule_a_line_21d)
    out["9"] = whole(out["7"] * out["8"])
    return out


def _proration(value):
    value = Decimal(str(value))
    if not 0 <= value <= 1:
        raise refuse('State IN Schedules', '21D', "Indiana proration (Schedule A line 21D) must be from 0 to 1.", "Indiana proration (Schedule A line 21D) must be from 0 to 1.")
    return value


@sheet("IN", "Indiana Schedule E", "1 sales or use tax; 2 household employment taxes; 3 recapture of offset credits; 4 team member county tax")
def compute_schedule_e(l):
    require_state_package("IN")
    l["5"] = span(l, "1", "4")


@sheet("IN", "Indiana Schedule F", CREDITS.replace("6 earned income credit", "6a earned income credit before proration"), schedule_a_line_21d="1")
def compute_schedule_f(l, schedule_a_line_21d):
    require_state_package("IN")
    before = l.pop("6a")
    l["a"], l["b"] = before, _proration(schedule_a_line_21d)
    l["13"] = span(l, "1", "11")
    l["6"] = whole(before * l["b"])
    l["13"] += l["6"]


@sheet("IN", "Indiana Schedule G", OFFSETS, it40pnr_line_8_state_tax=REQUIRED, it40pnr_line_9_county_tax=REQUIRED)
def compute_schedule_g(l, it40pnr_line_8_state_tax, it40pnr_line_9_county_tax):
    require_state_package("IN")
    _offsets("Indiana Schedule G", l, it40pnr_line_9_county_tax, it40pnr_line_8_state_tax)


@sheet("IN", "Indiana Schedule CT-40PNR", "1a your income as county resident; 1b spouse income as county resident; 21a your work income in indiana; "
       "21b spouse work income in indiana; 22a your deductions; 22b spouse deductions; 24a your exemptions; 24b spouse exemptions", signed="1a 1b",
       county_you_lived=0, county_spouse_lived=0, county_you_worked=0, county_spouse_worked=0)
def compute_ct40pnr(l, county_you_lived, county_spouse_lived, county_you_worked, county_spouse_worked):
    """Section 2 lines are numbered 21-28 here (its own lines 1-8), because Section 1 uses the same numbers."""
    require_state_package("IN")
    for c, lived, worked in (("a", county_you_lived, county_you_worked), ("b", county_spouse_lived, county_spouse_worked)):
        if lived and (worked or l["21" + c]):
            raise refuse('State IN Schedules', 'n/a', "Indiana CT-40PNR: a person who lived in an Indiana county on January 1 uses Section 1 only.", "Indiana CT-40PNR: a person who lived in an Indiana county on January 1 uses Section 1 only.")
        l["23" + c] = l["21" + c] - l["22" + c]
        l["25" + c] = max(ZERO, l["23" + c] - l["24" + c])
    _county_lines("Indiana CT-40PNR Section 1", l, "1", "2", "3", county_you_lived, county_spouse_lived)
    l["4"] = l["7"] = l["3a"] + l["3b"]
    _county_lines("Indiana CT-40PNR Section 2", l, "25", "26", "27", county_you_worked, county_spouse_worked)
    l["28"] = l["27a"] + l["27b"]
    l["county tax"] = l["7"] + l["28"]


@sheet("IN", "Indiana IT-40PNR", "1 schedule a line 36b; 2 schedule b addbacks; 4 schedule c deductions; 6 schedule d exemptions; 9 county tax; "
       "10 schedule e other taxes; 12 schedule f credits; 13 schedule g offset credits; 17 donations; 19a-19c applied to 2026 estimated tax; "
       "20 underpayment penalty; 24 late filing penalty; 25 interest", signed="1")
def compute_it40pnr(l):
    require_state_package("IN")
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    l["7"] = l["5"] - l["6"]
    l["8"] = whole(max(ZERO, l["7"]) * STATE_RATE)
    l["11"] = l["15"] = total(l, "8", "9", "10")
    l["14"] = l["12"] + l["13"]
    l["16"] = max(ZERO, l["14"] - l["15"])
    at_most("Indiana IT-40PNR", l, "17", l["16"], "line 16")
    l["18"] = l["16"] - l["17"]
    l["19d"] = total(l, "19a", "19b", "19c")
    if l["19d"] > l["18"]:
        raise refuse('State IN Schedules', '19d', "Indiana IT-40PNR line 19d cannot be more than line 18.", "Indiana IT-40PNR line 19d cannot be more than line 18.")
    left = l["18"] - l["19d"] - l["20"]
    l["21"] = max(ZERO, left)
    l["23"] = max(ZERO, l["15"] - l["14"]) + max(ZERO, -left)
    l["26"] = total(l, "23", "24", "25")
