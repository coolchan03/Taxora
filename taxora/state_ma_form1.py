"""Massachusetts 2025 Form 1 (full-year resident): lines 2-55.

Sources (pinned in data/ma-2025-sources-sha256.json): 2025 Form 1 and the 2025 Form 1 instructions (marked
"Revised August 4, 2026"; a revision of the 2025 booklet).
  2: $4,400 single/MFS, $6,800 HOH, $8,800 joint; $1,000 per dependent, $1,700 per age-65 and $2,200 per blind box;
  10 = 3..9; 11 = up to $2,000 each; 14 = half of rent, up to $4,000 ($2,000 MFS); 17, 19 floor at zero;
  21 = 19 + 20; 22 = tax table to $24,000 (tax at 5% of the middle of each $50 row, $1 for $10-50, zero under
  $10), 5% above; 23 = 8.5% and 12% income; 4% surtax on taxable income over $1,083,150;
  No Tax Status (line 27): AGI worksheet line 7 not above $8,000 single, $14,400 HOH or $16,400 joint plus $1,000
  per dependent (none for MFS); Limited Income Credit (29): AGI up to $14,000 single, $25,200 HOH or $28,700 joint
  plus $1,750 per dependent; tax less 10% of AGI above the No Tax Status amount; 43 = 40% of federal EIC;
  46 = $440 per qualifying person (not MFS); 37, 48, 51, 52-55 as printed. Whole dollars, 50 cents up.
Refused: unreviewed input, part-year/nonresident (Form 1-NR/PY), unknown status, negative amounts (line 10 losses
in lines 6, 7 excepted), exemptions above line 17 when there is other taxable income (excess exemption
worksheets), EIC on MFS without the exception, line 53 above line 52.
Entered, not computed: 6-9, the AGI worksheet line 7, 15, 20, the Schedule B and D incomes and line 24 tax, 25, 26,
30, 31, 33-36, 38-42, 44, 47, 49, 50. The optional 5.85% rate, penalties and interest, and Schedule HC are not
built.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "Massachusetts Form 1"
STATUSES = ("single", "mfj", "mfs", "hoh")
_PERSONAL = {"single": 4400, "mfs": 4400, "hoh": 6800, "mfj": 8800}
_NTS = {"single": (8000, 0, 14000, 0), "hoh": (14400, 1000, 25200, 1750), "mfj": (16400, 1000, 28700, 1750)}


def tax_on_5_percent_income(taxable_income):
    require_state_package("MA")
    t = nonneg(_P, "line 21", taxable_income)
    if t > 24000:
        return whole(t * Decimal("0.05"))
    if t < 10:
        return ZERO
    if t <= 50:
        return Decimal(1)
    return whole(((int(t) - 1) // 50 * 50 + Decimal(25)) * Decimal("0.05"))


def no_tax_status_and_limit(*, filing_status, ma_agi, dependents=0):
    """Return (qualifies for No Tax Status, the NTS amount, the limited income ceiling)."""
    require_state_package("MA")
    status(_P, filing_status, STATUSES)
    d = count(_P, "dependents", dependents)
    if filing_status == "mfs":
        return False, None, None
    base, per, ceiling, per_ceiling = _NTS[filing_status]
    floor = Decimal(base + per * d)
    return signed(ma_agi) <= floor, floor, Decimal(ceiling + per_ceiling * d)


def compute_ma1(*, filing_status, ma_agi, wages="0", pensions="0", bank_interest="0", business_income="0",
                farm_income="0", rental_pte_income="0", unemployment="0", lottery="0", other_income="0",
                retirement_paid="0", spouse_retirement_paid="0", rent_paid="0", other_deductions="0", dependents=0,
                age_65_boxes=0, blind_boxes=0, medical_exemption="0", adoption_exemption="0",
                interest_dividends="0", income_8_5="0", income_12="0", long_term_gain_income="0",
                long_term_gain_tax="0", recapture="0", installment_tax="0", other_state_credit="0",
                other_credits="0", contributions="0", use_tax="0", health_penalty="0", amended_overpayment="0",
                withholding="0", prior_overpayment="0", estimated_payments="0", extension_payment="0",
                amended_paid="0", federal_eic="0", mfs_eic_exception=False, circuit_breaker="0",
                child_family_persons=0, other_refundable="0", excess_pfml="0", real_estate_withholding="0",
                apply_to_estimates="0", part_year_or_nonresident=False, reviewed=False):
    require_state_package("MA")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    people = 2 if filing_status == "mfj" else 1
    deps = count(_P, "line 2b dependents", dependents)
    l = {"2a": Decimal(_PERSONAL[filing_status]), "2b": Decimal(1000 * deps),
         "2c": Decimal(1700 * count(_P, "line 2c boxes", age_65_boxes, people)),
         "2d": Decimal(2200 * count(_P, "line 2d boxes", blind_boxes, people)),
         "2e": n("2e", medical_exemption), "2f": n("2f", adoption_exemption)}
    l["2g"] = sum((l[k] for k in ("2a", "2b", "2c", "2d", "2e", "2f")), ZERO)
    l["3"], l["4"], l["5"] = n("3", wages), n("4", pensions), n("5", bank_interest)
    l["6a"], l["6b"], l["7"] = signed(business_income), signed(farm_income), signed(rental_pte_income)
    l["8a"], l["8b"], l["9"] = n("8a", unemployment), n("8b", lottery), n("9", other_income)
    l["10"] = sum((l[k] for k in ("3", "4", "5", "6a", "6b", "7", "8a", "8b", "9")), ZERO)
    l["11a"] = min(n("11a", retirement_paid), Decimal(2000))
    l["11b"] = min(n("11b", spouse_retirement_paid), Decimal(2000))
    if l["11b"] and filing_status != "mfj":
        raise ValueError(f"{_P} line 11b is only for a joint return.")
    l["14"] = min(whole(n("14a", rent_paid) / 2), Decimal(2000 if filing_status == "mfs" else 4000))
    l["15"] = n("15", other_deductions)
    l["16"] = l["11a"] + l["11b"] + l["14"] + l["15"]
    l["17"] = max(ZERO, l["10"] - l["16"])
    l["18"] = l["2g"]
    l["19"] = max(ZERO, l["17"] - l["18"])
    l["20"] = n("20", interest_dividends)
    i85, i12, ltcg = n("23a", income_8_5), n("23b", income_12), n("24 income", long_term_gain_income)
    l["24"] = n("24", long_term_gain_tax)
    if l["18"] > l["17"] and (l["20"] or i85 or i12 or ltcg or l["24"]):
        raise ValueError(f"{_P} excess exemptions against other income are not supported.")
    l["21"] = l["19"] + l["20"]
    l["22"] = tax_on_5_percent_income(str(l["21"]))
    l["23"] = whole(i85 * Decimal("0.085")) + whole(i12 * Decimal("0.12"))
    l["25"], l["26"] = n("25", recapture), n("26", installment_tax)
    l["28a"] = l["22"] + l["23"] + l["24"] + l["25"] + l["26"]
    taxable = l["21"] + i85 + i12 + ltcg
    l["28b"] = whole(max(ZERO, taxable - 1083150) * Decimal("0.04"))
    l["28"] = l["28a"] + l["28b"]
    qualifies, floor, ceiling = no_tax_status_and_limit(filing_status=filing_status, ma_agi=ma_agi, dependents=deps)
    agi = signed(ma_agi)
    l["27"] = qualifies
    l["29"], l["30"], l["31"] = ZERO, n("30", other_state_credit), n("31", other_credits)
    if qualifies:
        l["28"] = l["25"] + l["26"]
        l["30"] = ZERO
    elif floor is not None and agi <= ceiling:
        base = l["28"] - l["25"] - l["26"]
        l["29"] = max(ZERO, base - whole((agi - floor) * Decimal("0.10")))
    l["32"] = max(ZERO, l["28"] - l["29"] - l["30"] - l["31"])
    for line, value in (("33", contributions), ("34", use_tax), ("35", health_penalty),
                        ("36", amended_overpayment)):
        l[line] = n(line, value)
    l["37"] = l["32"] + l["33"] + l["34"] + l["35"] + l["36"]
    for line, value in (("38", withholding), ("39", prior_overpayment), ("40", estimated_payments),
                        ("41", extension_payment), ("42", amended_paid), ("44", circuit_breaker),
                        ("47", other_refundable), ("49", excess_pfml), ("50", real_estate_withholding)):
        l[line] = n(line, value)
    eic = n("43b", federal_eic)
    if eic and filing_status == "mfs" and not mfs_eic_exception:
        raise ValueError(f"{_P} line 43 is not allowed for married filing separately without the exception.")
    l["43"] = whole(eic * Decimal("0.40"))
    persons = count(_P, "line 46 persons", child_family_persons)
    if persons and filing_status == "mfs":
        raise ValueError(f"{_P} line 46 is not allowed for married filing separately.")
    l["46"] = Decimal(440 * persons)
    l["48"] = l["43"] + l["44"] + l["46"] + l["47"]
    l["51"] = sum((l[k] for k in ("38", "39", "40", "41", "42", "48", "49", "50")), ZERO)
    l["52"], l["55"] = max(ZERO, l["51"] - l["37"]), max(ZERO, l["37"] - l["51"])
    l["53"] = n("53", apply_to_estimates)
    if l["53"] > l["52"]:
        raise ValueError(f"{_P} line 53 cannot exceed the line 52 overpayment.")
    l["54"] = l["52"] - l["53"]
    return l
