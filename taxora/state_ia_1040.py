"""Iowa 2025 IA 1040 (full-year resident): lines 1a-37.

Sources (pinned in data/ia-2025-sources-sha256.json): IA 1040 (41-001, media/4400), 2025 expanded instructions
(media/4435) and the 2025 Income Tax Reduction Worksheet 41-146 (media/4387).
  Step 3: $40 per personal credit (2 for joint or HOH), $20 per age-65/blind box, $40 per dependent.
  4 = 2 + 3, floored at zero for tax; 5 = 3.8% of line 4, or the alternate tax (all but single: 4.3% of worksheet
  line 1g less $13,500, $32,000 when 65 or older; married separate prorated to the nearest tenth of a percent).
  Low-income exemption (instructions, Line 4): single not claimed $9,000 ($24,000 at 65); claimed dependent: line 4
  under $5,000; separate: own total $9,000 and combined $13,500; others $13,500 ($32,000 at 65), not a dependent.
  Worksheet line 1g = line 4 + deduction (line 1d, limited to line 1c) + 1f + 1e + NOL carryover + lump sum.
  9 = 25% of up to $2,000 per dependent of tuition and textbooks; 11 = 8 + 9 + 10; 12 = 7 - 11, not below zero,
  then worksheet 41-146 for single non-dependents; 14, 16, 18 = balances; 19 = 18 x surtax rate; 20 = 18 + 19;
  22 = 20 + 21; 25 = 15% of the federal EITC; 30 = 23..29; 31a/34 = difference; 37 = 34 + 35 + 36.
  Rounding: under 50 cents drops.
Refused: unreviewed input, part-year/nonresident (IA 126), unknown status, negative amounts other than lines 1a,
1c, 2 and 3, a surtax rate outside 0-20%, line 33 above line 31a, penalties with an overpayment.
Entered, not computed: line 3 (Schedule 1), 6, 10, 15, 17, the line 19 rate (district table), 21, 23, 24, 26-29,
35, 36, the worksheet NOL carryover and lump sum. Not built: Schedule 1, IA 126, 130, 148.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.money import money
from taxora.release_scope import require_state_package

_P = "Iowa IA 1040"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
RATE = Decimal("0.038")


def tuition_credit(expenses=()):
    require_state_package("IA")
    spent = [nonneg(_P, "tuition expense", e) for e in expenses]
    return whole(sum((min(e, Decimal(2000)) for e in spent), ZERO) * Decimal("0.25"))


def compute_ia1040(*, filing_status, federal_agi, federal_taxable_income, deduction_1d="0", qbi_1e="0",
                   senior_1f="0", modifications="0", nol_carryover="0", lump_sum_income="0", aged_65=False,
                   age_blind_boxes=0, dependents=0, claimed_as_dependent=False, spouse_line4="0", spouse_total="0",
                   lump_sum_tax="0", tuition_expenses=(), volunteer_credit="0", out_of_state_credit="0",
                   other_credits="0", surtax_percent="0", contributions="0", fuel_credit="0", child_care_credit="0",
                   federal_eitc="0", other_refundable="0", composite_credit="0", withholding="0",
                   estimated_payments="0", apply_to_estimates="0", estimate_penalty="0", penalty_interest="0",
                   part_year_or_nonresident=False, reviewed=False):
    require_state_package("IA")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    couple = filing_status == "mfj"
    l = {"1c": signed(federal_agi), "1d": n("1d", deduction_1d), "1e": n("1e", qbi_1e), "1f": n("1f", senior_1f),
         "2": signed(federal_taxable_income), "3": signed(modifications)}
    l["4"] = max(ZERO, l["2"] + l["3"])
    total = l["4"] + min(l["1d"], max(ZERO, l["1c"])) + l["1f"] + l["1e"] + n("NOL", nol_carryover) \
        + n("lump sum", lump_sum_income)
    tax = whole(l["4"] * RATE)
    l["5"], l["alternate"], l["exempt"] = tax, False, False
    spouse4, spouse_g = n("spouse line 4", spouse_line4), n("spouse total", spouse_total)
    if filing_status == "single":
        exempt = l["4"] < 5000 if claimed_as_dependent else total <= (24000 if aged_65 else 9000)
    elif claimed_as_dependent:
        exempt = False
    elif filing_status == "mfs":
        exempt = total <= 9000 and total + spouse_g <= 13500
    else:
        exempt = total <= (32000 if aged_65 else 13500)
    if exempt:
        l["5"], l["exempt"] = ZERO, True
    elif filing_status != "single":
        limit = 32000 if aged_65 else 13500
        combined_g = total + (spouse_g if filing_status == "mfs" else 0)
        alternate = whole(max(ZERO, combined_g - limit) * Decimal("0.043"))
        regular = tax + (whole(spouse4 * RATE) if filing_status == "mfs" else 0)
        if alternate < regular:
            l["alternate"] = True
            if filing_status == "mfs":
                share = (total / combined_g).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
                l["5"] = whole(alternate * share)
            else:
                l["5"] = alternate
    l["6"] = n("6", lump_sum_tax)
    l["7"] = l["5"] + l["6"]
    people = 2 if filing_status in ("mfj", "hoh") else 1
    boxes = count(_P, "age/blind boxes", age_blind_boxes, 4 if couple else 2)
    l["8"] = Decimal(40 * people + 20 * boxes + 40 * count(_P, "dependents", dependents))
    l["9"] = tuition_credit(tuition_expenses)
    l["10"] = n("10", volunteer_credit)
    l["11"] = l["8"] + l["9"] + l["10"]
    l["12"] = max(ZERO, l["7"] - l["11"])
    if filing_status == "single" and not claimed_as_dependent and not l["exempt"]:
        l["12"] = min(l["12"], max(ZERO, total - (24000 if aged_65 else 9000)))
    l["14"] = l["12"]
    l["15"] = n("15", out_of_state_credit)
    l["16"] = max(ZERO, l["14"] - l["15"])
    l["17"] = n("17", other_credits)
    l["18"] = max(ZERO, l["16"] - l["17"])
    rate = money(surtax_percent)
    if not 0 <= rate <= 20:
        raise ValueError(f"{_P} line 19 surtax percent must be 0 to 20.")
    l["19"] = whole(l["18"] * rate / 100)
    l["20"] = l["18"] + l["19"]
    l["21"] = n("21", contributions)
    l["22"] = l["20"] + l["21"]
    l["23"], l["24"] = n("23", fuel_credit), n("24", child_care_credit)
    l["25"] = whole(n("25 federal EITC", federal_eitc) * Decimal("0.15"))
    for line, value in (("26", other_refundable), ("27", composite_credit), ("28", withholding),
                        ("29", estimated_payments)):
        l[line] = n(line, value)
    l["30"] = sum((l[str(i)] for i in range(23, 30)), ZERO)
    l["31a"], l["34"] = max(ZERO, l["30"] - l["22"]), max(ZERO, l["22"] - l["30"])
    l["33"] = n("33", apply_to_estimates)
    if l["33"] > l["31a"]:
        raise ValueError(f"{_P} line 33 cannot exceed the line 31a overpayment.")
    l["32"] = l["31a"] - l["33"]
    l["35"], l["36"] = n("35", estimate_penalty), n("36", penalty_interest)
    if l["31a"] and (l["35"] or l["36"]):
        raise ValueError(f"{_P} lines 35 and 36 with an overpayment are not supported.")
    l["37"] = l["34"] + l["35"] + l["36"]
    return l
