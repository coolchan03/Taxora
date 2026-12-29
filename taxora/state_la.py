"""Louisiana individual (IT-540) and corporate (CIT-620 Schedule H) tax workpapers, tax year 2025 only.

Pinned to printed Louisiana Department of Revenue 2025 instructions and forms:
- IT-540 instructions (IT540i-WEB-2025-Revised-7-26.pdf): flat 3% rate; standard deduction
  $12,500 for filing status 1 or 3 and $25,000 for 2, 4 or 5; Line 11 rounds to the nearest dollar.
- IT-540 form (IT540WEB-BC-2025-F.pdf): Line 10 = Line 7 - Line 8 - Line 9D, floor 0; Line 11 = Line 10 x .03.
- CIT-620 instructions (Cit620i-2025-revised 4-10-2026 FINAL.pdf) and CIT-620 WEB-BC form
  (Cit620WEB-BC-2025-revised 4-10-26-F FINAL.pdf): Schedule H Line 2 = Line 1 x 5.5%, rounded to nearest dollar.
  Schedule H-1 (3% pass-through election) is out of scope here and is refused. Schedule H Lines 3-12
  apply priority credits/payments in printed order, floored at zero, and compute separate tax due/overpayment.

Anything outside these pinned rules is refused with a diagnostic. No other year, filing
status, election or rate is inferred. Money is integer dollars; rounding is half-up.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP
from taxora.release_scope import require_state_package

YEAR = 2025
IT540_SOURCES = (
    "IT-540 instructions 2025 (IT540i-WEB-2025-Revised-7-26.pdf)",
    "IT-540 form 2025 (IT540WEB-BC-2025-F.pdf)",
)
CIT620_SOURCES = (
    "CIT-620 instructions 2025 (Cit620i-2025-revised 4-10-2026 FINAL.pdf)",
    "CIT-620 WEB-BC form 2025 (Cit620WEB-BC-2025-revised 4-10-26-F FINAL.pdf)",
)
CIT620_SOURCE_HASHES = (
    {"name": "Cit620i-2025-revised 4-10-2026 FINAL.pdf",
     "sha256": "92b1336aea4720c8530263b0f5d738569c75b4046c4fba125d64d3fc2d84322e"},
    {"name": "Cit620WEB-BC-2025-revised 4-10-26-F FINAL.pdf",
     "sha256": "33ee7eaf0263191eb70b1c75c3470f806d356808525ed4d90baf0b29f8747965"},
)
INDIVIDUAL_RATE = Decimal("0.03")
CORPORATE_RATE = Decimal("0.055")
STANDARD_DEDUCTION = {1: 12500, 3: 12500, 2: 25000, 4: 25000, 5: 25000}


class LaUnsupported(DiagnosticError):
    """No pinned rule exists for the requested year or scope."""
    default_form = 'Louisiana IT-540'
    default_fix = 'Use only the supported Louisiana IT-540 tax years and inputs named in the message.'


class LaInvalidInput(DiagnosticError):
    """An input is missing, malformed or outside the printed form's domain."""
    default_form = 'Louisiana IT-540'
    default_fix = 'Enter the Louisiana IT-540 amount named in the message in whole dollars, then recalculate.'


def _int(name, value):
    if type(value) is not int:
        raise LaInvalidInput(f"{name} must be an integer dollar amount.")
    return value


def _round_dollar(amount):
    return int(Decimal(amount).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def la_status(kind, year):
    require_state_package("LA")
    if kind not in ("individual", "corporate"):
        raise LaInvalidInput("Louisiana kind must be 'individual' or 'corporate'.")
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
    require_state_package("LA")
    if year != YEAR:
        raise LaUnsupported(f"No pinned Louisiana individual rule for tax year {year}; only 2025 is verified.")
    if filing_status not in STANDARD_DEDUCTION:
        raise LaInvalidInput("Louisiana filing status must be 1 through 5 as printed on IT-540.")
    line7 = _int("Line 7 (Louisiana income)", line7)
    line9d = _int("Line 9D (excess federal itemized deductions)", line9d)
    if line9d < 0:
        raise LaInvalidInput("Line 9D cannot be negative.")
    line8 = STANDARD_DEDUCTION[filing_status]
    line10 = max(0, line7 - line8 - line9d)
    line11 = _round_dollar(Decimal(line10) * INDIVIDUAL_RATE)
    return {
        "year": year, "filing_status": filing_status,
        "line7": line7, "line8": line8, "line9d": line9d,
        "line10": line10, "line11": line11,
        "sources": IT540_SOURCES,
    }


def corporate_income_tax(period_start_year, taxable_income, *, schedule_h_inputs=None):
    require_state_package("LA")
    if period_start_year != YEAR:
        raise LaUnsupported(
            f"No pinned Louisiana corporate rule for periods beginning {period_start_year}; only 2025 is verified.")
    taxable_income = _int("Schedule H Line 1 (net taxable income)", taxable_income)
    negative = taxable_income < 0
    base = max(0, taxable_income)
    tax = _round_dollar(Decimal(base) * CORPORATE_RATE)
    if schedule_h_inputs is None:
        schedule_h_inputs = {}
    if type(schedule_h_inputs) is not dict:
        raise LaInvalidInput("Schedule H reviewed inputs must be an object.")
    schedule_h = corporate_schedule_h_settlement(tax, **schedule_h_inputs)
    return {
        "period_start_year": period_start_year,
        "taxable_income": taxable_income,
        "negative_taxable_income": negative,
        "rate": str(CORPORATE_RATE),
        "tax": tax,
        "schedule_h": schedule_h,
        "sources": CIT620_SOURCES,
        "source_hashes": CIT620_SOURCE_HASHES,
    }


IT540_SETTLEMENT_SOURCES = (
    "IT-540 instructions 2025 (IT540i-WEB-2025-Revised-7-26.pdf), Line 13 and Lines 18-22, pinned sha256 "
    "b301af5be15b42c50f92c8849f36ab251ed84ca509858927775857f84967fbe2",
)


def it540_credit_settlement(*, line11_tax, line12_priority1, line14_child_care_refundable=0,
                            line15_school_readiness_refundable=0, line16_earned_income=0,
                            line17_other_priority2=0, line21_priority3_nonrefundable=0):
    """Compute IT-540 Lines 13 and 18-22 (2025) from reviewed line amounts.

    Line 13 = Line 11 - Line 12, floor 0. Line 18 = Lines 14, 15, 16 and 17 (14A and 14B are not
    added). Line 19 = Line 13 - Line 18 (floor 0); Line 20 = Line 18 - Line 13 (floor 0).
    Line 21 is the Schedule J total limited to Line 19 as printed; Line 22 = Line 19 - Line 21.

    Entered, not computed: Lines 12, 14, 15, 16, 17 and 21 are reviewed amounts from their own
    worksheets and schedules (Schedule C, the child care and school readiness worksheets, the
    earned income credit, Schedule F and Schedule J). Not built: the "not required to file a federal
    return" shortcut, and Lines 23 onward (use tax, payments, overpayment, penalties and interest).
    Negative amounts and non-integer amounts are refused.
    """
    require_state_package("LA")
    amounts = {
        "Line 11 (tax)": line11_tax,
        "Line 12 (Schedule C priority 1 credits)": line12_priority1,
        "Line 14 (refundable child care credit)": line14_child_care_refundable,
        "Line 15 (refundable school readiness credit)": line15_school_readiness_refundable,
        "Line 16 (Louisiana earned income credit)": line16_earned_income,
        "Line 17 (Schedule F priority 2 credits)": line17_other_priority2,
        "Line 21 (Schedule J priority 3 credits)": line21_priority3_nonrefundable,
    }
    values = {label: _int(label, value) for label, value in amounts.items()}
    if any(value < 0 for value in values.values()):
        raise LaInvalidInput("IT-540 settlement lines cannot be negative; enter reviewed amounts only.")
    line11 = values["Line 11 (tax)"]
    line12 = values["Line 12 (Schedule C priority 1 credits)"]
    line18 = (values["Line 14 (refundable child care credit)"]
              + values["Line 15 (refundable school readiness credit)"]
              + values["Line 16 (Louisiana earned income credit)"]
              + values["Line 17 (Schedule F priority 2 credits)"])
    line13 = max(line11 - line12, 0)
    line19 = max(line13 - line18, 0)
    line20 = max(line18 - line13, 0)
    line21 = min(values["Line 21 (Schedule J priority 3 credits)"], line19)
    line22 = line19 - line21
    return {
        "13": line13, "18": line18, "19": line19, "20": line20, "21": line21, "22": line22,
        "sources": IT540_SETTLEMENT_SOURCES,
    }


def corporate_schedule_h_settlement(line2_tax, *, line3_priority1=0, line5_priority2=0,
                                    line8_priority3=0, line10b_priority4=0,
                                    line10c_carryforward=0, line10d_estimated=0,
                                    line10e_extension=0):
    """Compute 2025 CIT-620 Schedule H lines 2-12 from reviewed amounts.

    Credit schedules and eligibility are not computed here; callers must supply their
    reviewed totals. Schedule H-1 composite treatment and penalties/interest remain out of scope.
    """
    require_state_package("LA")
    names = {
        "line2": line2_tax, "line3": line3_priority1, "line5": line5_priority2,
        "line8": line8_priority3, "line10b": line10b_priority4,
        "line10c": line10c_carryforward, "line10d": line10d_estimated,
        "line10e": line10e_extension,
    }
    values = {name: _int(f"Schedule H {name}", value) for name, value in names.items()}
    if any(value < 0 for value in values.values()):
        raise LaInvalidInput("Schedule H tax, credits, and payments cannot be negative.")
    line2 = values["line2"]
    line4 = max(line2 - values["line3"], 0)
    line6 = max(line4 - values["line5"], 0)
    line7 = max(values["line5"] - line4, 0)
    line9 = max(line6 - values["line8"], 0)
    line10f = (line7 + values["line10b"] + values["line10c"]
               + values["line10d"] + values["line10e"])
    line11 = max(line10f - line9, 0)
    line12 = max(line9 - line10f, 0)
    return {
        "2": line2, "3": values["line3"], "4": line4, "5": values["line5"],
        "6": line6, "7": line7, "8": values["line8"], "9": line9,
        "10A": line7, "10B": values["line10b"], "10C": values["line10c"],
        "10D": values["line10d"], "10E": values["line10e"], "10F": line10f,
        "11": line11, "12": line12, "sources": CIT620_SOURCE_HASHES,
    }
