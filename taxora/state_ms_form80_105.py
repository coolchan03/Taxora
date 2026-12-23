"""Mississippi Form 80-105 from the return's own boxes: income 38-48, adjustments 50-64, tax and settlement.

One entry point over the reviewed pieces in `state_ms`, `state_ms_use_catastrophe` and `state_ms_individual_credits`; it adds
no rule of its own. Lines 18 and 26 (Forms 80-160 and 80-161) are UNVERIFIED and are refused unless the preparer accepts that.
"""
from taxora.entry_state_tables import Box, grid, rows
from taxora.release_scope import require_state_package
from taxora.state_ms import ADJUSTMENT_LINES, INCOME_LINES, STATUS, prepare_resident_2025, resident_income_schedules_2025
from taxora.state_ms_use_catastrophe import catastrophe_savings_tax_2025, consumer_use_tax_2025
from taxora.whole_dollars import ZERO

STATUSES = tuple(STATUS)
_COLUMNS = (("taxpayer", "Column A: taxpayer"), ("spouse", "Column B: spouse"))
ENTRY_TABLES = {
    "income": grid(tuple((n, f"Line {n}") for n in INCOME_LINES), *_COLUMNS),
    "adjustments": grid(tuple((n, f"Line {n}") for n in ADJUSTMENT_LINES), *_COLUMNS),
    "other_states": rows(*(Box(n, c, "text", True) for n, c in (
        ("name", "State"), ("income", "Income"), ("deduction", "Deductions"), ("exemption", "Exemptions"),
        ("tax_paid", "Tax paid"))), limit=3),
    "pass_through_entities": rows(*(Box(n, c, "text", True) for n, c in (
        ("name", "Entity"), ("fein", "FEIN"), ("ms_taxable_income", "Mississippi taxable income"),
        ("tax_paid", "Tax paid"))), limit=34),
}
ENTRY_CAPTIONS = {
    "income": "Income, lines 38-48", "adjustments": "Adjustments, lines 50-64",
    "untaxed_purchases": "Line 21: purchases with no sales tax paid",
    "other_states": "Line 18: credit for tax paid to another state (Form 80-160, unverified)",
    "pass_through_entities": "Line 26: electing pass-through entity credit (Form 80-161, unverified)",
    "accept_unverified_credits": "I accept that lines 18 and 26 are unverified",
}


def compute_80_105(*, filing_status, dependents=0, taxpayer_age65_or_blind=0, spouse_age65_or_blind=0, income=None,
                   adjustments=None, catastrophe_savings_limit=None, untaxed_purchases="0", catastrophe_distribution="0",
                   homestead_residence_owned=False, distribution_on_or_after_age_70=False, withholding=ZERO,
                   estimated_payments=ZERO, extension_payment=ZERO, other_states=None, pass_through_entities=None,
                   accept_unverified_credits=False, reviewed=False):
    require_state_package("MS")
    if reviewed is not True:
        raise ValueError("Mississippi Form 80-105 input must be reviewed.")
    schedules = resident_income_schedules_2025(filing_status=filing_status, income=income, adjustments=adjustments,
                                               catastrophe_savings_limit=catastrophe_savings_limit)
    return prepare_resident_2025(
        filing_status=filing_status, dependents=dependents, taxpayer_age65_or_blind=taxpayer_age65_or_blind,
        spouse_age65_or_blind=spouse_age65_or_blind, withholding=withholding, estimated_payments=estimated_payments,
        extension_payment=extension_payment, income_schedules=schedules,
        consumer_use_tax=consumer_use_tax_2025(untaxed_out_of_state_purchases=untaxed_purchases, reviewed=True),
        catastrophe_savings_tax=catastrophe_savings_tax_2025(
            nonqualified_distribution=catastrophe_distribution, homestead_residence_owned=homestead_residence_owned,
            distribution_on_or_after_age_70=distribution_on_or_after_age_70, reviewed=True),
        other_states=None if other_states is None else {"reviewed": True, "states": other_states},
        pass_through_entities=None if pass_through_entities is None else {"reviewed": True, "entities": pass_through_entities},
        allow_unverified_credits=accept_unverified_credits)
