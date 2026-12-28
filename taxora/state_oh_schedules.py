"""Ohio 2025 schedules that go with the IT 1040: Adjustments, Business Income, IT NRC and IT RC.

Sources (pinned in data/oh-2025-sources-sha256.json): 1040-bundle.pdf, itnrc.pdf, itrc.pdf and it1040-booklet.pdf (pages 20-27, 35-40).
  Adjustments: 12 = 1 through 11 (IT 1040 line 2a); 47 = 13 through 46 (line 2b). Limits checked here: STABLE and 529 $4,000 per
  beneficiary per year (count entered), educator $300 per educator, medical savings $6,003 and organ donor $10,000 per taxpayer, pregnancy
  resource center $750 per taxpayer. Carryover of 529 or STABLE gifts above the yearly limit is entered as part of the same line.
  Business Income: 10 = 1 through 9; 11 to 16 as in state_oh_it1040.
  IT NRC Section I: 9 = 1 through 7 less 8 (column B); 15 = 10 through 13 less 14, part-year residents only; 17 = 9 + 15, not below zero;
  18 = 16 - 17, not below zero; 19 = 18 / 16, four digits without rounding, at most 1; 20 = 19 x Schedule of Credits line 37.
  Section II: 5 = line 22 column C when zero or less, else 22 less the business income deduction, not below zero.
  Section III (one business): factor weights 20% property, 20% payroll, 60% sales, ratios to six decimals; when a factor has no
  everywhere amount its weight is shared by the others in proportion (booklet page 37).
  IT RC: 1 and 2 = column totals; 4 = 1 / 3 cut to four digits; 5 = credits line 37 less 38; 7 = the smaller of 2 and 4 x 5.
Refused: unreviewed input, negative amounts outside the signed lines, amounts over the limits, Part B income for a nonresident, a state
without an income tax or a wage reciprocity mistake cannot be detected and is the preparer's check.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import entered, ratio, total
from taxora.entry_state_tables import record, rows
from taxora.release_scope import require_state_package
from taxora.state_oh_it1040 import STATUSES, business_income_deduction, residency_ratio
from .diagnostics import refuse

IT_RC_STATES = ("AL AR AZ CA CO CT DC DE GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC ND NE NJ NM NY OK OR PA RI SC UT VA VT WI WV").split()
BUSINESS = ("federal_income", "depreciation_adjustment", "apportioned_income")
ENTRY_TABLES = {"businesses": rows(*zip(BUSINESS, ("A: federal business income", "B: Ohio depreciation adjustment", "C: Ohio apportioned income")),
                                   limit=20),
                "income_taxed": record(*((c, f"Column A, income taxed by {c}") for c in IT_RC_STATES)),
                "tax_paid": record(*((c, f"Column B, tax paid to {c}") for c in IT_RC_STATES))}


def compute_adjustments(*, taxpayers=1, beneficiaries_529=1, beneficiaries_able=1, line_1_non_ohio_interest="0", line_2_ohio_pte_tax="0",
                        line_3_other_state_pte_tax="0", line_4_529_not_education="0", line_5_ohio_obligation_losses="0",
                        line_6_medical_savings_withdrawals="0", line_7_reimbursed_expenses="0", line_8_homebuyer_plus="0",
                        line_9_depreciation_addback="0", line_10_exempt_federal_interest="0", line_11_conformity_additions="0",
                        line_13_business_income_deduction="0", line_14_neighbor_state_wages="0", line_15_state_tax_refunds="0",
                        line_16_social_security="0", line_17_railroad="0", line_18_ohio_obligations="0", line_19_development_account="0",
                        line_20_stable_account="0", line_21_disaster_work="0", line_22_east_palestine="0", line_23_adoption_grant="0",
                        line_24_homebuyer_plus="0", line_25_pregnancy_resource_center="0", line_26_us_interest="0", line_27_prior_depreciation="0",
                        line_28_refunds_of_itemized="0", line_29_repaid_income="0", line_30_work_opportunity_wages="0",
                        line_31_conformity_deductions="0", line_32_military_pay="0", line_33_nonresident_military="0",
                        line_34_uniformed_retirement="0", line_35_military_relief="0", line_36_national_guard="0", line_37_529_plan="0",
                        line_38_pell_grant="0", line_39_educator_expenses="0", line_40_rural_practice="0", line_41_adopted_student_grant="0",
                        line_42_disability="0", line_43_survivor="0", line_44_medical_expenses="0", line_45_medical_savings="0",
                        line_46_organ_donor="0", reviewed=False):
    require_state_package("OH")
    l = entered("Ohio Schedule of Adjustments", locals())
    if taxpayers not in (1, 2):
        raise refuse('State OH Schedules', 'n/a', "Ohio Schedule of Adjustments: taxpayers must be 1, or 2 on a joint return.", "Ohio Schedule of Adjustments: taxpayers must be 1, or 2 on a joint return.")
    for line, limit, what in (("20", 4000 * beneficiaries_able, "$4,000 per STABLE beneficiary"), ("37", 4000 * beneficiaries_529, "$4,000 per 529 beneficiary"),
                              ("25", 750 * taxpayers, "$750 per taxpayer"), ("39", 300 * taxpayers, "$300 per educator"),
                              ("45", 6003 * taxpayers, "$6,003 per taxpayer"), ("46", 10000 * taxpayers, "$10,000 per taxpayer")):
        if l[line] > limit:
            raise refuse('State OH Schedules', 'see message', f"Ohio Schedule of Adjustments line {line} is limited to {what}.", f"Ohio Schedule of Adjustments line {line} is limited to {what}.")
    l["12"] = total(l, *[str(n) for n in range(1, 12)])
    l["47"] = total(l, *[str(n) for n in range(13, 47)])
    return l


def compute_business_income(*, filing_status, line_1_interest_dividends="0", line_2_schedule_c="0", line_3_schedule_d="0", line_4_schedule_e="0",
                            line_5_guaranteed_payments="0", line_6_schedule_f="0", line_7_it4738_addback="0", line_8_other_state_pte_tax="0",
                            line_9_other="0", it1040_line_1="0", it1040_line_5="0", reviewed=False):
    require_state_package("OH")
    l = entered("Ohio Schedule of Business Income", locals(), signed=("2", "3", "4", "6", "9"))
    if filing_status not in STATUSES:
        raise refuse('State OH Schedules', 'n/a', "Ohio Schedule of Business Income filing status must be one of " + ", ".join(STATUSES) + ".", "Ohio Schedule of Business Income filing status must be one of " + ", ".join(STATUSES) + ".")
    base = entered("Ohio Schedule of Business Income", {"line_1_x": it1040_line_1, "line_2_x": it1040_line_5, "reviewed": True}, signed=("1",))
    l["10"] = total(l, *[str(n) for n in range(1, 10)])
    l["11"], l["12"], l["13"] = business_income_deduction(filing_status, str(l["10"]), str(base["1"]))
    l["14"] = l["11"] - l["13"]
    l["15"] = min(l["14"], base["2"])
    l["16"] = whole(l["15"] * Decimal("0.03"))
    return l


def compute_itnrc(*, part_year_resident=False, line_1a_wages_federal="0", line_1b_wages_ohio="0", line_2a_capital_gain_federal="0",
                  line_2b_capital_gain_ohio="0", line_3a_rents_federal="0", line_3b_rents_ohio="0", line_4a_gaming_federal="0",
                  line_4b_gaming_ohio="0", line_7b_net_additions_ohio="0", line_8b_net_deductions_ohio="0", line_10a_interest_federal="0",
                  line_10b_interest_while_resident="0", line_11a_pensions_federal="0", line_11b_pensions_while_resident="0",
                  line_12a_unemployment_federal="0", line_12b_unemployment_while_resident="0", line_13a_other_federal="0",
                  line_13b_other_while_resident="0", line_14a_federal_deductions="0", line_14b_deductions_while_resident="0",
                  line_16_ohio_agi="0", businesses=(), business_income_deduction_line_13="0", credits_line_37="0", reviewed=False):
    """Sections I and II. `businesses` holds one row per business of Section II (up to 20): federal income, depreciation adjustment and
    apportioned income (Section III lines 22 and 18)."""
    require_state_package("OH")
    l = entered("Ohio IT NRC", locals(), signed=("2a", "2b", "3a", "3b", "13a", "13b", "16"))
    more = entered("Ohio IT NRC Section II", {"line_4_x": business_income_deduction_line_13, "line_5_x": credits_line_37, "reviewed": True})
    if len(businesses) > 20:
        raise refuse('State OH Schedules', 'n/a', "Ohio IT NRC Section II has 20 rows. Combine the smallest businesses in the last row.", "Ohio IT NRC Section II has 20 rows. Combine the smallest businesses in the last row.")
    columns = {c: ZERO for c in "abc"}
    for n, row in enumerate(businesses, 1):
        found = entered(f"Ohio IT NRC Section II row {n}", {**{f"line_{c}": row.get(k, "0") for c, k in zip("abc", BUSINESS)}, "reviewed": True},
                        signed=("a", "b", "c"))
        for c in "abc":
            l[f"r{n}{c}"] = found[c]
            columns[c] += found[c]
    if not part_year_resident and any(l[f"{n}b"] for n in range(10, 15)):
        raise refuse('State OH Schedules', 'n/a', "Ohio IT NRC Part B is only for part-year residents of Ohio.", "Ohio IT NRC Part B is only for part-year residents of Ohio.")
    l["22a"], l["22b"], l["22c"] = (columns[c] for c in "abc")
    l["6b"] = l["22b"]
    if l["22c"] <= 0:
        l["5b"] = l["22c"]
    else:
        l["23"] = more["4"]
        l["24"] = l["5b"] = max(ZERO, l["22c"] - more["4"])
    l["9"] = total(l, "1b", "2b", "3b", "4b", "5b", "6b", "7b") - l["8b"]
    l["15"] = total(l, "10b", "11b", "12b", "13b") - l["14b"]
    l["17"] = max(ZERO, l["9"] + l["15"])
    l["18"] = max(ZERO, l["16"] - l["17"])
    l["19"] = residency_ratio(l["18"], l["16"])
    l["20"] = whole(l["19"] * more["5"])
    return l


def compute_itnrc_business(*, line_1a_owned_ohio="0", line_1a2_owned_everywhere="0", line_1b_rent_times_8_ohio="0", line_1b2_rent_times_8_everywhere="0",
                           line_2a_payroll_ohio="0", line_2b_payroll_everywhere="0", line_3a_sales_ohio="0", line_3b_sales_everywhere="0",
                           line_5_schedule_b="0", line_6_schedule_c="0", line_7_schedule_d="0", line_8_schedule_e="0", line_9_guaranteed_payments="0",
                           line_10_schedule_f="0", line_11_pte_tax_additions="0", line_12_other_income="0", line_13_other_deductions="0",
                           line_16_section_5747_212_income="0", line_17_section_5747_212_ohio="0", line_19_depreciation_addback="0",
                           line_20_prior_depreciation="0", reviewed=False):
    """Section III for one business."""
    require_state_package("OH")
    l = entered("Ohio IT NRC Section III", locals(), signed=("5", "6", "7", "8", "10", "12", "16", "17"))
    l["1ca"], l["1cb"] = l["1a"] + l["1b"], l["1a2"] + l["1b2"]
    factors = (("1", l["1ca"], l["1cb"], Decimal("0.20")), ("2", l["2a"], l["2b"], Decimal("0.20")), ("3", l["3a"], l["3b"], Decimal("0.60")))
    used = sum((w for _n, _top, bottom, w in factors if bottom), ZERO)
    l["4"] = ZERO
    for n, top, bottom, weight in factors:
        if top > bottom:
            raise refuse('State OH Schedules', 'n/a', "Ohio IT NRC Section III an Ohio amount cannot be more than the everywhere amount.", "Ohio IT NRC Section III an Ohio amount cannot be more than the everywhere amount.")
        l[n + "ratio"] = ratio(top, bottom, 6)
        l[n + "weighted"] = (l[n + "ratio"] * weight / used).quantize(Decimal("0.000001")) if bottom else ZERO
        l["4"] += l[n + "weighted"]
    l["14"] = total(l, *[str(n) for n in range(5, 13)]) - l["13"]
    l["15"] = whole(l["4"] * l["14"])
    l["18"] = l["15"] + l["17"]
    l["21"] = l["19"] - l["20"]
    l["22"] = whole(l["4"] * l["21"])
    return l


def compute_itrc(*, income_taxed=None, tax_paid=None, line_3_ohio_agi="0", credits_line_37="0", credits_line_38="0", reviewed=False):
    """`income_taxed` (column A) and `tax_paid` (column B) map state codes to amounts, for example KY=12000."""
    require_state_package("OH")
    l = entered("Ohio IT RC", locals(), signed=("3",))
    columns = []
    for name, data in (("income taxed", income_taxed), ("tax paid", tax_paid)):
        found = {}
        for code, value in (data or {}).items():
            code = str(code).upper()
            if code not in IT_RC_STATES:
                raise refuse('State OH Schedules', 'n/a', f"Ohio IT RC has no box for {code!r}. It lists only DC and the states that tax individual income.", f"Ohio IT RC has no box for {code!r}. It lists only DC and the states that tax individual income.")
            found[code] = entered(f"Ohio IT RC {name} {code}", {"line_1_x": value, "reviewed": True})["1"]
        columns.append({k: v for k, v in found.items() if v})
    if set(columns[0]) != set(columns[1]):
        raise refuse('State OH Schedules', 'n/a', "Ohio IT RC needs both the income taxed and the tax paid for each state listed.", "Ohio IT RC needs both the income taxed and the tax paid for each state listed.")
    for code in columns[0]:
        l[code + " A"], l[code + " B"] = columns[0][code], columns[1][code]
    l["1"], l["2"] = (sum(c.values(), ZERO) for c in columns)
    more = entered("Ohio IT RC", {"line_1_x": credits_line_37, "line_2_x": credits_line_38, "reviewed": True})
    l["4"] = residency_ratio(l["1"], l["3"])
    l["5"] = max(ZERO, more["1"] - more["2"])
    l["6"] = whole(l["4"] * l["5"])
    l["7"] = min(l["2"], l["6"])
    return l
