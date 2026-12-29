"""Reviewed 2025 Louisiana nonrefundable child-care and school-readiness credits.

Sources are the official LDR 2025 IT-540 instructions and return, pinned below.
Eligibility evidence (federal child-care credit, child-care expense qualification,
R-10614 star ratings, and 2020-2024 carryforward balances) is caller-reviewed.
This module computes the printed worksheets and Schedule J lines 2-5 only.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.state_registry import STATE_CODES
from taxora.release_scope import require_state_package

YEAR = 2025
CENT = Decimal("0.01")
ZERO = Decimal("0.00")
IT540_CREDIT_SOURCES = (
    {"name": "IT540i-WEB-2025-Revised-7-26.pdf",
     "sha256": "b301af5be15b42c50f92c8849f36ab251ed84ca509858927775857f84967fbe2"},
    {"name": "IT540WEB-BC-2025-F.pdf",
     "sha256": "4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627"},
)
IT540_CREDIT_SOURCE_HASHES = (
    {"name": "IT540i-WEB-2025-Revised-7-26.pdf",
     "sha256": "b301af5be15b42c50f92c8849f36ab251ed84ca509858927775857f84967fbe2"},
    {"name": "IT540WEB-BC-2025-F.pdf",
     "sha256": "4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627"},
)
IT540_REFUNDABLE_SOURCE = {
    "title": "Louisiana 2025 Form IT-540 and worksheets",
    "path": "references/state-local/US-LA/2025/IT540WEB-BC-2025-F.pdf",
    "sha256": "4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627",
}
IT540_INSTRUCTIONS_SOURCE = {
    "title": "Louisiana 2025 IT-540 instructions",
    "path": "references/state-local/US-LA/2025/IT540i-WEB-2025-Revised-7-26.pdf",
    "sha256": "b301af5be15b42c50f92c8849f36ab251ed84ca509858927775857f84967fbe2",
}
_SCHEDULE_E_ADD_BACKS = ("2A", "2B", "2C", "2D", "2E")
_SCHEDULE_E_EXEMPT_CODES = {
    "01E", "02E", "03E", "04E", "05E", "06E", "07E", "08E", "09E",
    "10E", "11E", "13E", "14E", "16E", "17E", "18E", "19E", "20E",
    "21E", "22E", "23E", "24E", "27E", "28E", "29E", "30E", "31E",
    "32E", "49E",
}


class LouisianaCreditInputError(DiagnosticError):
    """A required or supported Louisiana credit input is invalid."""
    default_form = 'Louisiana IT-540'
    default_fix = 'Enter the reviewed Louisiana IT-540 credit amount or evidence named in the message, then recalculate.'


def _amount(label, value):
    if value is None:
        raise LouisianaCreditInputError(f"Missing reviewed amount for {label}.")
    try:
        return money(str(value))
    except ValueError:
        raise LouisianaCreditInputError(f"{label} must be a finite amount in whole cents.") from None


def _dollar(value):
    return value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def _apply_credit(current, prior, available_tax):
    """Use old carryforward before current credit; return used/current/carryout."""
    old_used = min(prior, available_tax)
    remaining_tax = available_tax - old_used
    current_used = min(current, remaining_tax)
    return old_used, current_used, prior - old_used + current - current_used


def nonrefundable_childcare_school_readiness(*, federal_agi, federal_childcare_credit,
                                             childcare_eligibility_reviewed,
                                             claimed_louisiana_childcare_credit,
                                             qualified_star_counts,
                                             star_evidence_reviewed,
                                             prior_childcare_carryforward,
                                             prior_school_readiness_carryforward,
                                             tax_available):
    """Compute Louisiana nonrefundable child-care/school-readiness worksheets.

    `tax_available` is Form IT-540 line 19, before Schedule J priority-3 credits.
    Carryforward balances must represent eligible amounts from 2020-2024 only;
    2019 balances are outside the 2025 form's allowed carryforward window.
    """
    require_state_package("LA")
    if type(federal_agi) is not int or type(federal_agi) is bool:
        raise LouisianaCreditInputError("Federal AGI must be an integer dollar amount.")
    if type(childcare_eligibility_reviewed) is not bool or not childcare_eligibility_reviewed:
        raise LouisianaCreditInputError("Reviewed qualified child-care expense eligibility is required.")
    if type(claimed_louisiana_childcare_credit) is not bool:
        raise LouisianaCreditInputError("Reviewed Louisiana nonrefundable child-care credit claim status is required.")
    if type(star_evidence_reviewed) is not bool or not star_evidence_reviewed:
        raise LouisianaCreditInputError("Reviewed Form R-10614 star-rating evidence is required.")
    if type(qualified_star_counts) is not dict or set(qualified_star_counts) != {"2", "3", "4", "5"}:
        raise LouisianaCreditInputError("Reviewed counts for 2-, 3-, 4-, and 5-star facilities are required.")
    counts = {}
    for star, count in qualified_star_counts.items():
        if type(count) is not int or count < 0:
            raise LouisianaCreditInputError(f"The {star}-star dependent count must be a nonnegative integer.")
        counts[star] = count

    fed_credit = _amount("federal child-care credit", federal_childcare_credit)
    prior_child = _amount("2020-2024 child-care credit carryforward", prior_childcare_carryforward)
    prior_school = _amount("2020-2024 school-readiness credit carryforward",
                           prior_school_readiness_carryforward)
    tax = _amount("Form IT-540 line 19 tax available", tax_available)
    if min(fed_credit, prior_child, prior_school, tax) < ZERO:
        raise LouisianaCreditInputError("Credit, carryforward, and tax amounts cannot be negative.")
    if federal_agi <= 25000:
        raise LouisianaCreditInputError(
            "The nonrefundable child-care and school-readiness credits require federal AGI above $25,000.")

    rate = Decimal("0.30") if federal_agi <= 35000 else Decimal("0.10")
    child_current = (fed_credit * rate).quantize(CENT, rounding=ROUND_HALF_UP)
    if federal_agi > 60000:
        child_current = min(child_current, Decimal("25.00"))

    child_prior_used, child_current_used, child_carryout = _apply_credit(
        child_current, prior_child, tax)
    after_child = tax - child_prior_used - child_current_used

    weighted_stars = (Decimal(counts["5"]) * Decimal("2.0")
                      + Decimal(counts["4"]) * Decimal("1.5")
                      + Decimal(counts["3"]) * Decimal("1.0")
                      + Decimal(counts["2"]) * Decimal("0.5"))
    school_current = _dollar(child_current * weighted_stars)
    if claimed_louisiana_childcare_credit != (child_current > ZERO or child_prior_used > ZERO):
        raise LouisianaCreditInputError(
            "School-readiness eligibility must match an actual Louisiana nonrefundable child-care credit claim.")
    school_prior_used, school_current_used, school_carryout = _apply_credit(
        school_current, prior_school, after_child)

    return {
        "year": YEAR,
        "federal_agi": federal_agi,
        "childcare_rate": str(rate),
        "childcare_credit_available": f"{child_current:.2f}",
        "schedule_j": {
            "2_current_childcare": f"{child_current_used:.2f}",
            "3_childcare_carryforward": f"{child_prior_used:.2f}",
            "4_current_school_readiness": f"{school_current_used:.2f}",
            "5_school_readiness_carryforward": f"{school_prior_used:.2f}",
            "total": f"{child_current_used + child_prior_used + school_current_used + school_prior_used:.2f}",
        },
        "tax_available_after_childcare": f"{after_child:.2f}",
        "carryforward_to_2026": {
            "childcare": f"{child_carryout:.2f}",
            "school_readiness": f"{school_carryout:.2f}",
        },
        "sources": IT540_CREDIT_SOURCES,
        "source_hashes": IT540_CREDIT_SOURCE_HASHES,
    }


def louisiana_earned_income_credit(*, federal_eic, federal_eic_received):
    """Compute refundable Louisiana EIC (Schedule F) as 5% of federal EIC."""
    require_state_package("LA")
    if type(federal_eic_received) is not bool or not federal_eic_received:
        raise LouisianaCreditInputError("A reviewed federal EIC claim is required for Louisiana EIC.")
    amount = _amount("federal earned income credit", federal_eic)
    if amount < ZERO:
        raise LouisianaCreditInputError("Federal earned income credit cannot be negative.")
    credit = _dollar(amount * Decimal("0.05"))
    return {"year": YEAR, "schedule_f_line_8": f"{credit:.0f}",
            "sources": IT540_CREDIT_SOURCES, "source_hashes": IT540_CREDIT_SOURCE_HASHES}


def refundable_childcare_school_readiness(*, federal_agi, joint_return,
        taxpayer_earned_income, spouse_earned_income, expenses_by_dependent,
        qualified_star_counts, eligibility_reviewed, star_evidence_reviewed):
    """Compute 2025 Louisiana refundable child-care and readiness worksheets.

    Each dependent expense is an upstream-reviewed 2025 qualified amount,
    already limited under the federal dependent-care rules. The Louisiana
    worksheet then applies its $3,000/$6,000 cap, earned-income limits,
    AGI percentage, and 50% factor. This function does not compute Form 2441.
    """
    require_state_package("LA")
    if type(federal_agi) is not int or type(federal_agi) is bool:
        raise LouisianaCreditInputError("Federal AGI must be an integer dollar amount.")
    if not 0 <= federal_agi <= 25000:
        raise LouisianaCreditInputError("The 2025 refundable Louisiana child-care and readiness credits require federal AGI from $0 through $25,000.")
    if type(joint_return) is not bool:
        raise LouisianaCreditInputError("Reviewed joint-return status is required.")
    if type(eligibility_reviewed) is not bool or not eligibility_reviewed:
        raise LouisianaCreditInputError("Reviewed qualified-dependent and paid-expense eligibility is required.")
    if type(star_evidence_reviewed) is not bool or not star_evidence_reviewed:
        raise LouisianaCreditInputError("Reviewed 2025 Form R-10614 star-rating evidence is required.")

    taxpayer_income = _amount("taxpayer earned income", taxpayer_earned_income)
    spouse_income = _amount("spouse earned income", spouse_earned_income)
    if min(taxpayer_income, spouse_income) < ZERO:
        raise LouisianaCreditInputError("Earned income cannot be negative.")
    if not joint_return and spouse_income != ZERO:
        raise LouisianaCreditInputError("Spouse earned income must be zero for a non-joint return.")
    if joint_return and min(taxpayer_income, spouse_income) <= ZERO:
        raise LouisianaCreditInputError("Both spouses must have earned income; student/disability exceptions require a separately reviewed upstream amount.")
    if type(expenses_by_dependent) is not list or not 1 <= len(expenses_by_dependent) <= 5:
        raise LouisianaCreditInputError("One through five reviewed dependent expense amounts are required.")
    expenses = [_amount(f"dependent {i + 1} federally limited qualified expense", x)
                for i, x in enumerate(expenses_by_dependent)]
    if any(x < ZERO for x in expenses):
        raise LouisianaCreditInputError("Qualified expenses cannot be negative.")
    if type(qualified_star_counts) is not dict or set(qualified_star_counts) != {"2", "3", "4", "5"}:
        raise LouisianaCreditInputError("Reviewed counts for 2-, 3-, 4-, and 5-star facilities are required.")
    counts = {}
    for star, count in qualified_star_counts.items():
        if type(count) is not int or count < 0:
            raise LouisianaCreditInputError(f"The {star}-star dependent count must be a nonnegative integer.")
        counts[star] = count
    if sum(counts.values()) > len(expenses):
        raise LouisianaCreditInputError("Star-rated under-six dependent count cannot exceed the qualified child-care expense records.")

    # Worksheet line 3: cap total expense at $3,000 for one person or
    # $6,000 for two or more. The upstream amounts have already met federal
    # dependent-care expense limits.
    expense_cap = Decimal("3000.00") if len(expenses) == 1 else Decimal("6000.00")
    line3 = min(sum(expenses, ZERO), expense_cap)
    # Line 6 is the smallest of line 3, taxpayer earned income, and spouse
    # earned income (or taxpayer earned income again for non-joint returns).
    earned_limit = min(taxpayer_income, spouse_income) if joint_return else taxpayer_income
    line6 = min(line3, earned_limit)
    rate = (Decimal("0.35") if federal_agi <= 15000 else
            Decimal("0.34") if federal_agi <= 17000 else
            Decimal("0.33") if federal_agi <= 19000 else
            Decimal("0.32") if federal_agi <= 21000 else
            Decimal("0.31") if federal_agi <= 23000 else Decimal("0.30"))
    line9 = (line6 * rate).quantize(CENT, rounding=ROUND_HALF_UP)
    refundable_child = (line9 * Decimal("0.50")).quantize(CENT, rounding=ROUND_HALF_UP)
    weighted_stars = (Decimal(counts["5"]) * Decimal("2.0")
                      + Decimal(counts["4"]) * Decimal("1.5")
                      + Decimal(counts["3"]) * Decimal("1.0")
                      + Decimal(counts["2"]) * Decimal("0.5"))
    readiness = _dollar(refundable_child * weighted_stars)
    if readiness and refundable_child <= ZERO:
        raise LouisianaCreditInputError("Refundable school-readiness credit requires an actual refundable child-care credit claim.")
    return {
        "year": YEAR,
        "federal_agi": federal_agi,
        "worksheet": {
            "line3_allowed_expenses": f"{line3:.2f}",
            "line6_allowable_expenses": f"{line6:.2f}",
            "line8_rate": str(rate),
            "line9_income_adjusted_expenses": f"{line9:.2f}",
            "line11_refundable_childcare_credit": f"{refundable_child:.2f}",
            "line14a_qualified_expenses": f"{line3:.2f}",
            "line14b_allowable_expenses": f"{line6:.2f}",
            "line15_refundable_school_readiness_credit": f"{readiness:.0f}",
        },
        "sources": [IT540_REFUNDABLE_SOURCE, IT540_INSTRUCTIONS_SOURCE],
        "can_file": False,
    }


def louisiana_schedule_e(*, federal_agi, addbacks, exempt_income,
                         source_eligibility_reviewed):
    """Reconcile reviewed inputs through 2025 Louisiana Schedule E line 5.

    Tax qualification/source schedules for each add-back or exemption remain
    reviewed inputs. Federal AGI must be reported in its signed sense; output
    separately provides the form's absolute amount and negative checkbox.
    """
    require_state_package("LA")
    agi = _amount("federal adjusted gross income", federal_agi)
    if type(source_eligibility_reviewed) is not bool or not source_eligibility_reviewed:
        raise LouisianaCreditInputError("Reviewed qualification for Schedule E add-backs and exemptions is required.")
    if type(addbacks) is not dict or set(addbacks) != set(_SCHEDULE_E_ADD_BACKS):
        raise LouisianaCreditInputError("Schedule E requires exactly lines 2A through 2E.")
    additions = {line: _amount(f"Schedule E line {line}", addbacks[line])
                 for line in _SCHEDULE_E_ADD_BACKS}
    if any(value < ZERO for value in additions.values()):
        raise LouisianaCreditInputError("Schedule E add-backs must be nonnegative amounts.")
    if type(exempt_income) is not list or len(exempt_income) > 7:
        raise LouisianaCreditInputError("Schedule E allows up to seven reviewed exempt-income entries.")
    exempt_total = ZERO
    rows = []
    seen = set()
    for item in exempt_income:
        if type(item) is not dict or set(item) != {"code", "amount"}:
            raise LouisianaCreditInputError("Each Schedule E exemption requires only a printed code and amount.")
        code = item["code"]
        if type(code) is not str or code not in _SCHEDULE_E_EXEMPT_CODES:
            raise LouisianaCreditInputError("Schedule E exemption code is not listed on the 2025 printed form.")
        if code in seen:
            raise LouisianaCreditInputError("Duplicate Schedule E exemption code requires a reviewed aggregate entry.")
        seen.add(code)
        amount = _amount(f"Schedule E exemption {code}", item["amount"])
        if amount < ZERO:
            raise LouisianaCreditInputError("Schedule E exempt-income amounts cannot be negative.")
        rows.append({"code": code, "amount": f"{amount:.2f}"})
        exempt_total += amount
    if exempt_total > max(agi, ZERO):
        raise LouisianaCreditInputError("Schedule E exemptions cannot exceed federal AGI because they must be included on line 1.")

    line3 = agi + sum(additions.values(), ZERO)
    line4h = exempt_total
    line5 = max(line3 - line4h, ZERO)
    return {
        "year": YEAR,
        "schedule_e": {
            "line1_federal_agi_amount": f"{abs(agi):.2f}",
            "line1_negative_checkbox": agi < ZERO,
            **{f"line{line}": f"{amount:.2f}" for line, amount in additions.items()},
            "line3_total": f"{line3:.2f}",
            "line4_exempt_income": rows,
            "line4h_total": f"{line4h:.2f}",
            "line5_louisiana_agi": f"{line5:.2f}",
            "form_it540_line7": f"{line5:.2f}",
        },
        "sources": [IT540_REFUNDABLE_SOURCE, IT540_INSTRUCTIONS_SOURCE],
        "can_file": False,
    }


def louisiana_school_expense_deductions(*, dependents):
    """Compute the 2025 Louisiana school-expense worksheet by dependent.

    Qualified expense amounts must already exclude costs paid with START K12
    funds. Per-dependent eligibility, school status and expense records remain
    explicitly reviewed; this function applies only the printed worksheet
    percentage and $6,000 per-dependent cap.
    """
    require_state_package("LA")
    if type(dependents) is not list or not 1 <= len(dependents) <= 6:
        raise LouisianaCreditInputError("The 2025 school-expense worksheet supports one through six dependent records; more require a reviewed attachment.")
    totals = {"17E": ZERO, "18E": ZERO, "19E": ZERO}
    rows = []
    for index, item in enumerate(dependents, 1):
        if type(item) is not dict or set(item) != {
                "category", "qualified_expenses", "eligibility_reviewed",
                "start_funds_excluded_reviewed"}:
            raise LouisianaCreditInputError(f"Dependent {index} requires category, qualified expenses, and both review attestations.")
        if type(item["eligibility_reviewed"]) is not bool or not item["eligibility_reviewed"]:
            raise LouisianaCreditInputError(f"Dependent {index} requires reviewed school/deduction eligibility.")
        if type(item["start_funds_excluded_reviewed"]) is not bool or not item["start_funds_excluded_reviewed"]:
            raise LouisianaCreditInputError(f"Dependent {index} requires review that START K12-funded expenses were excluded.")
        category = item["category"]
        formulas = {"tuition": ("17E", Decimal("1.00")),
                    "home_school": ("18E", Decimal("0.50")),
                    "quality_public": ("19E", Decimal("0.50"))}
        if type(category) is not str or category not in formulas:
            raise LouisianaCreditInputError(f"Dependent {index} has an unknown 2025 school-expense category.")
        expenses = _amount(f"dependent {index} qualified school expenses", item["qualified_expenses"])
        if expenses < ZERO:
            raise LouisianaCreditInputError("Qualified school expenses cannot be negative.")
        code, rate = formulas[category]
        deduction = min(expenses * rate, Decimal("6000.00"))
        totals[code] += deduction
        rows.append({"dependent": index, "category": category,
                     "qualified_expenses": f"{expenses:.2f}",
                     "schedule_e_code": code, "deduction": f"{deduction:.2f}"})
    return {
        "year": YEAR,
        "school_expense_worksheet": {
            "dependents": rows,
            "schedule_e_17e_tuition": f"{totals['17E']:.2f}",
            "schedule_e_18e_home_school": f"{totals['18E']:.2f}",
            "schedule_e_19e_quality_public": f"{totals['19E']:.2f}",
        },
        "sources": [IT540_REFUNDABLE_SOURCE, IT540_INSTRUCTIONS_SOURCE],
        "can_file": False,
    }


def louisiana_schedule_c_additional_credits(*, credits):
    """Compute selected formula-based 2025 Schedule C priority-1 credits.

    Supported codes: 150 qualified playgrounds, 155 debt issuance, and 190
    eligible maternal wellness center donations. Other codes require their
    own source worksheets and are refused here. R-90156 receipts/eligibility
    and State Bond Commission fee qualification remain reviewed evidence.
    """
    require_state_package("LA")
    if type(credits) is not list or len(credits) > 4:
        raise LouisianaCreditInputError("Schedule C supports up to four additional-credit entries on this workpaper.")
    rows = []
    seen = set()
    total = ZERO
    for index, item in enumerate(credits, 1):
        if type(item) is not dict:
            raise LouisianaCreditInputError(f"Schedule C additional credit {index} must be an object.")
        if type(item.get("code")) is not str or item["code"] not in {"150", "155", "190"}:
            raise LouisianaCreditInputError(f"Schedule C additional credit {index} has an unsupported 2025 code.")
        code = item["code"]
        required = ({"code", "base_amount", "eligibility_reviewed"}
                    | ({"tax_liability"} if code == "190" else set()))
        if set(item) != required:
            raise LouisianaCreditInputError(f"Schedule C code {code} has missing or unknown fields.")
        if code in seen:
            raise LouisianaCreditInputError(f"Duplicate Schedule C code {code} requires one reviewed aggregate amount.")
        seen.add(code)
        if type(item["eligibility_reviewed"]) is not bool or not item["eligibility_reviewed"]:
            raise LouisianaCreditInputError(f"Reviewed eligibility evidence is required for Schedule C code {code}.")
        base = _amount(f"Schedule C code {code} qualifying base", item["base_amount"])
        if base < ZERO:
            raise LouisianaCreditInputError("Schedule C credit bases cannot be negative.")
        if code == "150":
            amount = min((base * Decimal("0.36")).quantize(CENT, rounding=ROUND_HALF_UP),
                         Decimal("720.00"))
            description = "qualified playground donations"
        elif code == "155":
            amount = (base * Decimal("0.72")).quantize(CENT, rounding=ROUND_HALF_UP)
            description = "eligible State Bond Commission filing fee"
        else:
            liability = _amount("Louisiana income tax liability for Schedule C code 190", item["tax_liability"])
            if liability < ZERO:
                raise LouisianaCreditInputError("Louisiana tax liability cannot be negative.")
            amount = min((base * Decimal("0.50")).quantize(CENT, rounding=ROUND_HALF_UP),
                         (liability * Decimal("0.50")).quantize(CENT, rounding=ROUND_HALF_UP))
            description = "eligible maternal wellness center donations"
        rows.append({"code": code, "description": description,
                     "qualifying_base": f"{base:.2f}", "credit": f"{amount:.2f}"})
        total += amount
    return {
        "year": YEAR,
        "schedule_c_additional_credits": rows,
        "additional_priority1_credit_total": f"{total:.2f}",
        "sources": [IT540_INSTRUCTIONS_SOURCE, IT540_REFUNDABLE_SOURCE],
        "can_file": False,
    }


def louisiana_stillborn_child_credit(*, stillbirth_in_2025,
                                     claimant_is_named_mother,
                                     fetal_death_certificate_reviewed):
    """Compute the 2025 Louisiana Schedule F code 76F refundable credit."""
    require_state_package("LA")
    for label, value in (("2025 stillbirth", stillbirth_in_2025),
                         ("claimant named as mother", claimant_is_named_mother),
                         ("fetal-death certificate review", fetal_death_certificate_reviewed)):
        if type(value) is not bool or not value:
            raise LouisianaCreditInputError(f"Reviewed {label} evidence is required for Louisiana credit 76F.")
    return {
        "year": YEAR,
        "schedule_f_credit": {"code": "76F", "amount": "2000.00"},
        "sources": [IT540_INSTRUCTIONS_SOURCE, IT540_REFUNDABLE_SOURCE],
        "can_file": False,
    }


def louisiana_credit_for_taxes_paid_to_other_states(*, claims, louisiana_tax_liability,
                                                     total_louisiana_taxable_income):
    """Compute reviewed Louisiana Schedule C line 1 other-state tax credits.

    The 2025 LDR instructions limit each state's credit to the lesser of net
    income tax actually paid to that state or Louisiana tax liability times
    the Louisiana taxable-income fraction attributable to that state.
    Withholding alone, cities/foreign jurisdictions, and states allowing a
    resident-state nonresident credit are excluded by explicit review fields.
    """
    require_state_package("LA")
    if type(claims) is not list or len(claims) > 7:
        raise LouisianaCreditInputError("Schedule C other-state credit supports up to seven reviewed state claims.")
    la_tax = _amount("Louisiana income tax liability", louisiana_tax_liability)
    total_income = _amount("total Louisiana taxable income", total_louisiana_taxable_income)
    if min(la_tax, total_income) < ZERO:
        raise LouisianaCreditInputError("Louisiana tax liability and taxable income cannot be negative.")
    seen = set()
    results = []
    total_credit = ZERO
    for index, item in enumerate(claims, 1):
        required = {"state", "net_tax_paid", "la_income_attributable",
                    "tax_paid_reviewed", "withholding_excluded_reviewed",
                    "other_state_return_filed_reviewed", "qualifying_state_reviewed",
                    "source_records_reviewed"}
        if type(item) is not dict or set(item) != required:
            raise LouisianaCreditInputError(f"Other-state claim {index} has missing or unknown fields.")
        state = item["state"]
        if type(state) is not str or len(state) != 2 or not state.isascii() or not state.isalpha():
            raise LouisianaCreditInputError(f"Other-state claim {index} requires a two-letter state code.")
        state = state.upper()
        if state not in STATE_CODES or state in seen or state == "LA":
            raise LouisianaCreditInputError("Duplicate or Louisiana jurisdiction in other-state credit claims.")
        seen.add(state)
        for field, label in (("tax_paid_reviewed", "actual net tax paid"),
                             ("withholding_excluded_reviewed", "exclusion of withholding-only amounts"),
                             ("other_state_return_filed_reviewed", "filed other-state income tax return"),
                             ("qualifying_state_reviewed", "state reciprocal-credit eligibility"),
                             ("source_records_reviewed", "tax payment and income allocation records")):
            if type(item[field]) is not bool or not item[field]:
                raise LouisianaCreditInputError(f"Reviewed {label} is required for state {state}.")
        paid = _amount(f"state {state} net income tax actually paid", item["net_tax_paid"])
        attributable = _amount(f"Louisiana taxable income attributable to {state}",
                               item["la_income_attributable"])
        if min(paid, attributable) < ZERO:
            raise LouisianaCreditInputError("Other-state taxes paid and attributable income cannot be negative.")
        if attributable > total_income:
            raise LouisianaCreditInputError(f"Income attributed to {state} exceeds total Louisiana taxable income.")
        proportionate_limit = (la_tax * attributable / total_income
                               if total_income > ZERO else ZERO)
        credit = min(paid, proportionate_limit)
        results.append({"state": state, "tax_paid": f"{paid:.2f}",
                        "la_income_attributable": f"{attributable:.2f}",
                        "la_proportionate_limit": f"{proportionate_limit:.2f}",
                        "credit": f"{credit:.2f}"})
        total_credit += credit
    return {
        "year": YEAR,
        "schedule_c_line1b_candidate": f"{total_credit:.2f}",
        "other_state_credits": results,
        "sources": [IT540_INSTRUCTIONS_SOURCE, IT540_REFUNDABLE_SOURCE],
        "can_file": False,
    }
