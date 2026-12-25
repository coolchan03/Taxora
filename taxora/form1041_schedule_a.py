"""Schedule A (Form 1041) 2025 charitable deduction, and the Schedule B lines that depend on it.

Sources (pinned, official IRS 2025 text):
  f1041--2025.pdf page 2, Schedule A lines 1-7 (line 7 goes on page 1 line 13) and Schedule B
    lines 2, 4 and 5.
  i1041--2025.pdf "Schedule A—Charitable Deduction":
    Line 1: amounts paid or permanently set aside for charitable purposes from gross income,
      including capital gains attributable to income; corpus gains go on line 4 instead.
    Line 2: the deduction is reduced by the part allocable to tax-exempt income. If the
      governing instrument says which source pays, it controls; otherwise line 1 times
      tax-exempt income over gross income, with losses allocated to corpus left out of the
      denominator.
    Line 4: capital gains allocated to corpus and paid or set aside for charity.
    Line 6: section 1202 exclusion allocable to the gains on lines 1 and 4.
  i1041--2025.pdf "Schedule B—Income Distribution Deduction":
    Line 2: tax-exempt interest received less (Schedule A line 2 + section 212 expenses
      allocable to tax-exempt interest + interest expense allocable to it).
    Line 4: Schedule A line 4 less any allocable section 1202 exclusion.
    Line 5: unless the instrument controls, Schedule A line 1 times net capital gain included in
      accounting income and given to charity, over all items of income included in DNI
      (that gain included); less any allocable section 1202 exclusion.

Reading noted in KNOWN_ISSUES.md: the line 2 denominator ("gross income") is taken as all
income items including the tax-exempt income, as in Regulations section 1.642(c)-3(b); a
tax-exempt amount larger than it is refused. Not built: the section 642(c)(1) election to treat
next-year payments as paid this year (enter them in line 1 once elected), pooled income funds
and section 4947(a)(1) trusts (they attach a statement instead of Schedule A), and simple trusts
(Schedule A isn't completed for them). Exact Decimal money; allocations round half up to cents.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
REFUSED_ENTITIES = ("simple_trust", "pooled_income_fund", "section_4947a1_trust")


def _amt(label, value):
    if value is None:
        raise refuse('Form 1041', 'n/a', f"Missing Schedule A (Form 1041) entry: {label}.", f"Missing Schedule A (Form 1041) entry: {label}.")
    amount = money(str(value))
    if amount < 0:
        raise refuse('Form 1041', 'n/a', f"Schedule A (Form 1041) {label} can't be negative.", f"Schedule A (Form 1041) {label} can't be negative.")
    return amount


def _round(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _allocate(base, numerator, denominator, label):
    if denominator == 0:
        if numerator != 0:
            raise refuse('Form 1041', 'n/a', f"{label}: the denominator is zero but the numerator isn't.", f"{label}: the denominator is zero but the numerator isn't.")
        return ZERO
    if numerator > denominator:
        raise refuse('Form 1041', 'n/a', f"{label}: the numerator can't be more than the denominator.", f"{label}: the numerator can't be more than the denominator.")
    return _round(base * numerator / denominator)


def schedule_a(*, entity_type, paid_or_set_aside, corpus_gains_to_charity="0.00",
               section_1202_exclusion="0.00", tax_exempt_income="0.00", gross_income=None,
               instrument_tax_exempt_amount=None):
    """Schedule A lines 1-7.

    paid_or_set_aside: line 1. corpus_gains_to_charity: line 4. section_1202_exclusion: line 6.
    tax_exempt_income and gross_income: the line 2 fraction (gross_income counts every income
    item, tax-exempt ones included, and leaves out losses allocated to corpus).
    instrument_tax_exempt_amount: the line 2 amount when the governing instrument names the
    source of the payment; the fraction is then not used.
    """
    if entity_type in REFUSED_ENTITIES:
        raise refuse('Form 1041', 'n/a', f"Schedule A (Form 1041) isn't completed for a {entity_type}; refused.", f"Schedule A (Form 1041) isn't completed for a {entity_type}; refused.")
    l1 = _amt("line 1", paid_or_set_aside)
    l4 = _amt("line 4", corpus_gains_to_charity)
    l6 = _amt("line 6", section_1202_exclusion)
    if instrument_tax_exempt_amount is not None:
        l2 = _amt("line 2 (governing instrument)", instrument_tax_exempt_amount)
        if l2 > l1:
            raise refuse('Form 1041', '2', "Schedule A line 2 can't be more than line 1.", "Schedule A line 2 can't be more than line 1.")
        method = "governing instrument"
    else:
        te = _amt("tax-exempt income", tax_exempt_income)
        if l1 and gross_income is None:
            raise refuse('Form 1041', '2', "Schedule A line 2 needs gross income (all income items, "
                             "tax-exempt included) unless the instrument names the source.", "Schedule A line 2 needs gross income (all income items, "
                             "tax-exempt included) unless the instrument names the source.")
        gross = _amt("gross income", gross_income if gross_income is not None else "0")
        l2 = _allocate(l1, te, gross, "Schedule A line 2") if l1 else ZERO
        method = "fraction"
    l3 = l1 - l2
    l5 = l3 + l4
    if l6 > l5:
        raise refuse('Form 1041', '6', "Schedule A line 6 can't be more than line 5.", "Schedule A line 6 can't be more than line 5.")
    l7 = l5 - l6
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7,
            "line2_method": method, "page1_line13": l7}


def schedule_b_line2(*, tax_exempt_interest_received, schedule_a_line2="0.00",
                     section_212_allocable="0.00", interest_expense_allocable="0.00"):
    """Schedule B line 2, adjusted tax-exempt interest (Steps 1 and 2)."""
    received = _amt("tax-exempt interest received", tax_exempt_interest_received)
    step1 = (_amt("Schedule A line 2", schedule_a_line2)
             + _amt("section 212 expenses allocable to tax-exempt interest", section_212_allocable)
             + _amt("interest expense allocable to tax-exempt interest", interest_expense_allocable))
    if step1 > received:
        raise refuse('Form 1041', '2', "Schedule B line 2: the Step 1 total is more than the tax-exempt "
                         "interest received; the instructions give no rule for that, so it's "
                         "refused.", "Schedule B line 2: the Step 1 total is more than the tax-exempt "
                         "interest received; the instructions give no rule for that, so it's "
                         "refused.")
    return {"step1": step1, "2": received - step1}


def schedule_b_line4(*, schedule_a_line4, section_1202_allocable="0.00"):
    l4 = _amt("Schedule A line 4", schedule_a_line4)
    ex = _amt("section 1202 exclusion allocable to Schedule A line 4", section_1202_allocable)
    if ex > l4:
        raise refuse('Form 1041', '4', "Schedule B line 4: the section 1202 exclusion is more than Schedule A "
                         "line 4.", "Schedule B line 4: the section 1202 exclusion is more than Schedule A "
                         "line 4.")
    return l4 - ex


def schedule_b_line5(*, schedule_a_line1, charity_gain_in_accounting_income="0.00",
                     dni_income_items=None, instrument_amount=None,
                     section_1202_allocable="0.00"):
    """Schedule B line 5: capital gains included on Schedule A line 1.

    charity_gain_in_accounting_income: net capital gain included in accounting income (not
    allocated to corpus) and given to charity. dni_income_items: all items of income included in
    DNI, that gain included. instrument_amount: the gain the governing instrument says was used.
    """
    l1 = _amt("Schedule A line 1", schedule_a_line1)
    ex = _amt("section 1202 exclusion allocable to Schedule A line 1", section_1202_allocable)
    if instrument_amount is not None:
        gain = _amt("Schedule B line 5 (governing instrument)", instrument_amount)
        if gain > l1:
            raise refuse('Form 1041', '5', "Schedule B line 5 can't be more than Schedule A line 1.", "Schedule B line 5 can't be more than Schedule A line 1.")
    else:
        num = _amt("net capital gain in accounting income given to charity",
                   charity_gain_in_accounting_income)
        if num and dni_income_items is None:
            raise refuse('Form 1041', '5', "Schedule B line 5 needs the total of income items included in DNI.", "Schedule B line 5 needs the total of income items included in DNI.")
        den = _amt("income items included in DNI",
                   dni_income_items if dni_income_items is not None else "0")
        gain = _allocate(l1, num, den, "Schedule B line 5") if num else ZERO
    if ex > gain:
        raise refuse('Form 1041', '5', "Schedule B line 5: the section 1202 exclusion is more than the gain.", "Schedule B line 5: the section 1202 exclusion is more than the gain.")
    return gain - ex
