"""Georgia 2025 Worksheet for Other State(s) Tax Credit (IT-511 Instructions Booklet, page 34).

Sources (pinned in data/ga-2025-sources-sha256.json): 2025 IT-511 Instructions Booklet `it511.pdf`, page 34 (worksheet read from the rendered
page) and Form 500 instructions for line 18 (credit goes on Form 500 line 18). The credit is for state (including Washington DC) and U.S. local
income tax only, imposed on net income; foreign local, city, province, country and U.S. Possession income taxes do not qualify.

Full-year residents:
  1 other state(s) AGI; 2 Georgia AGI (worksheet says line 10, Form 500); 3 ratio = line 1 / line 2; 4 Georgia standard or itemized deductions;
  5 Georgia credit for dependents (Form 500 line 14); 6 = 4 + 5; 7 = 6 x ratio; 8 = line 1 - line 7; 9 tax at Georgia rate (5.19%, rounded to
  the nearest dollar half up, as on Form 500 line 16); 10 tax shown on the other state return(s), reduced by credits allowed by the other
  states; 11 = lesser of 9 and 10 (entered on Form 500 line 18).

Part-year residents:
  1 income earned in other state(s) while a Georgia resident; 2 Georgia AGI (line 8, column C of Form 500, Schedule 3); 3 ratio = line 1 / line 2;
  4 Georgia standard or itemized deductions and Georgia dependent exemption after applying the ratio on Schedule 3 (line 13, Schedule 3, Form 500);
  5 = line 4 x ratio; 6 = line 1 - line 5; 7 tax at Georgia rate; 8 tax shown on the other state return(s) for income taxed by Georgia;
  9 = lesser of 7 and 8.

Refused (ValueError): a ratio above 100% (other-state income above Georgia AGI), a zero or negative Georgia AGI on line 2, a line 5 or 6
deduction above the line 1 income, negative amounts, an unreviewed input. The other-state tax on lines 10 / 8 must already be reduced by the
other state's credits (reviewed attestation).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")
RATE = Decimal("0.0519")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('State GA Other State Credit', 'n/a', f"Georgia other state tax credit {label} cannot be negative.", f"Georgia other state tax credit {label} cannot be negative.")
    return m


def _tax(taxable):
    if taxable <= 0:
        return ZERO
    return (taxable * RATE).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def _ratio(other_income, georgia_agi):
    if georgia_agi <= 0:
        raise refuse('State GA Other State Credit', '2', "Georgia other state tax credit line 2 Georgia AGI must be more than zero.", "Georgia other state tax credit line 2 Georgia AGI must be more than zero.")
    if other_income > georgia_agi:
        raise refuse('State GA Other State Credit', '1', "Georgia other state tax credit line 1 other-state income cannot exceed the Georgia AGI on line 2.", "Georgia other state tax credit line 1 other-state income cannot exceed the Georgia AGI on line 2.")
    return other_income / georgia_agi


def full_year_credit(*, other_state_income, georgia_agi, georgia_deductions, georgia_dependent_credit,
                     other_state_tax, reviewed=False):
    require_state_package("GA")
    if reviewed is not True:
        raise refuse('State GA Other State Credit', 'n/a', "Georgia other state tax credit requires an explicitly reviewed input set.", "Georgia other state tax credit requires an explicitly reviewed input set.")
    l1 = _a("line 1 other-state AGI", other_state_income)
    l2 = _a("line 2 Georgia AGI", georgia_agi)
    ratio = _ratio(l1, l2)
    l4 = _a("line 4 Georgia deductions", georgia_deductions)
    l5 = _a("line 5 Georgia dependent credit", georgia_dependent_credit)
    l6 = l4 + l5
    l7 = l6 * ratio
    if l7 > l1:
        raise refuse('State GA Other State Credit', '7', "Georgia other state tax credit line 7 cannot exceed line 1 other-state AGI.", "Georgia other state tax credit line 7 cannot exceed line 1 other-state AGI.")
    l8 = l1 - l7
    l9 = _tax(l8)
    l10 = _a("line 10 other-state tax", other_state_tax)
    l11 = min(l9, l10)
    return {"line1": l1, "line2": l2, "ratio": ratio, "line4": l4, "line5": l5, "line6": l6, "line7": l7,
            "line8": l8, "line9": l9, "line10": l10, "line11": l11, "form500_line18": l11}


def part_year_credit(*, other_state_income_resident, georgia_agi, schedule3_ratio_deduction,
                     other_state_tax, reviewed=False):
    require_state_package("GA")
    if reviewed is not True:
        raise refuse('State GA Other State Credit', 'n/a', "Georgia other state tax credit requires an explicitly reviewed input set.", "Georgia other state tax credit requires an explicitly reviewed input set.")
    l1 = _a("line 1 income earned in other states while a resident", other_state_income_resident)
    l2 = _a("line 2 Georgia AGI", georgia_agi)
    ratio = _ratio(l1, l2)
    l4 = _a("line 4 prorated Georgia deductions and dependent exemption", schedule3_ratio_deduction)
    l5 = l4 * ratio
    if l5 > l1:
        raise refuse('State GA Other State Credit', '5', "Georgia other state tax credit line 5 cannot exceed line 1 income.", "Georgia other state tax credit line 5 cannot exceed line 1 income.")
    l6 = l1 - l5
    l7 = _tax(l6)
    l8 = _a("line 8 other-state tax on income taxed by Georgia", other_state_tax)
    l9 = min(l7, l8)
    return {"line1": l1, "line2": l2, "ratio": ratio, "line4": l4, "line5": l5, "line6": l6, "line7": l7,
            "line8": l8, "line9": l9, "form500_line18": l9}
