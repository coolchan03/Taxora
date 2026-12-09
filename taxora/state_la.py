"""Louisiana individual (IT-540) and corporate (CIT-620 Schedule H) tax workpapers, tax year 2025 only.

Pinned to printed Louisiana Department of Revenue 2025 instructions and forms:
- IT-540 instructions (IT540i-WEB-2025-Revised-7-26.pdf): flat 3% rate; standard deduction
  $12,500 for filing status 1 or 3 and $25,000 for 2, 4 or 5; Line 11 rounds to the nearest dollar.
- IT-540 form (IT540WEB-BC-2025-F.pdf): Line 10 = Line 7 - Line 8 - Line 9D, floor 0; Line 11 = Line 10 x .03.
- CIT-620 instructions (Cit620i-2025-revised 4-10-2026 FINAL.pdf) and CIT-620 WEB-BC form
  (Cit620WEB-BC-2025-revised 4-10-26-F FINAL.pdf): Schedule H Line 2 = Line 1 x 5.5%, rounded to nearest dollar.
  Schedule H-1 (3% pass-through election) is out of scope here and is refused.

Anything outside these pinned rules is refused with a diagnostic. No other year, filing
status, election or rate is inferred. Money is integer dollars; rounding is half-up.
"""
from decimal import Decimal, ROUND_HALF_UP
from .diagnostics import DiagnosticError, make

YEAR = 2025
IT540_SOURCES = (
    "IT-540 instructions 2025 (IT540i-WEB-2025-Revised-7-26.pdf)",
    "IT-540 form 2025 (IT540WEB-BC-2025-F.pdf)",
)
CIT620_SOURCES = (
    "CIT-620 instructions 2025 (Cit620i-2025-revised 4-10-2026 FINAL.pdf)",
    "CIT-620 WEB-BC form 2025 (Cit620WEB-BC-2025-revised 4-10-26-F FINAL.pdf)",
)
INDIVIDUAL_RATE = Decimal("0.03")
CORPORATE_RATE = Decimal("0.055")
STANDARD_DEDUCTION = {1: 12500, 3: 12500, 2: 25000, 4: 25000, 5: 25000}


class LaUnsupported(DiagnosticError):
    """No pinned Louisiana rule exists for this year or computation scope."""

    def __init__(self, message, *, form="Louisiana return", line="tax year"):
        super().__init__(make("blocker", form, line, message,
            "Use a tax year and Louisiana form supported by a verified rule package."))


class LaInvalidInput(DiagnosticError):
    """Backward-compatible structured refusal for invalid Louisiana inputs."""

    def __init__(self, message, *, form="Louisiana return", line="input", fix=None):
        super().__init__(make("blocker", form, line, message,
            fix or "Correct the reviewed Louisiana return input and recalculate."))


def _int(name, value):
    if type(value) is not int:
        raise LaInvalidInput(f"{name} must be an integer dollar amount.", line=name,
            fix=f"Enter a whole-dollar amount for {name}.")
    return value


def _round_dollar(amount):
    return int(Decimal(amount).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def la_status(kind, year):
    if kind not in ("individual", "corporate"):
        raise LaInvalidInput("Louisiana kind must be 'individual' or 'corporate'.",
            line="return type", fix="Choose the Louisiana individual or corporate return.")
    if year != YEAR:
        return {
            "kind": kind, "year": year, "status": "unsupported",
            "reason": f"No pinned Louisiana {kind} rule for tax year {year}; only 2025 is verified.",
        }
    return {
        "kind": kind, "year": year, "status": "pinned_2025",
        "sources": IT540_SOURCES if kind == "individual" else CIT620_SOURCES,
    }


def individual_income_tax(year, filing_status, line7, line9d=0):
    if year != YEAR:
        raise LaUnsupported(f"No pinned Louisiana individual rule for tax year {year}; only 2025 is verified.",
            form="Louisiana IT-540", line="tax year")
    if filing_status not in STANDARD_DEDUCTION:
        raise LaInvalidInput("Louisiana filing status must be 1 through 5 as printed on IT-540.",
            form="Louisiana IT-540", line="filing status",
            fix="Select filing status 1, 2, 3, 4, or 5 from the IT-540 instructions.")
    line7 = _int("Line 7 (Louisiana income)", line7)
    line9d = _int("Line 9D (excess federal itemized deductions)", line9d)
    if line9d < 0:
        raise LaInvalidInput("Line 9D cannot be negative.", form="Louisiana IT-540", line="9D",
            fix="Enter zero or a nonnegative excess federal itemized deduction on line 9D.")
    line8 = STANDARD_DEDUCTION[filing_status]
    line10 = max(0, line7 - line8 - line9d)
    line11 = _round_dollar(Decimal(line10) * INDIVIDUAL_RATE)
    return {
        "year": year, "filing_status": filing_status,
        "line7": line7, "line8": line8, "line9d": line9d,
        "line10": line10, "line11": line11,
        "sources": IT540_SOURCES,
    }


def corporate_income_tax(period_start_year, taxable_income):
    if period_start_year != YEAR:
        raise LaUnsupported(
            f"No pinned Louisiana corporate rule for periods beginning {period_start_year}; only 2025 is verified.",
            form="Louisiana CIT-620", line="tax period")
    taxable_income = _int("Schedule H Line 1 (net taxable income)", taxable_income)
    negative = taxable_income < 0
    base = max(0, taxable_income)
    tax = _round_dollar(Decimal(base) * CORPORATE_RATE)
    return {
        "period_start_year": period_start_year,
        "taxable_income": taxable_income,
        "negative_taxable_income": negative,
        "rate": str(CORPORATE_RATE),
        "tax": tax,
        "sources": CIT620_SOURCES,
    }
