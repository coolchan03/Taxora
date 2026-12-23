"""New Jersey 2025 Form NJ-1040NR (nonresident and part-year nonresident): lines 15-64.

Sources (pinned in data/nj-2025-sources-sha256.json): 1040nr.pdf and 1040nri.pdf (2025 NJ-1040NR and instructions).
  Column A is income from everywhere, column B New Jersey sources while a nonresident. 27 = lines 15-26; 28a (column A
  only) is the pension exclusion; 29 = 27 - 28c; 30 = $1,000 per self, spouse, age 65, blind or disabled box and college
  dependent, $6,000 per veteran, $1,500 per dependent, prorated by months as a nonresident; 31 = medical over 2% of line
  29A plus MSA and self-employed health; 39 = 29A - 38; 40 = tax on line 39 (same table and rate schedules as NJ-1040),
  zero when line 29A is at or below $10,000 (single, MFS) or $20,000; 41 = 29B / 29A to four decimal places (may exceed
  1.0000); 42 = 40 x 41; 47 = 42 - 46; 49 = 47 + 48. Whole dollars, 50 cents up.
Reading: "carry your result to four decimal places" is applied to the ratio (0.7500 = 75.00%).
Refused: unreviewed input, unknown status, negative amounts, a column B entry for a line not on the form, months outside
1-12, line 62 above the line 59 overpayment.
Entered, not computed: income lines by column, 28b, lines 31-37c other than medical, 43-45, 48, 50-56, 60-61F. Deductions
and credits for part-year nonresidents must be entered already prorated, except line 30.
Not built: Parts II and III allocation worksheets, Schedules NJ-BUS, NJ-NR-A, Form NJ-2210NR.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, status, whole
from taxora.release_scope import require_state_package
from taxora.state_nj_nj1040 import STATUSES, pension_exclusion, tax_on_taxable_income

_P = "New Jersey NJ-1040NR"
INCOME_LINES = ("15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26")


def compute_1040nr(*, filing_status, income_everywhere, income_new_jersey, months_nonresident=12,
                   pension_exclusion_eligible=False, other_retirement_a="0", other_retirement_b="0",
                   age_65_count=0, blind_disabled_count=0, veteran_count=0, dependents=0, college_dependents=0,
                   medical_expenses="0", msa="0", se_health="0", alimony_paid="0", other_deductions="0",
                   credits="0", estimate_interest="0", withholding="0", estimated_payments="0",
                   other_payments="0", apply_to_next_year="0", donations="0", reviewed=False):
    require_state_package("NJ")
    gate_inputs(_P, reviewed, False)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    for column in (income_everywhere, income_new_jersey):
        unknown = sorted(set(column) - set(INCOME_LINES))
        if unknown:
            raise ValueError(f"{_P} has no income line {', '.join(unknown)}.")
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
    l["28a"] = pension_exclusion(filing_status=filing_status, total_income=str(l["27A"]),
                                 pension_income=str(l["22A"])) if pension_exclusion_eligible else ZERO
    l["28cA"] = l["28a"] + n("28bA", other_retirement_a)
    l["28cB"] = n("28bB", other_retirement_b)
    l["29A"], l["29B"] = max(ZERO, l["27A"] - l["28cA"]), max(ZERO, l["27B"] - l["28cB"])
    exemptions = (1000 * (people + count(_P, "age 65 boxes", age_65_count, people)
                          + count(_P, "blind or disabled boxes", blind_disabled_count, people)
                          + count(_P, "college dependents", college_dependents, deps))
                  + 6000 * count(_P, "veterans", veteran_count, people) + 1500 * deps)
    l["30"] = whole(Decimal(exemptions) * months / 12)
    l["31"] = (max(ZERO, n("31", medical_expenses) - whole(l["29A"] * Decimal("0.02"))) + n("31 MSA", msa)
               + n("31 health insurance", se_health))
    l["32"], l["33-37c"] = n("32", alimony_paid), n("33-37c", other_deductions)
    l["38"] = l["30"] + l["31"] + l["32"] + l["33-37c"]
    threshold = 10000 if filing_status in ("single", "mfs") else 20000
    under = l["29A"] <= threshold
    l["39"] = ZERO if under else max(ZERO, l["29A"] - l["38"])
    l["40"] = ZERO if under else tax_on_taxable_income(filing_status=filing_status, taxable_income=str(l["39"]))
    l["41"] = ((l["29B"] / l["29A"]).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP) if l["29A"]
               else Decimal("0.0000"))
    l["42"] = whole(l["40"] * l["41"])
    l["46"] = n("43-45", credits)
    l["47"] = max(ZERO, l["42"] - l["46"])
    l["48"] = n("48", estimate_interest)
    l["49"] = l["47"] + l["48"]
    l["57"] = n("50", withholding) + n("51", estimated_payments) + n("52-56", other_payments)
    l["58"], l["59"] = max(ZERO, l["49"] - l["57"]), max(ZERO, l["57"] - l["49"])
    l["60"], l["61"] = n("60", apply_to_next_year), n("61", donations)
    l["62"] = l["60"] + l["61"]
    if l["60"] > l["59"] or (not l["58"] and l["62"] > l["59"]):
        raise ValueError(f"{_P} line 62 cannot exceed the line 59 overpayment.")
    l["63"] = l["58"] + l["62"] if l["58"] else ZERO
    l["64"] = ZERO if l["58"] else l["59"] - l["62"]
    return l
