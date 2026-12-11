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


class LaUnsupported(ValueError):
    """No pinned rule exists for the requested year or scope."""


class LaInvalidInput(ValueError):
    """An input is missing, malformed or outside the printed form's domain."""


def _int(name, value):
    if type(value) is not int:
        raise LaInvalidInput(f"{name} must be an integer dollar amount.")
    return value


def _round_dollar(amount):
    return int(Decimal(amount).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def la_status(kind, year):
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


def corporate_income_tax(period_start_year, taxable_income):
    if period_start_year != YEAR:
        raise LaUnsupported(
            f"No pinned Louisiana corporate rule for periods beginning {period_start_year}; only 2025 is verified.")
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


def individual_settlement(*, line11, line12="0", line19, line20="0", line21="0", line23a="0", line23b="0",
                          line25=None, line26="0", line27="0", line28="0", line29="0", line30="0", line33="0",
                          line35="0", line37="0", line40="0", line41="0", line42="0", line43="0", line44="0",
                          line45="0", line46="0", line14="0", line15="0", line16="0", line17="0"):
    """IT-540 settlement lines 13, 22, 24, 31, 32, 34 and 39 (item 84 draft; explicit-input).

    Printed rules (IT540WEB-BC-2025-F.pdf): line 13 = line 11 minus line 12 (zero if negative);
    line 22 = line 19 minus line 21; line 24 = lines 22, 23A and 23B; line 25 = line 20 (printed
    "enter the amount from Line 20", so the caller's line 20 is used when line25 is None);
    line 31 = lines 25 through 30; line 32 = line 31 minus line 24 if positive; line 34 = adjusted overpayment;
    line 39 = line 24 minus line 31 if positive.
    Line 19 (after refundable priority 2 credits) and line 20 come from IT-540 instructions that are not
    transcribed here; they are explicit inputs. Refusal: any negative input.
    """
    def d(name, v):
        val = Decimal(str(v))
        if val < 0:
            raise LaInvalidInput(f"{name} cannot be negative.")
        return val
    l11 = d("Line 11", line11)
    l12 = d("Line 12", line12)
    l13 = max(Decimal("0"), l11 - l12)
    l14 = d("Line 14", line14)
    l15 = d("Line 15", line15)
    l16 = d("Line 16", line16)
    l17 = d("Line 17", line17)
    l18 = l14 + l15 + l16 + l17                                    # printed: add Lines 14 and 15 through 17
    l19 = d("Line 19", line19)
    l20 = d("Line 20", line20)
    l21 = d("Line 21", line21)
    l22 = l19 - l21
    if l22 < 0:
        raise LaInvalidInput("Line 22 cannot be negative; check Line 21 against Line 19.")
    l23a = d("Line 23A", line23a)
    l23b = d("Line 23B", line23b)
    l24 = l22 + l23a + l23b
    l25v = l20 if line25 is None else d("Line 25", line25)
    l26 = d("Line 26", line26)
    l27 = d("Line 27", line27)
    l28 = d("Line 28", line28)
    l29 = d("Line 29", line29)
    l30 = d("Line 30", line30)
    l31 = l25v + l26 + l27 + l28 + l29 + l30
    l33 = d("Line 33", line33)
    l32 = max(Decimal("0"), l31 - l24)
    l34 = max(Decimal("0"), l32 - l33)
    l39 = max(Decimal("0"), l24 - l31)
    l35 = d("Line 35", line35)
    l36 = max(Decimal("0"), l34 - l35)                              # printed: subtract Line 35 from Line 34
    l37 = d("Line 37", line37)
    refund = max(Decimal("0"), l36 - l37)
    extra = [d(f"Line {n}", v) for n, v in
             ((40, line40), (41, line41), (42, line42), (43, line43), (44, line44), (45, line45), (46, line46))]
    l47 = l39 + sum(extra, Decimal("0"))                            # printed: add Lines 39 through 46
    return {"line13": str(l13), "line18": str(l18), "line22": str(l22), "line24": str(l24), "line31": str(l31),
            "line32": str(l32), "line34": str(l34), "line36": str(l36), "line37": str(l37),
            "refund": str(refund), "line39": str(l39), "line47": str(l47), "sources": IT540_SOURCES}
