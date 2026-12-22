"""Idaho 2025 Form 40 (full-year resident): lines 7-55.

Sources (pinned in data/id-2025-sources-sha256.json): forms_EFO00089.pdf (Form 40, EFO00089 03-02-2026) and
forms_EIN00046.pdf (2025 instructions, EIN00046 03-02-2026).
  9 = 7 + 8; 11 = 9 - 10; 15 = 13 - 14 (not below zero); 16 = standard deduction worksheet: $15,750 single/MFS,
  $31,500 joint/surviving spouse, $23,625 HOH; a dependent gets the smaller of that and earned income + $450
  ($1,350 when earned income is $900 or less); add $1,600 per age/blind box ($2,000 single or HOH).
  17 = 11 - larger of 15, 16; 19 = 17 - 18, not below zero; 20 (instructions "Line 20" worksheet) = 5.3% of
  line 19 less $4,811 ($9,622 joint, HOH, surviving spouse); 24 = smaller of $205 per child age 16 or under and
  line 20 - 21 - 22 - 23; 26 = 20 - 25, not below zero; 31 = $10 permanent building fund tax; 32 = 26..31;
  41 = 32 + donations; 43 = $155 per person qualifying all year, none if claimed as a dependent; 50 = 42..49;
  51 = 41 - 50; 54 = 51 + 52 - 53; 55 = 50 - 41 - 52. Rounding: whole dollars, under 50 cents down.
Refused: unreviewed input, part-year/nonresident (Form 43), unknown filing status, negative amounts other than
line 7, line 53 above lines 51 + 52.
Entered, not computed: lines 8, 10 (Form 39R), 13, 14, 18, 21-23, 27-30, donations, 42, 44-49, 52, 53, the
exemption from line 31 (public assistance, blind, below the filing threshold), and how many people qualify for the
food tax credit for the whole year. Not built: Form 39R, Form 44, part-month or actual-receipt food credit.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "Idaho Form 40"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_BASE = {"single": 15750, "mfj": 31500, "mfs": 15750, "hoh": 23625, "widowed": 31500}


def standard_deduction(*, filing_status, boxes=0, claimed_as_dependent=False, earned_income="0"):
    require_state_package("ID")
    status(_P, filing_status, STATUSES)
    count(_P, "line 12a/12b boxes", boxes, 4 if filing_status == "mfj" else 2)
    d = Decimal(_BASE[filing_status])
    if claimed_as_dependent:
        earned = nonneg(_P, "earned income", earned_income)
        d = min(d, earned + 450 if earned > 900 else Decimal(1350))
    return d + boxes * Decimal(2000 if filing_status in ("single", "hoh") else 1600)


def tax_worksheet(*, filing_status, taxable_income):
    require_state_package("ID")
    status(_P, filing_status, STATUSES)
    floor = 4811 if filing_status in ("single", "mfs") else 9622
    return whole(max(ZERO, nonneg(_P, "line 19", taxable_income) - floor) * Decimal("0.053"))


def compute_id40(*, filing_status, federal_agi, additions="0", subtractions="0", itemized="0", itemized_salt="0",
                 boxes=0, claimed_as_dependent=False, earned_income="0", qbi_and_1a="0", other_state_credit="0",
                 credits_39r="0", business_credits="0", children_16_or_under=0, fuels_tax="0", use_tax="0",
                 recapture="0", qie_recapture="0", building_fund_exempt=False, donations="0", parental_choice="0",
                 food_credit_people=0, home_care_credit="0", fuel_refund="0", withholding="0",
                 estimated_payments="0", entity_payments="0", other_payments="0", penalty_interest="0",
                 prior_year_credit="0", part_year_or_nonresident=False, reviewed=False):
    require_state_package("ID")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"7": signed(federal_agi), "8": n("8", additions), "10": n("10", subtractions)}
    l["9"] = l["7"] + l["8"]
    l["11"] = l["9"] - l["10"]
    l["13"], l["14"] = n("13", itemized), n("14", itemized_salt)
    l["15"] = max(ZERO, l["13"] - l["14"])
    l["16"] = standard_deduction(filing_status=filing_status, boxes=boxes, claimed_as_dependent=claimed_as_dependent,
                                 earned_income=earned_income)
    l["17"] = max(ZERO, l["11"] - max(l["15"], l["16"]))
    l["18"] = n("18", qbi_and_1a)
    l["19"] = max(ZERO, l["17"] - l["18"])
    l["20"] = tax_worksheet(filing_status=filing_status, taxable_income=str(l["19"]))
    l["21"], l["22"], l["23"] = n("21", other_state_credit), n("22", credits_39r), n("23", business_credits)
    kids = count(_P, "qualifying children", children_16_or_under)
    l["24"] = min(Decimal(205 * kids), max(ZERO, l["20"] - l["21"] - l["22"] - l["23"]))
    l["25"] = l["21"] + l["22"] + l["23"] + l["24"]
    l["26"] = max(ZERO, l["20"] - l["25"])
    for line, value in (("27", fuels_tax), ("28", use_tax), ("29", recapture), ("30", qie_recapture)):
        l[line] = n(line, value)
    l["31"] = ZERO if building_fund_exempt else Decimal(10)
    l["32"] = sum((l[str(i)] for i in range(26, 32)), ZERO)
    l["41"] = l["32"] + n("33-40", donations)
    people = count(_P, "food credit people", food_credit_people)
    if claimed_as_dependent and people:
        raise ValueError(f"{_P} line 43 food tax credit is not allowed to a claimed dependent.")
    l["42"], l["43"] = n("42", parental_choice), Decimal(155 * people)
    for line, value in (("44", home_care_credit), ("45", fuel_refund), ("46", withholding),
                        ("47", estimated_payments), ("48", entity_payments), ("49", other_payments)):
        l[line] = n(line, value)
    l["50"] = sum((l[str(i)] for i in range(42, 50)), ZERO)
    l["51"] = max(ZERO, l["41"] - l["50"])
    l["52"], l["53"] = n("52", penalty_interest), n("53", prior_year_credit)
    if l["53"] > l["51"] + l["52"]:
        raise ValueError(f"{_P} line 53 cannot exceed lines 51 plus 52.")
    net = l["41"] + l["52"] - l["50"]
    l["54"] = max(ZERO, net - l["53"])
    l["55"] = max(ZERO, -net)
    return l
