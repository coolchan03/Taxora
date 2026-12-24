"""New Jersey 2025 Form NJ-1040NR (nonresident and part-year nonresident): lines 15-64.

Sources (pinned in data/nj-2025-sources-sha256.json): 1040nr.pdf and 1040nri.pdf (2025 NJ-1040NR and instructions).
  Column A is income from everywhere, column B New Jersey sources while a nonresident. 27 = lines 15-26; 28a (column A
  only) is the pension exclusion; 29 = 27 - 28c; 30 = $1,000 per self, spouse, age 65, blind or disabled box and college
  dependent, $6,000 per veteran, $1,500 per dependent, prorated by months as a nonresident; 31 = medical over 2% of line
  29A plus MSA and self-employed health; 39 = 29A - 38; 40 = tax on line 39 (same table and rate schedules as NJ-1040),
  zero when line 29A is at or below $10,000 (single, MFS) or $20,000; 41 = 29B / 29A to four decimal places (may exceed
  1.0000); 42 = 40 x 41; 47 = 42 - 46; 49 = 47 + 48. Whole dollars, 50 cents up.
Reading: "carry your result to four decimal places" is applied to the ratio (0.7500 = 75.00%).
75 = Part II wage allocation by days worked. Lines 22 and 25 have no column B on the form.
Refused: unreviewed input, unknown status, negative amounts, a column B entry for a line not on the form, months outside
1-12, line 62 above the line 59 overpayment.
Entered, not computed: income lines by column, 28b, lines 31-37c other than medical, 43-45, 48, 50-56, 60-61F. Deductions
and credits for part-year nonresidents must be entered already prorated, except line 30.
Schedules NJ-BUS-1 and NJ-BUS-2 give column A of lines 18, 20, 23, 24 and line 35 (state_nj_schedules).
Not built: Part III business allocation, NJ-NR-A. Line 48 is computed from Form NJ-2210NR (the NJ-2210 arithmetic,
state_nj_2210) when given as nj2210nr.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, detail, form_lines, gate_inputs, nonneg, status, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.state_nj_nj1040 import STATUSES, pension_exclusion, tax_on_taxable_income
from taxora.state_nj_schedules import business_schedules

_P = "New Jersey NJ-1040NR"
INCOME_LINES = ("15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26")
_NO_COLUMN_B = ("22", "25")
_INCOME = ("15 Wages; 16 Interest; 17 Dividends; 18 Business profits; 19 Gains on property; 20 Rents and royalties; 21 Gambling "
           "winnings; {}23 Partnership income; 24 S corporation income; {}26 Other")
ENTRY_TABLES = {
    "business_schedule": form_lines("1 Net profits from business; 2 Rents, royalties, patents; 3 Partnership income; 4 S corporation income;"
                                    " 5 Loss carryforward from 2024"),
    "income_everywhere": form_lines(_INCOME.format("22 Taxable pensions and IRAs; ", "25 Alimony received; ")),
    "income_new_jersey": form_lines(_INCOME.format("", "")),
    "other_deductions": form_lines("33 Conservation contribution; 34 Health enterprise zone; 35 Alternative business "
                                   "calculation; 36 Organ or bone marrow donation; 37a NJBEST; 37b NJCLASS; 37c Tuition"),
    "credits": form_lines("43 Sheltered workshop; 44 Gold Star counseling; 45 Employer of organ donor"),
    "other_payments": form_lines("52 Paid by partnerships; 53 Excess UI/WF/SWF; 54 Excess disability insurance; "
                                 "55 Excess family leave; 56 Pass-through business tax credit"),
    "donations": form_lines("61a Endangered Wildlife; 61b Children's Trust; 61c Vietnam Veterans' Memorial; "
                            "61d Breast Cancer Research; 61e U.S.S. New Jersey; 61f Designated fund"),
}
ENTRY_CAPTIONS = {
    "business_schedule": "Schedule NJ-BUS-1 (losses allowed): column A of lines 18, 20, 23, 24 and line 35",
    "income_everywhere": "Column A: income from everywhere", "income_new_jersey": "Column B: income from New Jersey sources",
    "withholding": "Line 50: New Jersey tax withheld", "estimated_payments": "Line 51: estimated payments",
    "months_nonresident": "Months as a nonresident", "other_deductions": "Lines 33-37c", "credits": "Lines 43-45",
    "other_payments": "Lines 52-56", "donations": "Lines 61A-61F",
}


def allocate_wages(*, wages, total_days=365, nonworking_days="0", days_outside_new_jersey="0", reviewed=False):
    """Part II, lines 69-75: wages earned inside New Jersey by days worked. Enter line 75 on line 15, column B."""
    require_state_package("NJ")
    gate_inputs(_P, reviewed, False)
    l = {"69": nonneg(_P, "line 69", wages), "70": Decimal(count(_P, "line 70", total_days, 366))}
    l["71"] = Decimal(count(_P, "line 71", nonworking_days, 366))
    l["72"] = l["70"] - l["71"]
    l["73"] = Decimal(count(_P, "line 73", days_outside_new_jersey, 366))
    l["74"] = l["72"] - l["73"]
    if l["72"] <= 0 or l["74"] < 0:
        raise ValueError(f"{_P} Part II days outside New Jersey cannot exceed the days worked.")
    l["75"] = whole(l["69"] * l["74"] / l["72"])
    return l


def compute_1040nr(*, filing_status, income_everywhere, income_new_jersey, months_nonresident=12,
                   pension_exclusion_eligible=False, other_retirement_a="0", other_retirement_b="0",
                   age_65_count=0, blind_disabled_count=0, veteran_count=0, dependents=0, college_dependents=0,
                   medical_expenses="0", msa="0", se_health="0", alimony_paid="0", other_deductions="0",
                   credits="0", estimate_interest="0", withholding="0", estimated_payments="0",
                   other_payments="0", apply_to_next_year="0", donations="0", whole_year_income=None, business_schedule=None,
                   nj2210nr=None, reviewed=False):
    require_state_package("NJ")
    gate_inputs(_P, reviewed, False)
    schedule = business_schedules(_P, business_schedule) if business_schedule else {}
    if schedule:
        if any(nonneg(_P, "line " + k, income_everywhere.get(k, "0")) for k in ("18", "20", "23", "24")):
            raise ValueError(f"{_P} enter Schedule NJ-BUS-1 or column A of lines 18, 20, 23 and 24, not both.")
        if not isinstance(other_deductions, dict) and money(other_deductions):
            raise ValueError(f"{_P} enter lines 33-37c one by one with Schedule NJ-BUS-1.")
        given = dict(other_deductions) if isinstance(other_deductions, dict) else {}
        if money(given.get("35") or "0"):
            raise ValueError(f"{_P} line 35 comes from Schedule NJ-BUS-2; do not enter it.")
        other_deductions = {**given, "35": str(schedule.get("w11", ZERO))}
        income_everywhere = {**income_everywhere, **{k: str(max(ZERO, schedule.get("x" + n, ZERO))) for n, k in zip("1234", ("18", "20", "23", "24"))}}
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    for column in (income_everywhere, income_new_jersey):
        unknown = sorted(set(column) - set(INCOME_LINES))
        if unknown:
            raise ValueError(f"{_P} has no income line {', '.join(unknown)}.")
    if any(nonneg(_P, "line " + k, income_new_jersey.get(k, "0")) for k in _NO_COLUMN_B):
        raise ValueError(f"{_P} lines 22 and 25 have no New Jersey column.")
    months = count(_P, "months as a nonresident", months_nonresident, 12)
    if not months:
        raise ValueError(f"{_P} months as a nonresident must be 1 to 12.")
    people = 2 if filing_status == "mfj" else 1
    deps = count(_P, "dependents", dependents)
    l = {}
    for k in INCOME_LINES:
        l[k + "A"] = n(k + "A", income_everywhere.get(k, "0"))
        l[k + "B"] = n(k + "B", income_new_jersey.get(k, "0"))
    for col in "AB":
        l["27" + col] = sum((l[k + col] for k in INCOME_LINES), ZERO)
    if months < 12 and whole_year_income is None:
        raise ValueError(f"{_P} part-year return needs income for the whole year.")
    year = l["27A"] if months == 12 else n("whole-year income", whole_year_income)
    l["28a"] = pension_exclusion(filing_status=filing_status, total_income=str(l["27A"]), pension_income=str(l["22A"]),
                                 months=months, whole_year_income=str(year)) if pension_exclusion_eligible else ZERO
    l["28bA"], l["28bB"] = n("28bA", other_retirement_a), n("28bB", other_retirement_b)
    l["28cA"], l["28cB"] = l["28a"] + l["28bA"], l["28bB"]
    l["29A"], l["29B"] = max(ZERO, l["27A"] - l["28cA"]), max(ZERO, l["27B"] - l["28cB"])
    exemptions = (1000 * (people + count(_P, "age 65 boxes", age_65_count, people)
                          + count(_P, "blind or disabled boxes", blind_disabled_count, people)
                          + count(_P, "college dependents", college_dependents, deps))
                  + 6000 * count(_P, "veterans", veteran_count, people) + 1500 * deps)
    l["30"] = whole(Decimal(exemptions) * months / 12)
    l["31"] = (max(ZERO, n("31", medical_expenses) - whole(l["29A"] * Decimal("0.02"))) + n("31 MSA", msa)
               + n("31 health insurance", se_health))
    l["32"], l["33-37c"] = n("32", alimony_paid), detail(
        _P, "33-37c", other_deductions, ("33", "34", "35", "36", "37a", "37b", "37c"), l)
    l["38"] = l["30"] + l["31"] + l["32"] + l["33-37c"]
    threshold = 10000 if filing_status in ("single", "mfs") else 20000
    under = (l["29A"] if months == 12 else year) <= threshold
    l["39"] = ZERO if under else max(ZERO, l["29A"] - l["38"])
    l["40"] = ZERO if under else tax_on_taxable_income(filing_status=filing_status, taxable_income=str(l["39"]))
    l["41"] = ((l["29B"] / l["29A"]).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP) if l["29A"]
               else Decimal("0.0000"))
    l["41-percent"] = f"{l['41'] * 100:.2f}"
    l["42"] = whole(l["40"] * l["41"])
    l["46"] = detail(_P, "43-45", credits, ("43", "44", "45"), l)
    l["47"] = max(ZERO, l["42"] - l["46"])
    l["48"] = n("48", estimate_interest)
    l["49"] = l["47"] + l["48"]
    l["50"], l["51"] = n("50", withholding), n("51", estimated_payments)
    l["57"] = l["50"] + l["51"] + detail(_P, "52-56", other_payments, ("52", "53", "54", "55", "56"), l)
    if nj2210nr is not None:
        from taxora.state_nj_2210 import compute_nj2210
        given = {**nj2210nr}
        if set(given) & {"line1", "line2"}:
            raise ValueError("New Jersey NJ-2210NR takes its tax and payments from this NJ-1040NR.")
        if l["48"]:
            raise ValueError(f"{_P} line 48: enter the interest or the NJ-2210NR, not both.")
        held = l["50"] + sum((l.get(k, ZERO) for k in ("52", "53", "54", "55", "56")), ZERO)
        l["nj2210nr"] = {**compute_nj2210(line1=l["47"], line2=held, **given), "form": "NJ-2210NR"}
        l["48"] = l["nj2210nr"]["penalty"]
        l["49"] = l["47"] + l["48"]
    l["58"], l["59"] = max(ZERO, l["49"] - l["57"]), max(ZERO, l["57"] - l["49"])
    l["60"], l["61"] = n("60", apply_to_next_year), detail(
        _P, "61", donations, tuple("61" + c for c in "abcdef"), l)
    l["62"] = l["60"] + l["61"]
    if l["60"] > l["59"] or (not l["58"] and l["62"] > l["59"]):
        raise ValueError(f"{_P} line 62 cannot exceed the line 59 overpayment.")
    l["63"] = l["58"] + l["62"] if l["58"] else ZERO
    l["64"] = ZERO if l["58"] else l["59"] - l["62"]
    if schedule:
        l["schedule_bus"] = schedule
    return l


from taxora.state_nj_nj1040 import ENTRY_TABLES as _NJ1040_TABLES  # noqa: E402

ENTRY_TABLES = {**ENTRY_TABLES, "nj2210nr": _NJ1040_TABLES["nj2210"]}
