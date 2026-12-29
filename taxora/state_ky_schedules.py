"""Kentucky 2025 Schedule M, pension exclusion worksheet, Schedule P, Schedule A, Schedule ITC, Schedule J, Form 740 status 2, Form 740-NP and Form 8863-K.

Official pinned sources (references/state-local/US-KY/2025/, SHA-256 in data/ky-2025-sources-sha256.json; revenue.ky.gov):
  740-NP-2025.pdf and 740-NP-packet-instructions-2025.pdf, schedule-M-2025.pdf, 740-schedule-A-2025.pdf and
  740-NP-schedule-A-2025.pdf, schedule-ITC-2025.pdf, schedule-P-2025.pdf, schedule-J-2025.pdf, 740-packet-instructions-2025.pdf.
Rules read: pension exclusion $31,110 a person (Schedule P line 3 and worksheet); pre-1998 service-credit pension is exempt
without the $31,110 limit (Schedule P line 1); standard deduction $3,270, not prorated on 740-NP; itemized deductions x line 7
percent; other-state credit = lesser of the Kentucky tax saved without that income or the tax paid; child care 20% of the federal
credit (740-NP: x share paid while a resident, none for a nonresident); education credit 25% of the federal credit, at most $625
a student (American Opportunity) and $500 (Lifetime); personal credits $40 at 65, $40 blind, $20 National Guard (Schedule ITC
Section B); Schedule J averages elected farm income over 2022-2024 at the printed rates 5%, 4.5%, 4% and 4%.
Refused: unreviewed input, unknown status, a pension over the exclusion with government service without Schedule P, missing use
tax, amounts over limits. Entered, not computed: Form 4972-K, recaptures, most business credits (lines 2-24 are separate boxes),
page 2 payments and penalties.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, whole
from taxora.money import money
from taxora._state_sheet import REQUIRED, ratio, sheet, total
from taxora.release_scope import require_state_package
from taxora.state_ky_740 import RATE, SOURCES, STANDARD, VERIFICATION, family_size_decimal, modified_gross_income
from .diagnostics import refuse

EXCLUSION = Decimal(31110)
STATUSES = ("single", "mfj", "mfs")


def _label(l):
    l["verification"], l["sources"] = VERIFICATION, SOURCES


@sheet("KY", "Kentucky Schedule M", "1 other state bond interest; 2 k1 resident adjustment addition; 3 federal depreciation; 4 federal net operating loss; "
       "5 other additions; 7 taxable state refund; 8 us government interest; 9 pension exclusion; 10 taxable social security; 11 k1 resident adjustment "
       "subtraction; 12 kentucky depreciation; 13 active duty military pay; 14 other subtractions; 16 kentucky net operating loss")
def compute_schedule_m(l):
    """6 goes to Form 740 line 6, 17 to line 8. One copy for each column with filing status 2."""
    require_state_package("KY")
    l["6"] = total(l, "1", "2", "3", "4", "5")
    l["15"] = total(l, *(str(n) for n in range(7, 15)))
    l["17"] = l["15"] + l["16"]
    _label(l)


@sheet("KY", "Kentucky pension income exclusion worksheet", "; ".join(
    f"1{c} pensions annuities and ira {w}; 2{c} disability retirement {w}; 3{c} deferred compensation {w}" for c, w in (("a", "spouse"), ("b", "yourself"))),
    government_or_railroad_retirement_income=False, schedule_p_exclusion_spouse="0", schedule_p_exclusion_yourself="0")
def compute_pension_exclusion(l, government_or_railroad_retirement_income, schedule_p_exclusion_spouse, schedule_p_exclusion_yourself):
    """9 goes to Schedule M line 9. Each person has an own $31,110 limit; Schedule P replaces it for government service."""
    require_state_package("KY")
    for c, other in (("a", schedule_p_exclusion_spouse), ("b", schedule_p_exclusion_yourself)):
        l["4" + c] = l["1" + c] + l["2" + c] + l["3" + c]
        other = whole(Decimal(str(other or 0).replace(",", "")))
        if other and not (government_or_railroad_retirement_income and EXCLUSION <= other <= l["4" + c]):
            raise refuse('State KY Schedules', 'n/a', "Kentucky Schedule P exclusion is only for government or railroad pensions, from $31,110 up to the person's pension income.", "Kentucky Schedule P exclusion is only for government or railroad pensions, from $31,110 up to the person's pension income.")
        if l["4" + c] > EXCLUSION and government_or_railroad_retirement_income and not other:
            raise refuse('State KY Schedules', 'n/a', "Kentucky pension income over $31,110 with government or railroad pensions needs the Schedule P exclusion amount.", "Kentucky pension income over $31,110 with government or railroad pensions needs the Schedule P exclusion amount.")
        l["5" + c] = other or min(EXCLUSION, l["4" + c])
    l["9"] = l["5a"] + l["5b"]
    _label(l)


def _p_amount(label, value):
    m = whole(money(value if value not in (None, "") else "0"))
    if m < 0:
        raise refuse('State KY Schedules', 'n/a', f"Kentucky Schedule P {label} cannot be negative.", f"Kentucky Schedule P {label} cannot be negative.")
    return m


def _p_months(label, value):
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if type(value) is not int or value < 0:
        raise refuse('State KY Schedules', 'n/a', f"Kentucky Schedule P {label} must be a whole number of months, 0 or more.", f"Kentucky Schedule P {label} must be a whole number of months, 0 or more.")
    return value


def _p_percent(label, value, total, post):
    if value not in (None, ""):
        if total or post:
            raise refuse('State KY Schedules', 'n/a', f"Kentucky Schedule P {label}: give the exempt percentage or the service months, not both.", f"Kentucky Schedule P {label}: give the exempt percentage or the service months, not both.")
        try:
            percent = Decimal(str(value).strip().rstrip("%"))
        except ArithmeticError:
            raise refuse('State KY Schedules', 'n/a', f"Kentucky Schedule P {label} exempt percentage must be a number from 0 to 100.", f"Kentucky Schedule P {label} exempt percentage must be a number from 0 to 100.") from None
        if not percent.is_finite() or percent < 0 or percent > 100:
            raise refuse('State KY Schedules', 'n/a', f"Kentucky Schedule P {label} exempt percentage must be from 0 to 100.", f"Kentucky Schedule P {label} exempt percentage must be from 0 to 100.")
        return percent
    if total <= 0:
        return ZERO
    return ((Decimal(total - post) * 100) / Decimal(total)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def compute_schedule_p(*, pre_1998_pension_spouse="0", pre_1998_pension_you="0",
                       post_1997_pension_spouse="0", post_1997_pension_you="0",
                       exempt_percent_spouse="", exempt_percent_you="",
                       total_service_months_spouse=0, post_1997_months_spouse=0,
                       total_service_months_you=0, post_1997_months_you=0,
                       other_retirement_spouse="0", other_retirement_you="0", reviewed=False):
    """2025 Kentucky Schedule P (pension income exclusion), columns A (spouse) and B (you).

    Part I 1(a) is pension fully exempt because retirement was before 1/1/1998 (or attributed to pre-1998 service);
    1(b) is post-1997 pension times the exempt percentage; 1(c) adds them. Part II line 2 is other taxable retirement
    income plus the non-exempt remainder of the post-1997 pension. Line 3 is the lesser of line 2 or $31,110; line 4 adds
    lines 1(c) and 3 and goes to Schedule M line 9 (Form 740-NP line 10b). The exempt percentage is given directly or from
    the worksheet: (total service months - months after 12/31/1997) / total service months.
    """
    require_state_package("KY")
    if not reviewed:
        raise refuse('State KY Schedules', 'n/a', "Kentucky Schedule P input must be reviewed.", "Kentucky Schedule P input must be reviewed.")
    out = {}
    total_exclusion = ZERO
    for who, label in (("spouse", "spouse"), ("you", "you")):
        pre = _p_amount(f"{label} line 1(a)", pre_1998_pension_spouse if who == "spouse" else pre_1998_pension_you)
        post = _p_amount(f"{label} line 1(b) pension", post_1997_pension_spouse if who == "spouse" else post_1997_pension_you)
        total_months = _p_months(f"{label} worksheet line 1", total_service_months_spouse if who == "spouse" else total_service_months_you)
        post_months = _p_months(f"{label} worksheet line 2", post_1997_months_spouse if who == "spouse" else post_1997_months_you)
        if post_months > total_months:
            raise refuse('State KY Schedules', 'n/a', f"Kentucky Schedule P {label}: service months after 12/31/97 cannot exceed total service months.", f"Kentucky Schedule P {label}: service months after 12/31/97 cannot exceed total service months.")
        percent = _p_percent(label, exempt_percent_spouse if who == "spouse" else exempt_percent_you, total_months, post_months)
        exempt = whole(post * percent / 100)
        line_1c = pre + exempt
        remainder = post - exempt
        other = _p_amount(f"{label} line 2", other_retirement_spouse if who == "spouse" else other_retirement_you)
        line_2 = other + remainder
        line_3 = min(line_2, EXCLUSION)
        line_4 = line_1c + line_3
        out[f"1a_{who}"], out[f"1b_{who}"], out[f"1c_{who}"] = pre, exempt, line_1c
        out[f"2_{who}"], out[f"3_{who}"], out[f"4_{who}"] = line_2, line_3, line_4
        out[f"exempt_percent_{who}"] = percent
        total_exclusion += line_4
    out["4_total"] = total_exclusion
    out["verification"], out["sources"] = VERIFICATION, SOURCES
    return out


@sheet("KY", "Kentucky Schedule A", "1 mortgage interest on form 1098; 2 other mortgage interest; 3 points not on form 1098; 5 investment interest; "
       "7 cash contributions; 8 property contributions; 9 artistic contributions; 10 contribution carryover; 12 gambling losses; 13 other deductions; "
       "g gambling winnings; k kentucky agi before net operating loss; i your kentucky income; j spouse kentucky income")
def compute_schedule_a(l):
    """15 goes to line 10 of Form 740 (line 11 of 740-NP). Lines y and s divide it by income when spouses file separate columns or returns."""
    require_state_package("KY")
    if l["12"] > l["g"]:
        raise refuse('State KY Schedules', '12', "Kentucky Schedule A line 12 gambling losses cannot be more than the gambling winnings.", "Kentucky Schedule A line 12 gambling losses cannot be more than the gambling winnings.")
    if l["7"] + l["8"] > whole(l["k"] * Decimal("0.60")):
        raise refuse('State KY Schedules', 'n/a', "Kentucky Schedule A contributions are over 60 percent of Kentucky adjusted gross income. Carry the rest forward.", "Kentucky Schedule A contributions are over 60 percent of Kentucky adjusted gross income. Carry the rest forward.")
    l["6"] = total(l, "1", "2", "3", "5")
    l["11"] = total(l, "7", "8", "9", "10")
    l["15"] = l["6"] + l["11"] + l["12"] + l["13"]
    if l["i"] or l["j"]:
        l["y"] = whole(l["15"] * ratio(l["i"], l["i"] + l["j"], 4))
        l["s"] = l["15"] - l["y"]
    _label(l)


def _tax_saved(income, removed):
    return whole(income * RATE) - whole(max(ZERO, income - removed) * RATE)


@sheet("KY", "Kentucky Schedule ITC", "a taxable income; b limited liability entity income; c limited liability entity tax credit; "
       "2 small business; 3 selling farmer; 4 skills training; 5 certified rehabilitation; "
       "7 unemployment; 8 recycling composting equipment; 9 kentucky investment fund; 10 qualified research facility; "
       "11 ged incentive; 12 voluntary environmental remediation; 13 biodiesel; 14 clean coal incentive; 15 ethanol; "
       "16 cellulosic ethanol; 17 railroad maintenance; 18 endow kentucky; 19 new markets development program; "
       "20 distilled spirits; 21 angel investor; 22 inventory; 23 renewable chemical production; 24 qualified broadband investment; "
       "d income taxed by another state; e tax paid to the other state; f credit for more states",
       people_65_or_over_count=0, blind_people_count=0, national_guard_count=0,
       spouse_65_or_over_count=0, spouse_blind_count=0, spouse_national_guard_count=0)
def compute_schedule_itc(l, people_65_or_over_count, blind_people_count, national_guard_count,
                         spouse_65_or_over_count, spouse_blind_count, spouse_national_guard_count):
    """2025 Schedule ITC: Section A lines 1-24, line 25 total to Form 740 line 15; Section B lines b1-b12 and 26.

    Section A: line 1 LLET credit is the lesser of the LLET paid and the tax saved on the LLET income; line 6 other-state
    credit is the lesser of tax paid and the tax saved, plus line f; lines 7-24 are entered credits; 25 adds lines 1-24.
    Section B: b1-b4 taxpayer (40 at 65, 40 blind, 20 National Guard), b5-b8 spouse, b9 single/MFS assignment, b10/b11
    combined-return columns, b12 joint return assignment. 26 is the taxpayer plus spouse total for Form 740 line 17.
    """
    require_state_package("KY")
    p = "Kentucky Schedule ITC"
    l["1"] = min(l["c"], _tax_saved(l["a"], l["b"]))
    l["6"] = min(l["e"], _tax_saved(l["a"], l["d"])) + l["f"]
    l["25"] = total(l, *(str(n) for n in range(1, 25)))
    l["b1"] = Decimal(40 * count(p, "people 65 or over", people_65_or_over_count, 1))
    l["b2"] = Decimal(40 * count(p, "blind people", blind_people_count, 1))
    l["b3"] = Decimal(20 * count(p, "National Guard members", national_guard_count, 1))
    l["b4"] = l["b1"] + l["b2"] + l["b3"]
    l["b5"] = Decimal(40 * count(p, "spouse 65 or over", spouse_65_or_over_count, 1))
    l["b6"] = Decimal(40 * count(p, "spouse blind", spouse_blind_count, 1))
    l["b7"] = Decimal(20 * count(p, "spouse National Guard", spouse_national_guard_count, 1))
    l["b8"] = l["b5"] + l["b6"] + l["b7"]
    l["b9"], l["b10"], l["b11"], l["b12"] = l["b4"], l["b4"], l["b8"], l["b4"] + l["b8"]
    l["26"] = l["b4"] + l["b8"]
    _label(l)


@sheet("KY", "Kentucky Schedule J", "1 taxable income; 2 elected farm income; 3 taxable income less elected farm income; "
       "4 tax on line 3 at 4 percent; 5 2022 income; 6 one third of elected farm income; 7 line 5 plus line 6; "
       "8 tax on line 7 at 5 percent; 9 2023 income; 10 one third of elected farm income; 11 line 9 plus line 10; "
       "12 tax on line 11 at 4.5 percent; 13 2024 income; 14 one third of elected farm income; 15 line 13 plus line 14; "
       "16 tax on line 15 at 4 percent; 17 total averaged tax; 18 2022 tax; 19 2023 tax; 20 2024 tax; "
       "21 total prior tax; 22 schedule j tax", signed="5 9 11 13 15")
def compute_schedule_j(l):
    """2025 Kentucky Schedule J (farm and fishing income averaging), lines 1-22.

    The prior-year income (5, 9, 13) and prior-year tax (18, 19, 20) figures come from the 2022-2024 returns per the
    printed instructions; the tax rates are 5% (2022), 4.5% (2023) and 4% (2024 and 2025). Line 22 is the greater of
    the averaged tax (line 17 minus line 21) and the regular 4% tax on line 1; use_regular_tax reports the choice.
    """
    require_state_package("KY")
    l["3"] = max(ZERO, l["1"] - l["2"])
    l["4"] = whole(l["3"] * RATE)
    l["6"] = whole(l["2"] / Decimal("3"))
    l["7"] = max(ZERO, l["5"] + l["6"])
    l["8"] = whole(l["7"] * Decimal("0.05"))
    l["10"] = l["6"]
    l["11"] = l["9"] + l["10"]
    l["12"] = whole(l["11"] * Decimal("0.045"))
    l["14"] = l["6"]
    l["15"] = l["13"] + l["14"]
    l["16"] = whole(l["15"] * RATE)
    l["17"] = l["4"] + l["8"] + l["12"] + l["16"]
    l["21"] = l["18"] + l["19"] + l["20"]
    averaged, regular = l["17"] - l["21"], whole(l["1"] * RATE)
    l["use_regular_tax"] = averaged < regular
    l["22"] = regular if averaged < regular else averaged
    _label(l)


@sheet("KY", "Kentucky Form 8863-K", "7 american opportunity credit all students; 9 lifetime learning federal credit; 13 form 740 line 22 tax; 14 carryforward from prior years",
       american_opportunity_students_count=0)
def compute_8863k(l, american_opportunity_students_count):
    """7 and 9 are federal credits figured only on Kentucky schools. 17 goes to line 23."""
    require_state_package("KY")
    p = "Kentucky Form 8863-K"
    students = count(p, "American Opportunity students", american_opportunity_students_count)
    if l["7"] > 2500 * students:
        raise refuse('State KY Schedules', 'n/a', f"{p}: the federal American Opportunity credit is at most $2,500 for each student.", f"{p}: the federal American Opportunity credit is at most $2,500 for each student.")
    if l["9"] > 2000:
        raise refuse('State KY Schedules', 'n/a', f"{p}: the federal Lifetime Learning credit is at most $2,000.", f"{p}: the federal Lifetime Learning credit is at most $2,000.")
    l["11"] = l["7"] + l["9"]
    l["12"] = whole(l["11"] * Decimal("0.25"))
    l["15"] = max(ZERO, l["13"] - l["14"])
    l["16"] = min(l["15"], l["12"])
    l["17"] = min(l["13"], l["14"]) + l["16"]
    l["18"] = l["12"] - l["16"]
    _label(l)


_PAGE2 = ("23 education credit; 27 use tax; 29 amended overpayment on original return; 31a withholding; 31b estimated and extension payments; "
          "31c rehabilitation credit; 31d entertainment credit; 31e development area credit; 31f decontamination credit; 31g pass through entity tax credit; ")
_PAGE3 = "34a estimated tax penalty; 34b interest; 34c late payment penalty; 34d late filing penalty; 38a-38k fund contribution; 40 credit to 2026"


def _page_2(l, p, use_tax_reviewed, decimal, paid):
    if not use_tax_reviewed:
        raise refuse('State KY Schedules', '27', f"{p}: confirm the line 27 use tax (0 when none is owed).", f"{p}: confirm the line 27 use tax (0 when none is owed).")
    l["20"] = decimal
    l["21"] = whole(l["19"] * decimal)
    l["22"] = l["19"] - l["21"]
    l["26"] = max(ZERO, l["22"] - l["23"] - l["24"])
    l["28"] = l["26"] + l["27"]
    l["30"] = l["28"] + l["29"]
    l["32"] = total(l, *paid)
    l["33"] = max(ZERO, l["30"] - l["32"])
    l["35"] = total(l, "34a", "34b", "34c", "34d")
    l["36"] = max(ZERO, l["30"] + l["35"] - l["32"])
    l["37"] = max(ZERO, l["32"] - l["30"] - l["35"])
    l["39"] = total(l, *("38" + c for c in "abcdefghijk"))
    if l["39"] + l["40"] > l["37"]:
        raise refuse('State KY Schedules', '39', f"{p} lines 39 and 40 cannot be more than the line 37 overpayment.", f"{p} lines 39 and 40 cannot be more than the line 37 overpayment.")
    l["41"] = l["37"] - l["39"] - l["40"]
    _label(l)


def _family(p, value):
    if not 1 <= value <= 4:
        raise refuse('State KY Schedules', 'n/a', f"{p} family size must be 1 to 4.", f"{p} family size must be 1 to 4.")
    return value


_WORDS = {"5": "federal agi", "6": "schedule m additions", "8": "schedule m subtractions", "10": "itemized deductions", "13": "other taxes",
          "15": "itc section a credits", "17": "personal credits"}


@sheet("KY", "Kentucky Form 740 combined return", "; ".join(f"{n}{c} {'spouse' if c == 'a' else 'your'} {w}" for n, w in _WORDS.items() for c in "ab")
       + "; m tax exempt interest not kentucky; w lump sum income; f federal child care credit; " + _PAGE2 + "31h amended payments; " + _PAGE3,
       signed="5a 5b", itemized=False, family_size_count=2, use_tax_reviewed=False)
def compute_740_combined(l, itemized, family_size_count, use_tax_reviewed):
    """Filing status 2, married filing separately on one combined return. Column A is the spouse, column B is you."""
    require_state_package("KY")
    p = "Kentucky Form 740 combined return"
    if (l["10a"] or l["10b"]) and not itemized:
        raise refuse('State KY Schedules', '10', f"{p} line 10: mark that both spouses itemize, or leave the deductions blank for the standard deduction.", f"{p} line 10: mark that both spouses itemize, or leave the deductions blank for the standard deduction.")
    for c in "ab":
        l["7" + c] = l["5" + c] + l["6" + c]
        l["9" + c] = l["7" + c] - l["8" + c]
        l["10" + c] = l["10" + c] if itemized else STANDARD
        l["11" + c] = max(ZERO, l["9" + c] - l["10" + c])
        l["12" + c] = whole(l["11" + c] * RATE)
        l["14" + c] = l["12" + c] + l["13" + c]
        l["16" + c] = max(ZERO, l["14" + c] - l["15" + c])
        l["18" + c] = max(ZERO, l["16" + c] - l["17" + c])
    l["19"] = l["18a"] + l["18b"]
    modified = modified_gross_income(l["5b"], l["9b"], l["5a"], l["9a"], l["m"], l["w"])
    l["24"] = whole(l["f"] * Decimal("0.20"))
    _page_2(l, p, use_tax_reviewed, family_size_decimal(modified, _family(p, family_size_count)), ["31" + c for c in "abcdefgh"])


_NP = {1: "wages", 2: "moving reimbursement", 3: "interest", 4: "dividends", 5: "state refunds", 6: "alimony received", 7: "business income", 8: "capital gain",
       9: "other gains", 10: "ira pensions and annuities", 11: "rents partnerships estates", 12: "farm income", 13: "unemployment", 14: "social security",
       15: "gambling winnings", 16: "other income", 18: "educator expenses", 19: "reservist expenses", 20: "health savings account", 21: "armed forces moving",
       22: "self employment tax", 23: "self employed retirement", 24: "self employed health insurance", 25: "early withdrawal penalty", 26: "alimony paid",
       27: "ira deduction", 28: "student loan interest", 30: "archer msa", 31: "other deductions"}
_NP_ONE = (14, 21)                            # social security and armed forces moving expenses have no Kentucky column


@sheet("KY", "Kentucky Form 740-NP", "; ".join(f"b{n}{c} {'federal' if c == 'a' else 'kentucky'} {w}" for n, w in _NP.items() for c in "ab"
                                               if not (c == "b" and n in _NP_ONE))
       + "; x10 pension exclusion line 10b; 11 itemized deductions; 15 itc section a credits; 17 personal credits; o other taxes and recaptures; m tax exempt interest not kentucky; w lump sum income; "
       "f federal child care credit; e child care expenses; r child care expenses paid as a resident; " + _PAGE2
       + "31h nonresident withholding pte wh; 31i amended payments; " + _PAGE3, signed=" ".join(f"b{n}{c}" for n in (7, 8, 9, 11, 12, 16) for c in "ab"),
       filing_status=REQUIRED, full_year_nonresident=False, reciprocal_state_wages_only=False, itemized=False, family_size_count=1, use_tax_reviewed=False,
       schedule_p_total="0")
def compute_740np(l, filing_status, full_year_nonresident, reciprocal_state_wages_only, itemized, family_size_count, use_tax_reviewed, schedule_p_total):
    """Section B (page 4) lines are b1a to b34. A resident of IL, IN, MI, OH, VA, WV or WI with only Kentucky wages files 740-NP-R."""
    require_state_package("KY")
    p = "Kentucky Form 740-NP"
    if filing_status not in STATUSES:
        raise refuse('State KY Schedules', 'n/a', f"{p} filing status must be one of {', '.join(STATUSES)}.", f"{p} filing status must be one of {', '.join(STATUSES)}.")
    if reciprocal_state_wages_only:
        raise refuse('State KY Schedules', 'n/a', f"{p}: a resident of a reciprocal state with only Kentucky wages files Form 740-NP-R instead.", f"{p}: a resident of a reciprocal state with only Kentucky wages files Form 740-NP-R instead.")
    limit = EXCLUSION * (2 if filing_status == "mfj" else 1)
    if l["x10"] > l["b10b"]:
        raise refuse('State KY Schedules', '10b', f"{p} line 10b pension exclusion cannot be more than the Kentucky pension income on line 10a.", f"{p} line 10b pension exclusion cannot be more than the Kentucky pension income on line 10a.")
    if l["x10"] > limit:
        schedule_p = whole(money(schedule_p_total if schedule_p_total not in (None, "") else "0"))
        if schedule_p != l["x10"]:
            raise refuse('State KY Schedules', '10b', f"{p} line 10b pension exclusion is over ${limit:,}. Compute Schedule P and enter its line 4 total as schedule_p_total.", f"{p} line 10b pension exclusion is over ${limit:,}. Compute Schedule P and enter its line 4 total as schedule_p_total.")
    for c in "ab":
        value = lambda n: l.get(f"b{n}{c}", ZERO)
        l["b17" + c] = sum((value(n) for n in range(1, 17)), ZERO) - (l["x10"] if c == "b" else ZERO)
        l["b32" + c] = sum((value(n) for n in range(18, 32)), ZERO)
        l["b33" + c] = l["b17" + c] - l["b32" + c]
    l["b34"] = l["7"] = (ratio(l["b33b"], l["b33a"], 4) * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if l["b33a"] <= 0 < l["b33b"]:
        l["b34"] = l["7"] = Decimal("100.00")
    l["8"], l["9"] = l["b33a"], l["b33b"]
    if l["11"] and not itemized:
        raise refuse('State KY Schedules', '11', f"{p} line 11: mark that you itemize, or leave the deductions blank for the standard deduction.", f"{p} line 11: mark that you itemize, or leave the deductions blank for the standard deduction.")
    if itemized:
        l["12"] = whole(l["11"] * l["7"] / 100)
    else:
        l["10"] = STANDARD
    l["13"] = max(ZERO, l["9"] - (l["12"] if itemized else STANDARD))
    l["14"] = whole(l["13"] * RATE) + l["o"]
    l["16"] = max(ZERO, l["14"] - l["15"])
    l["18"] = whole(l["17"] * l["7"] / 100)
    l["19"] = max(ZERO, l["16"] - l["18"])
    if l["f"] and full_year_nonresident:
        raise refuse('State KY Schedules', '24', f"{p} line 24 child care credit is not allowed to a full-year nonresident.", f"{p} line 24 child care credit is not allowed to a full-year nonresident.")
    if l["r"] > l["e"]:
        raise refuse('State KY Schedules', '24', f"{p} line 24: expenses paid while a resident cannot be more than all the expenses.", f"{p} line 24: expenses paid while a resident cannot be more than all the expenses.")
    l["24"] = whole(l["f"] * ratio(l["r"], l["e"], 2) * Decimal("0.20"))
    modified = modified_gross_income(l["8"], l["9"], exempt_interest=l["m"], lump_sum=l["w"])
    _page_2(l, p, use_tax_reviewed, family_size_decimal(modified, _family(p, family_size_count)), ["31" + c for c in "abcdefghi"])
