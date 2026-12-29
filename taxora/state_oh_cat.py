"""Ohio Commercial Activity Tax (CAT), calendar year 2025 (Form CAT 12, eForm).

Official sources (references/state-local/US-OH/2025; SHA-256 in data/oh-2025-sources-sha256.json):
  cat-eforms-return-guide.pdf - tax.ohio.gov eForms guide: choose CAT 12 to file the CAT return; the taxpayer
      keys only line 1 (taxable gross receipts) and lines 2-6 are populated by the eForm;
  cat1-instructions.pdf - CAT 1 INS Rev. 11/23: the annual taxable gross receipts threshold is $6,000,000 for
      2025 and thereafter;
  2025annualreport.pdf - Ohio Department of Taxation Fiscal Year 2025 Annual Report: the CAT rate is 0.26%
      (.0026) of Ohio taxable gross receipts after subtracting the annual exclusion; from 2025 the annual
      exclusion is $6,000,000; the annual minimum tax was eliminated from 2024; quarterly returns are due
      May 10, August 10, November 10 and February 10 and are filed electronically through the Ohio Business
      Gateway.
The official tax.ohio.gov CAT pages state the same 2025 rules: more than $6,000,000 of taxable gross receipts
is required to be subject to the CAT, the rate is .26%, the full exclusion applies to the first calendar
quarter return and any unused exclusion carries forward to later quarters in the same calendar year, and only
quarterly returns may be filed for periods beginning on and after January 1, 2024 (annual filing ended with
2023).

There is no official 2025 paper CAT return to print: Form CAT 12 is filed electronically. No print map is
built and no paper form is claimed. The workpaper below applies the official 2025 exclusion and rate quarter
by quarter; line 1 is the only input the eForm asks for and lines 2-6 are populated by the eForm.

Refused: unreviewed input and negative receipts. A year with $6,000,000 or less of taxable gross receipts is
reported as filing_required False with zero tax (the official 2025 guidance says no return is required).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "OH CAT 12"
YEAR = 2025
EXCLUSION = Decimal("6000000")
RATE = Decimal("0.0026")
CENT = Decimal("0.01")
DUE = ("May 10, 2025", "August 10, 2025", "November 10, 2025", "February 10, 2026")
SOURCES = {
    "eform_guide": "references/state-local/US-OH/2025/cat-eforms-return-guide.pdf",
    "cat1_instructions": "references/state-local/US-OH/2025/cat1-instructions.pdf",
    "annual_report": "references/state-local/US-OH/2025/2025annualreport.pdf",
}

ENTRY_CAPTIONS = {
    "q1": "First quarter 2025 Ohio taxable gross receipts (CAT 12 line 1)",
    "q2": "Second quarter 2025 Ohio taxable gross receipts (CAT 12 line 1)",
    "q3": "Third quarter 2025 Ohio taxable gross receipts (CAT 12 line 1)",
    "q4": "Fourth quarter 2025 Ohio taxable gross receipts (CAT 12 line 1)",
}


def _receipts(value, label):
    try:
        raw = money("0" if value in (None, "") else str(value))
    except Exception:
        raise refuse(FORM, label, f"{FORM} {label} is not a dollar amount.", "Enter a dollar amount, for example 2000000.00.") from None
    amount = raw.quantize(CENT, rounding=ROUND_HALF_UP)
    if amount < 0:
        raise refuse(FORM, label, f"{FORM} {label} cannot be negative.", "Enter the taxable gross receipts as zero or more.")
    return amount


def compute_oh_cat(*, q1="0", q2="0", q3="0", q4="0", reviewed=False):
    """Calendar year 2025 CAT workpaper: quarterly taxable gross receipts, exclusion carryforward and 0.26% tax.

    The 2025 exclusion ($6,000,000) is applied in full on the first quarter return and any unused amount
    carries forward to later quarters of the same calendar year. Returns are quarterly only for 2025.
    """
    require_state_package("OH")
    if not reviewed:
        raise refuse(FORM, "Review", f"{FORM} input must be reviewed.", "Review every entered amount before calculating.")
    receipts = [_receipts(v, f"line 1 quarter {n} taxable gross receipts") for n, v in enumerate((q1, q2, q3, q4), 1)]
    left = EXCLUSION
    out = {"year": YEAR, "tax_rate": RATE, "annual_exclusion": EXCLUSION}
    annual_tax = Decimal("0.00")
    for number, gross in enumerate(receipts, 1):
        applied = min(gross, left)
        left -= applied
        net = gross - applied
        tax = (net * RATE).quantize(CENT, rounding=ROUND_HALF_UP)
        annual_tax += tax
        out[f"q{number}"] = {
            "line_1_taxable_gross_receipts": gross,
            "exclusion_applied": applied,
            "net_taxable_gross_receipts": net,
            "tax": tax,
            "exclusion_carried_forward": left,
            "due": DUE[number - 1],
        }
    annual = sum(receipts, Decimal("0"))
    out.update({
        "annual_taxable_gross_receipts": annual,
        "annual_net_taxable_gross_receipts": annual - EXCLUSION if annual > EXCLUSION else Decimal("0"),
        "annual_tax": annual_tax,
        "filing_required": annual > EXCLUSION,
        "electronic_only": True,
        "note": ("Form CAT 12 is filed electronically through the Ohio Business Gateway / OH|TAX eForms; "
                 "there is no official 2025 paper return to print. The eForm populates lines 2-6 from line 1."),
        "verification": "Official pinned 2025 Ohio CAT sources: CAT 12 eForms guide, CAT 1 instructions (2025 $6,000,000 threshold) and the FY 2025 Annual Report (0.26% rate, exclusion, quarterly filing and due dates).",
        "sources": dict(SOURCES),
    })
    return out
