"""Form 1120-PC (2025) page 1: tax computation and payments, lines 1 through 20.

Sources and licence:
- Line numbers and captions: the printed 2025 Form 1120-PC page 1 (references/federal/irs/2025/f1120pc--2025.pdf).
  U.S. government work. Captions were read from the extracted PDF text.
- OpenTaxSolver has no Form 1120-PC code; nothing is copied from it.

Built here (arithmetic as printed):
  4  = 3a + 3b + 3c + 3d + 3e + 3z        ("Add lines 3a through 3z")
  7  = 4 + 5 + 6                          ("Add lines 4 through 6")
  9  = 8a + 8b + 8c + 8d + 8e             ("Add lines 8a through 8e")
  10 = 7 - 9                              ("Subtract line 9 from line 7")
  14 = 13a + 13b + 13z                    ("Total. Add lines 13a through 13z")
  15a = 10 + 11 + 12 + 14                 ("Total tax. Add lines 10, 11, 12, and 14")
  17 = 16a + 16b + 16c + 16d + 16e + 16f + 16g + 16z   ("Combine lines 16a through 16z")
  19 = (15a + 15b + 18) - 17 when positive; amount owed
  20 = 17 - (15a + 15b + 18) when positive; overpayment

Not built here:
- Line 1 (taxable income) comes from Schedule A, line 37; Schedule A is not built, so line 1 is entered.
- Line 3a (income tax) is entered. The 21% rate is not applied here; it belongs with the Schedule A chain.
- Line 21 (refund routing and account details) is outside this module.
Rules: every printed input is entered explicitly; blanks are never zero, and dependent totals are left None.
"""
from decimal import Decimal

from taxora.money import money

PAGE1_LINES = (
    ("1", "Taxable income (Schedule A, line 37)"),
    ("2", "Taxable investment income for electing small companies (Schedule B, line 21)"),
    ("3a", "Income tax (see instructions)"),
    ("3b", "Section 1291 tax from Form 8621"),
    ("3c", "Additional tax under section 197(f)"),
    ("3d", "Base erosion minimum tax from Form 8991"),
    ("3e", "Amount from Form 4255, Part I, line 3, column (q)"),
    ("3z", "Other chapter 1 tax"),
    ("4", "Total income tax. Add lines 3a through 3z"),
    ("5", "Enter amount of tax that a reciprocal must include (see instructions)"),
    ("6", "Corporate alternative minimum tax from Form 4626, Part II, line 13 (attach Form 4626)"),
    ("7", "Add lines 4 through 6"),
    ("8a", "Foreign tax credit (attach Form 1118)"),
    ("8b", "Credit from Form 8834 (attach Form 8834)"),
    ("8c", "General business credit (see instructions--attach Form 3800)"),
    ("8d", "Credit for prior year minimum tax (attach Form 8827)"),
    ("8e", "Bond credits from Form 8912"),
    ("9", "Total credits. Add lines 8a through 8e"),
    ("10", "Subtract line 9 from line 7"),
    ("11", "Foreign corporations--Tax on income not connected with U.S. business"),
    ("12", "Personal holding company tax (attach Schedule PH (Form 1120))"),
    ("13a", "Amount from Form 4255, Part I, line 3, column (r)"),
    ("13b", "Recapture of low-income housing credit (attach Form 8611)"),
    ("13z", "Other (see instructions--attach statement)"),
    ("14", "Total. Add lines 13a through 13z"),
    ("15a", "Total tax. Add lines 10, 11, 12, and 14"),
    ("15b", "First installment of section 1062 applicable net tax liability. Enter amount from Form 1062, line 15"),
    ("16a", "Preceding year's overpayment credited to current year"),
    ("16b", "Current year's estimated tax payments (see instructions)"),
    ("16c", "Current year's refund applied for on Form 4466"),
    ("16d", "Tax deposited with Form 7004"),
    ("16e", "Credit by reciprocal for tax paid by attorney-in-fact under section 835(d)"),
    ("16f", "Elective payment election amount from Form 3800"),
    ("16g", "Section 1062 applicable net tax liability. Enter amount from Form 1062, line 14"),
    ("16z", "Other credits and payments"),
    ("17", "Total payments, refundable credits, and section 1062 net tax liability. Combine lines 16a through 16z"),
    ("18", "Estimated tax penalty (see instructions). Check if Form 2220 is attached"),
    ("19", "Amount owed. If line 17 is smaller than the total of lines 15a, 15b, and 18, enter amount owed"),
    ("20", "Overpayment. If line 17 is larger than the total of lines 15a, 15b, and 18, enter amount overpaid"),
)

INPUT_LINES = ("1", "2", "3a", "3b", "3c", "3d", "3e", "3z", "5", "6", "8a", "8b", "8c", "8d", "8e",
               "11", "12", "13a", "13b", "13z", "15b", "16a", "16b", "16c", "16d", "16e", "16f", "16g", "16z", "18")
COMPUTED_LINES = ("4", "7", "9", "10", "14", "15a", "17", "19", "20")
_KEYS = {k for k, _ in PAGE1_LINES}


class Form1120PCError(ValueError):
    """Raised for a key that is not a printed page 1 line of Form 1120-PC."""


def _m(value):
    return money(value) if isinstance(value, str) else money(str(value))


def _sum(values, keys):
    total = Decimal("0.00")
    for k in keys:
        if values.get(k) is None:
            return None
        total += _m(values[k])
    return total


def compute_page1(values):
    """Return (lines, incomplete) for Form 1120-PC page 1; lines maps computed keys to Decimal or None."""
    for k in values:
        if k not in _KEYS:
            raise Form1120PCError(f"Form 1120-PC page 1 line {k!r} is not a printed line; refusing it.")
    if any(k in COMPUTED_LINES for k in values):
        raise Form1120PCError("Computed lines cannot be entered; they are derived from the inputs.")
    incomplete = [k for k in INPUT_LINES if values.get(k) is None]
    out = {}
    out["4"] = _sum(values, ("3a", "3b", "3c", "3d", "3e", "3z"))
    out["7"] = None if out["4"] is None or values.get("5") is None or values.get("6") is None \
        else out["4"] + _m(values["5"]) + _m(values["6"])
    out["9"] = _sum(values, ("8a", "8b", "8c", "8d", "8e"))
    out["10"] = None if out["7"] is None or out["9"] is None else out["7"] - out["9"]
    out["14"] = _sum(values, ("13a", "13b", "13z"))
    out["15a"] = None if out["10"] is None or values.get("11") is None or values.get("12") is None \
        or out["14"] is None else out["10"] + _m(values["11"]) + _m(values["12"]) + out["14"]
    out["17"] = _sum(values, ("16a", "16b", "16c", "16d", "16e", "16f", "16g", "16z"))
    if out["15a"] is None or values.get("15b") is None or values.get("18") is None or out["17"] is None:
        out["19"] = None
        out["20"] = None
    else:
        due = out["15a"] + _m(values["15b"]) + _m(values["18"])
        out["19"] = max(due - out["17"], Decimal("0.00"))
        out["20"] = max(out["17"] - due, Decimal("0.00"))
    return out, incomplete
