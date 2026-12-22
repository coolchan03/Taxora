"""New Jersey 2025 Form NJ-1040 (full-year resident): lines 6-80.

Sources (pinned in data/nj-2025-sources-sha256.json): 1040.pdf (2025 NJ-1040) and 1040i.pdf (2025 booklet).
  13 = $1,000 per self/spouse, age 65, blind or disabled box, $6,000 per veteran, $1,500 per dependent, $1,000 per
  college dependent; 27 = 15, 16a, 17-20a, 21-26 (category losses make no entry); 28a = smaller of line 20a and the
  pension table (age 62+/disabled, line 27 up to $150,000); 29 = 27 - 28c; 31 = medical over 2% of line 29 plus MSA
  and self-employed health (Worksheet F); 39 = 29 - 38, not below zero; 41/56 = Worksheet H (deduction up to
  $15,000, $7,500 MFS, when it saves $50, $25 MFS, else a $50/$25 credit); 43 = tax table under $100,000 (middle of
  each $50 row) and rate schedules page 63 from $100,000; no tax when line 29 is at or below $10,000 (single, MFS)
  or $20,000; 58 = 40% of federal EIC, or $260 under the age exception; 64 = Worksheet J; 65 = child tax credit for
  children 5 and under. Whole dollars, 50 cents up.
Refused: unreviewed input, part-year/nonresident (NJ-1040NR), unknown status, negative amounts, property taxes
together with an other-jurisdiction credit (Worksheet I / Schedule NJ-COJ), child credits on MFS, line 69-77 above
line 68.
Entered, not computed: income lines 15-26, 28b, 32-37c, 40a, property-tax eligibility (booklet page 25), 44, 46-48,
51, 52, 53c, 55, 57, 59-63. Not built: Schedules NJ-BUS, NJ-DOP, NJ-COJ, NJ-HCC.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, status, whole
from taxora.release_scope import require_state_package

_P = "New Jersey NJ-1040"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_A = ((0, "0.014", "0"), (20000, "0.0175", "70"), (35000, "0.035", "682.50"), (40000, "0.05525", "1492.50"),
      (75000, "0.0637", "2126.25"), (500000, "0.0897", "15126.25"), (1000000, "0.1075", "32926.25"))
_B = ((0, "0.014", "0"), (20000, "0.0175", "70"), (50000, "0.0245", "420"), (70000, "0.035", "1154.50"),
      (80000, "0.05525", "2775"), (150000, "0.0637", "4042.50"), (500000, "0.0897", "17042.50"),
      (1000000, "0.1075", "34842.50"))


def tax_on_taxable_income(*, filing_status, taxable_income):
    require_state_package("NJ")
    status(_P, filing_status, STATUSES)
    t = nonneg(_P, "line 42", taxable_income)
    x = t if t >= 100000 else Decimal(int(t) // 50 * 50 + 25)
    for over, rate, subtract in reversed(_A if filing_status in ("single", "mfs") else _B):
        if x > over:
            return whole(x * Decimal(rate) - Decimal(subtract))
    return ZERO


def pension_exclusion(*, filing_status, total_income, pension_income):
    """Line 28a for a taxpayer who is 62 or older or disabled."""
    require_state_package("NJ")
    status(_P, filing_status, STATUSES)
    income, pension = nonneg(_P, "line 27", total_income), nonneg(_P, "line 20a", pension_income)
    group = 0 if filing_status == "mfj" else 2 if filing_status == "mfs" else 1
    if income > 150000:
        return ZERO
    if income <= 100000:
        return min(pension, Decimal((100000, 75000, 50000)[group]))
    share = (("0.50", "0.375", "0.25") if income <= 125000 else ("0.25", "0.1875", "0.125"))[group]
    return whole(pension * Decimal(share))


def compute_nj1040(*, filing_status, wages="0", interest="0", dividends="0", business="0", property_gains="0",
                   pensions="0", partnership="0", s_corp="0", rents="0", gambling="0", alimony_received="0",
                   other_income="0", pension_exclusion_eligible=False, other_retirement_exclusion="0",
                   age_65_count=0, blind_disabled_count=0, veteran_count=0, dependent_children=0,
                   other_dependents=0, college_dependents=0, medical_expenses="0", msa="0", se_health="0",
                   alimony_paid="0", other_deductions="0", property_taxes="0", property_tax_eligible=False,
                   other_state_credit="0", other_nonrefundable="0", use_tax="0", estimate_interest="0",
                   shared_responsibility="0", withholding="0", estimated_payments="0", federal_eic="0",
                   eic_age_exception=False, other_refundable="0", federal_care_credit="0", children_5_or_under=0,
                   apply_to_estimates="0", donations="0", part_year_or_nonresident=False, reviewed=False):
    require_state_package("NJ")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    mfs, joint = filing_status == "mfs", filing_status == "mfj"
    people = 2 if joint else 1
    kids = count(_P, "line 10", dependent_children)
    others = count(_P, "line 11", other_dependents)
    l = {"13": Decimal(1000 * people
                       + 1000 * count(_P, "line 7", age_65_count, people)
                       + 1000 * count(_P, "line 8", blind_disabled_count, people)
                       + 6000 * count(_P, "line 9", veteran_count, people)
                       + 1500 * (kids + others)
                       + 1000 * count(_P, "line 12", college_dependents, kids + others))}
    for line, value in (("15", wages), ("16a", interest), ("17", dividends), ("18", business),
                        ("19", property_gains), ("20a", pensions), ("21", partnership), ("22", s_corp),
                        ("23", rents), ("24", gambling), ("25", alimony_received), ("26", other_income)):
        l[line] = n(line, value)
    l["27"] = sum((l[k] for k in ("15", "16a", "17", "18", "19", "20a", "21", "22", "23", "24", "25", "26")), ZERO)
    l["28a"] = pension_exclusion(filing_status=filing_status, total_income=str(l["27"]),
                                 pension_income=str(l["20a"])) if pension_exclusion_eligible else ZERO
    l["28b"] = n("28b", other_retirement_exclusion)
    l["28c"] = l["28a"] + l["28b"]
    l["29"] = max(ZERO, l["27"] - l["28c"])
    l["30"] = l["13"]
    l["31"] = max(ZERO, n("31", medical_expenses) - whole(l["29"] * Decimal("0.02"))) + n("31 MSA", msa) \
        + n("31 health insurance", se_health)
    l["32"], l["33-37c"] = n("32", alimony_paid), n("33-37c", other_deductions)
    l["38"] = l["30"] + l["31"] + l["32"] + l["33-37c"]
    l["39"] = max(ZERO, l["29"] - l["38"])
    under = l["29"] <= (10000 if filing_status in ("single", "mfs") else 20000)
    l["40a"], l["44"] = n("40a", property_taxes), n("44", other_state_credit)
    if l["40a"] and l["44"]:
        raise ValueError(f"{_P} property tax with an other-jurisdiction credit (Worksheet I) is not supported.")
    l["41"] = l["56"] = ZERO
    tax = lambda amount: ZERO if under else tax_on_taxable_income(filing_status=filing_status,
                                                                  taxable_income=str(amount))
    if property_tax_eligible and not under:
        deduction = min(l["40a"], Decimal(7500 if mfs else 15000))
        if tax(l["39"]) - tax(max(ZERO, l["39"] - deduction)) >= (25 if mfs else 50):
            l["41"] = deduction
        else:
            l["56"] = Decimal(25 if mfs else 50)
    l["42"] = max(ZERO, l["39"] - l["41"])
    l["43"] = tax(l["42"])
    l["45"] = max(ZERO, l["43"] - l["44"])
    l["49"] = n("46-48", other_nonrefundable)
    l["50"] = max(ZERO, l["45"] - l["49"])
    l["51"], l["52"] = n("51", use_tax), n("52", estimate_interest)
    l["53c"] = n("53c", shared_responsibility)
    l["54"] = l["50"] + l["51"] + l["52"] + l["53c"]
    l["55"], l["57"] = n("55", withholding), n("57", estimated_payments)
    eic = n("58 federal EIC", federal_eic)
    if eic and eic_age_exception:
        raise ValueError(f"{_P} line 58 age exception applies only without a federal EIC.")
    l["58"] = Decimal(260) if eic_age_exception else whole(eic * Decimal("0.40"))
    l["59-63"] = n("59-63", other_refundable)
    care = n("64 federal credit", federal_care_credit)
    young = count(_P, "line 65 children", children_5_or_under, kids + others)
    if mfs and (care or young or eic_age_exception):
        raise ValueError(f"{_P} these credits on a married separate return are not supported.")
    t = l["42"]
    share = next((s for top, s in ((30000, "0.5"), (60000, "0.4"), (90000, "0.3"), (120000, "0.2"), (150000, "0.1"))
                  if t <= top), "0")
    l["64"] = whole(care * Decimal(share))
    each = next((a for top, a in ((30000, 1000), (40000, 800), (50000, 600), (60000, 400), (80000, 200)) if t <= top), 0)
    l["65"] = Decimal(each * young)
    l["66"] = sum((l[k] for k in ("55", "56", "57", "58", "59-63", "64", "65")), ZERO)
    l["67"], l["68"] = max(ZERO, l["54"] - l["66"]), max(ZERO, l["66"] - l["54"])
    credit, gifts = n("69", apply_to_estimates), n("70-77", donations)
    l["78"] = credit + gifts
    if (l["68"] or not l["67"]) and l["78"] > l["68"]:
        raise ValueError(f"{_P} line 78 cannot exceed the line 68 overpayment.")
    if l["67"] and credit:
        raise ValueError(f"{_P} line 69 needs an overpayment.")
    l["79"] = l["67"] + l["78"] if l["67"] else ZERO
    l["80"] = l["68"] - l["78"] if l["68"] else ZERO
    return l
