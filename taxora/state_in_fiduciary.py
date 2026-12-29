"""Indiana 2025 Form IT-41 (Fiduciary Income Tax Return): main return lines 1-20.

Official pinned sources (references/state-local/US-IN/2025/, SHA-256 in data/in-2025-sources-sha256.json):
  IT41_2025.pdf (State Form 11458 R21 / 8-25) and IT41_booklet_2025.pdf (2025 IT-41 Fiduciary Income Tax Booklet).
Rules from the booklet (pp. 8-10): all entries are rounded to the nearest whole dollar (50 cents or more rounds up);
  line 1 may be a loss (negative); line 5 = 1+2+3+4; line 9 = 5-6-7-8; line 10 = 3% (.03) of line 9 when line 9
  is positive (blank when zero or less); line 12 = 10+11; line 15 = 13+14; line 16 = 12-15 when positive;
  line 20 = 15-12 when positive; line 19 = 16+17+18.
Entered, not computed: additions/add-backs (2), IRC section 965 income (3), federal NOL deduction (4), U.S.
  obligation interest (6), non-Indiana fiduciary income (7), Indiana NOL (8), other taxes from Schedule 1 (11),
  estimated tax paid (13), other credits (14), penalty (17) and interest (18). Schedule 1, the composite
  schedule, IT-40NOL and the ESBT computation are not built here.
Refused: unreviewed input, bad amounts, and negative amounts on lines that cannot be negative.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form IT-41"
FORM_FILE = "IT41_2025.pdf"
FORM_SHA256 = "b39f47ba7b603572ca38010ea6ce5588e9f212203f656ef4292ec690bdd062ec"
BOOKLET_FILE = "IT41_booklet_2025.pdf"
BOOKLET_SHA256 = "c222464fad374212dd09c32f1f8ce28ca4075a025ad84705c354e8469787ca73"
SOURCES = ("https://forms.in.gov/Download.aspx?id=16896", "https://forms.in.gov/Download.aspx?id=16903")
RATE = Decimal("0.03")

ENTRY_CAPTIONS = {
    "federal_taxable_income": "Line 1: Federal taxable income (Form 1041 line 23)",
    "additions": "Line 2: Indiana additions or add-backs",
    "section_965_income": "Line 3: IRC section 965 income",
    "federal_nol_deduction": "Line 4: Net operating loss deduction from federal return",
    "us_obligation_interest": "Line 6: Interest on U.S. government obligations",
    "non_indiana_income": "Line 7: Non-Indiana fiduciary income",
    "indiana_nol_deduction": "Line 8: Indiana portion of NOL deduction",
    "other_taxes": "Line 11: Other taxes from Schedule 1, line 6",
    "estimated_tax_paid": "Line 13: Fiduciary estimated tax paid",
    "other_credits": "Line 14: Other credits (enclose verification)",
    "penalty": "Line 17: Penalty",
    "interest": "Line 18: Interest",
}


def _line(name, value, *, signed=False):
    try:
        amount = whole(money("0" if value in (None, "") else value))
    except (ValueError, TypeError, ArithmeticError):
        raise refuse(FORM, name, f"{FORM} line {name}: enter a dollar amount.",
                     f"Type the amount for line {name} as a number.") from None
    if not amount.is_finite():
        raise refuse(FORM, name, f"{FORM} line {name}: enter a limited amount.",
                     f"Type the amount for line {name} as a number.")
    if amount < 0 and not signed:
        raise refuse(FORM, name, f"{FORM} line {name} cannot be negative.",
                     f"Enter zero or a positive amount on line {name}.")
    return amount


def compute_it41(*, federal_taxable_income, additions="0", section_965_income="0", federal_nol_deduction="0",
                 us_obligation_interest="0", non_indiana_income="0", indiana_nol_deduction="0",
                 other_taxes="0", estimated_tax_paid="0", other_credits="0", penalty="0", interest="0",
                 reviewed=False):
    """Indiana Form IT-41 lines 1-20 from reviewed whole-dollar entries."""
    require_state_package("IN")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    l = {
        "1": _line("1", federal_taxable_income, signed=True),
        "2": _line("2", additions),
        "3": _line("3", section_965_income),
        "4": _line("4", federal_nol_deduction),
        "6": _line("6", us_obligation_interest),
        "7": _line("7", non_indiana_income),
        "8": _line("8", indiana_nol_deduction),
        "11": _line("11", other_taxes),
        "13": _line("13", estimated_tax_paid),
        "14": _line("14", other_credits),
        "17": _line("17", penalty),
        "18": _line("18", interest),
    }
    l["5"] = l["1"] + l["2"] + l["3"] + l["4"]
    l["9"] = l["5"] - l["6"] - l["7"] - l["8"]
    l["10"] = whole(l["9"] * RATE) if l["9"] > 0 else ZERO
    l["12"] = l["10"] + l["11"]
    l["15"] = l["13"] + l["14"]
    l["16"] = max(ZERO, l["12"] - l["15"])
    l["19"] = l["16"] + l["17"] + l["18"]
    l["20"] = max(ZERO, l["15"] - l["12"])
    return {name: l[name] for name in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10",
                                       "11", "12", "13", "14", "15", "16", "17", "18", "19", "20")}
