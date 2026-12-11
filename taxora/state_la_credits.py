"""Reviewed 2025 Louisiana nonrefundable child-care and school-readiness credits.

Sources are the official LDR 2025 IT-540 instructions and return, pinned below.
Eligibility evidence (federal child-care credit, child-care expense qualification,
R-10614 star ratings, and 2020-2024 carryforward balances) is caller-reviewed.
This module computes the printed worksheets and Schedule J lines 2-5 only.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

YEAR = 2025
CENT = Decimal("0.01")
ZERO = Decimal("0.00")
IT540_CREDIT_SOURCES = (
    {"name": "IT540i-WEB-2025.pdf",
     "sha256": "79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643"},
    {"name": "IT540WEB-BC-2025-F.pdf",
     "sha256": "4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627"},
)
IT540_CREDIT_SOURCE_HASHES = (
    {"name": "IT540i-WEB-2025.pdf",
     "sha256": "79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643"},
    {"name": "IT540WEB-BC-2025-F.pdf",
     "sha256": "4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627"},
)


class LouisianaCreditInputError(ValueError):
    """A required or supported Louisiana credit input is invalid."""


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
    if type(federal_eic_received) is not bool or not federal_eic_received:
        raise LouisianaCreditInputError("A reviewed federal EIC claim is required for Louisiana EIC.")
    amount = _amount("federal earned income credit", federal_eic)
    if amount < ZERO:
        raise LouisianaCreditInputError("Federal earned income credit cannot be negative.")
    credit = _dollar(amount * Decimal("0.05"))
    return {"year": YEAR, "schedule_f_line_8": f"{credit:.0f}",
            "sources": IT540_CREDIT_SOURCES, "source_hashes": IT540_CREDIT_SOURCE_HASHES}
