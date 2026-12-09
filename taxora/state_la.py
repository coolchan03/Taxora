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
IT540_SOURCE_EVIDENCE = (
    {"title": IT540_SOURCES[0], "url": "https://dam.ldr.la.gov/taxforms/IT540i-WEB-2025-Revised-7-26.pdf",
     "sha256": "b301af5be15b42c50f92c8849f36ab251ed84ca509858927775857f84967fbe2"},
    {"title": IT540_SOURCES[1], "url": "https://dam.ldr.la.gov/taxforms/IT540WEB-BC-2025-F.pdf",
     "sha256": "e6b029c3a113b55f308c4b58fc1d67b5f4eb26079b2247290483fa9673a0cd09"},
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


def _required_amount(inputs, name, default=None):
    value = inputs.get(name, default)
    if value is None:
        raise LaInvalidInput(f"IT-540 {name} is required for this calculation.",
            form="Louisiana IT-540", line=name.removeprefix("line"),
            fix=f"Enter the reviewed amount for IT-540 {name}.")
    amount = _int(name, value)
    if amount < 0:
        raise LaInvalidInput(f"IT-540 {name} cannot be negative.", form="Louisiana IT-540",
            line=name.removeprefix("line"), fix=f"Enter zero or a nonnegative amount for IT-540 {name}.")
    return amount


def individual_return(year, filing_status, inputs):
    """Compute reviewed IT-540 line arithmetic from complete, explicit input amounts."""
    if type(inputs) is not dict:
        raise LaInvalidInput("IT-540 inputs must be an object.", form="Louisiana IT-540",
            line="inputs", fix="Provide the reviewed IT-540 line inputs as an object.")
    line7 = _required_amount(inputs, "line7")
    line9d = _required_amount(inputs, "line9d")
    base = individual_income_tax(year, filing_status, line7, line9d)
    federal_filing_required = inputs.get("federal_filing_required")
    if type(federal_filing_required) is not bool:
        raise LaInvalidInput("Federal filing requirement must be explicitly reviewed.",
            form="Louisiana IT-540", line="13", fix="Confirm whether a federal return is required.")
    line12 = _required_amount(inputs, "line12")
    line13 = max(0, base["line11"] - line12) if federal_filing_required else 0
    refundable = {number: _required_amount(inputs, f"line{number}")
                  for number in (14, 15, 16, 17)}
    line18 = sum(refundable.values())
    line19 = max(0, line13 - line18)
    line20 = max(0, line18 - line13)
    line21 = min(line19, _required_amount(inputs, "line21"))
    line22 = max(0, line19 - line21)
    use_tax = _required_amount(inputs, "line23a")
    road_fee = _required_amount(inputs, "line23b")
    line24 = line22 + use_tax + road_fee
    payments = {number: _required_amount(inputs, f"line{number}")
                for number in (26, 27, 28, 29, 30)}
    line31 = line20 + sum(payments.values())
    line32 = max(0, line31 - line24)
    penalty = _required_amount(inputs, "line33")
    line34 = max(0, line32 - penalty)
    donation = _required_amount(inputs, "line35")
    if donation > line34:
        raise LaInvalidInput("IT-540 line 35 cannot exceed line 34.", form="Louisiana IT-540",
            line="35", fix="Reduce line 35 donations to no more than the line 34 adjusted overpayment.")
    line36 = line34 - donation
    line37 = _required_amount(inputs, "line37")
    if line37 > line36:
        raise LaInvalidInput("IT-540 line 37 cannot exceed line 36.", form="Louisiana IT-540",
            line="37", fix="Reduce the credit-forward amount to no more than line 36.")
    line38 = line36 - line37
    line39 = max(0, line24 - line31)
    additional = {number: _required_amount(inputs, f"line{number}")
                  for number in (40, 41, 42, 43, 44, 45, 46)}
    excess_overpayment_penalty = max(0, penalty - line32)
    if excess_overpayment_penalty and any(additional[number] for number in (43, 44, 45)):
        raise LaInvalidInput("IT-540 lines 43-45 must be zero when line 33 exceeds line 32.",
            form="Louisiana IT-540", line="43-45",
            fix="When the line 33 penalty exceeds the overpayment, enter zero on lines 43-45 and recalculate line 47.")
    line39 += excess_overpayment_penalty
    line47 = line39 + sum(additional.values())
    lines = {
        "line7": line7, "line8": base["line8"], "line9d": line9d,
        "line10": base["line10"], "line11": base["line11"], "line12": line12,
        "line13": line13, **{f"line{n}": refundable[n] for n in refundable},
        "line18": line18, "line19": line19, "line20": line20, "line21": line21,
        "line22": line22, "line23a": use_tax, "line23b": road_fee, "line24": line24,
        "line25": line20, **{f"line{n}": payments[n] for n in payments},
        "line31": line31, "line32": line32, "line33": penalty, "line34": line34,
        "line35": donation, "line36": line36, "line37": line37, "line38": line38,
        "line39": line39, **{f"line{n}": additional[n] for n in additional}, "line47": line47,
    }
    return {"year": year, "filing_status": filing_status, "lines": lines,
            "sources": IT540_SOURCES, "source_evidence": IT540_SOURCE_EVIDENCE,
            "federal_filing_required": federal_filing_required, "can_file": False}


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
