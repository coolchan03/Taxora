"""Reviewed 2025 Mississippi resident Form 80-105 line arithmetic.

Income and adjustment lines, deductions, credits, withholding, and penalties must be
reviewed inputs. This module calculates only the printed arithmetic and 2025 tax
schedule; it does not determine eligibility or support nonresident returns.
"""
from decimal import Decimal, ROUND_HALF_UP

from .diagnostics import DiagnosticError, make

YEAR = 2025
FORM = "Mississippi Form 80-105"
VERSION = "2025.US-MS.80-105.0.1.0"
SOURCES = (
    {"title": "Mississippi 2025 Form 80-105", "url": "https://www.dor.ms.gov/sites/default/files/tax-forms/individual/80105258%201.pdf",
     "sha256": "57fa91016bf72d1ad734b83528985d8ea0a85501e4a0dbf1f44db83c6827d4fa"},
    {"title": "Mississippi 2025 Form 80-100 instructions", "url": "https://www.dor.ms.gov/sites/default/files/tax-forms/individual/80100251%202.pdf",
     "sha256": "f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824"},
)
FILING_EXEMPTION = {3: 12000, 4: 8000, 5: 6000}
STANDARD_DEDUCTION = {3: 2300, 4: 3400, 5: 2300}
INCOME_LINES = tuple(range(38, 49))
ADJUSTMENT_LINES = tuple(range(50, 65))


class MississippiIndividualError(DiagnosticError):
    """Structured, ValueError-compatible refusal for unsupported or invalid inputs."""

    def __init__(self, message, *, line="input", fix="Correct the reviewed Form 80-105 input and recalculate."):
        super().__init__(make("blocker", FORM, line, message, fix))


def _amount(inputs, line, *, signed=False):
    key = f"line{line}"
    value = inputs.get(key)
    if type(value) is not int:
        raise MississippiIndividualError(f"Line {line} must be an integer whole-dollar amount.",
            line=str(line), fix=f"Enter a whole-dollar reviewed amount for line {line}; use zero when none applies.")
    if not signed and value < 0:
        raise MississippiIndividualError(f"Line {line} cannot be negative.", line=str(line),
            fix=f"Enter zero or a nonnegative reviewed amount for line {line}.")
    return value


def individual_return_2025(inputs):
    """Calculate reviewed resident 2025 Form 80-105 arithmetic for supported statuses."""
    if type(inputs) is not dict:
        raise MississippiIndividualError("Form 80-105 inputs must be an object.", line="inputs",
            fix="Provide the reviewed Form 80-105 inputs as an object.")
    allowed = {"filing_status", "line7_dependents", "line8_exemptions", "deduction_kind",
               "amended", "line14",
               *(f"line{line}" for line in INCOME_LINES),
               *(f"line{line}" for line in ADJUSTMENT_LINES),
               *(f"line{line}" for line in (18, 19, 21, 22, 24, 25, 26, 27, 30, 32, 33, 36))}
    unknown = set(inputs) - allowed
    if unknown:
        field = sorted(unknown)[0]
        raise MississippiIndividualError(f"Unsupported Form 80-105 input {field!r}.", line=field,
            fix="Use only reviewed resident Form 80-105 input fields.")
    status = inputs.get("filing_status")
    if type(status) is not int or status not in FILING_EXEMPTION:
        raise MississippiIndividualError("This reviewed calculation supports resident filing statuses 3, 4, and 5 only.",
            line="1-5", fix="Use a resident MFS, head-of-family, or single return; joint/combined, spouse-died, and nonresident returns are not supported here.")
    amended = inputs.get("amended")
    if type(amended) is not bool:
        raise MississippiIndividualError("Amended-return status must be explicitly reviewed.", line="amended",
            fix="Confirm whether this is an amended Form 80-105 return.")
    dependents, age_blind = inputs.get("line7_dependents"), inputs.get("line8_exemptions")
    if type(dependents) is not int or dependents < 0:
        raise MississippiIndividualError("Line 7 dependent count must be a nonnegative integer.", line="7")
    if type(age_blind) is not int or not 0 <= age_blind <= 2:
        raise MississippiIndividualError("Line 8 must count zero through two taxpayer/spouse age or blindness exemptions.", line="8")
    if status == 4 and dependents < 1:
        raise MississippiIndividualError("Head-of-family status requires at least one qualifying dependent.", line="4",
            fix="Verify head-of-family eligibility or select the correct filing status.")

    lines = {"line7": dependents, "line8": age_blind}
    lines["line9"] = dependents + age_blind
    lines["line10"] = lines["line9"] * 1500
    lines["line11"] = FILING_EXEMPTION[status]
    lines["line12"] = lines["line10"] + lines["line11"]
    income, adjustments = {}, {}
    for line in INCOME_LINES:
        income[line] = _amount(inputs, line, signed=True)
    for line in ADJUSTMENT_LINES:
        adjustments[line] = _amount(inputs, line)
    lines["line49"] = sum(income.values())
    lines["line65"] = sum(adjustments.values())
    lines["line66"] = lines["line49"] - lines["line65"]
    lines["line13"] = lines["line66"]
    deduction_kind = inputs.get("deduction_kind")
    if deduction_kind == "standard":
        lines["line14"] = STANDARD_DEDUCTION[status]
    elif deduction_kind == "itemized":
            lines["line14"] = _amount(inputs, 14)
    else:
        raise MississippiIndividualError("Choose a reviewed standard or itemized deduction.", line="14",
            fix="Select the standard deduction or enter the reviewed Mississippi Schedule A deduction.")
    lines["line15"] = lines["line12"] // 2 if status == 3 else lines["line12"]
    lines["line16"] = lines["line13"] - lines["line14"] - lines["line15"]
    taxable_above_exemptions = max(0, lines["line16"] - 10000)
    lines["line17"] = int((Decimal(taxable_above_exemptions) * Decimal("0.044")).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP))
    line18 = _amount(inputs, 18)
    if line18 > lines["line17"]:
        raise MississippiIndividualError("Line 18 credit cannot exceed line 17 tax.", line="18",
            fix="Limit the credit to Mississippi tax and retain the reviewed Form 80-160 support.")
    line19 = _amount(inputs, 19)
    if line19 > lines["line17"] - line18:
        raise MississippiIndividualError("Line 19 credits cannot exceed tax remaining after line 18.", line="19",
            fix="Limit other nonrefundable credits to the remaining line 17 tax and retain Form 80-401 support.")
    lines["line18"], lines["line19"] = line18, line19
    lines["line20"] = max(0, lines["line17"] - line18 - line19)
    lines["line21"], lines["line22"] = _amount(inputs, 21), _amount(inputs, 22)
    lines["line23"] = lines["line20"] + lines["line21"] + lines["line22"]
    for line in (24, 25, 26, 27):
        lines[f"line{line}"] = _amount(inputs, line)
    if lines["line27"] and not amended:
        raise MississippiIndividualError("Line 27 applies only to an amended return.", line="27",
            fix="Enter zero on line 27 for an original return or mark the return amended and review the original refund/credit.")
    lines["line28"] = lines["line24"] + lines["line25"] + lines["line26"] - lines["line27"]
    if lines["line28"] < 0:
        raise MississippiIndividualError("Line 28 total payments cannot be negative.", line="28",
            fix="Review amended-return line 27 against withholding, estimated payments, and pass-through credits.")
    lines["line29"] = max(0, lines["line28"] - lines["line23"])
    lines["line30"] = _amount(inputs, 30)
    if lines["line30"] > lines["line29"]:
        raise MississippiIndividualError("Line 30 cannot exceed line 29 in this reviewed settlement scope.",
            line="30", fix="Reconcile Form 80-320 before applying the line 30 amount; excess penalty routing is not yet implemented.")
    lines["line31"] = max(0, lines["line29"] - lines["line30"])
    lines["line32"] = _amount(inputs, 32)
    if lines["line32"] > lines["line31"]:
        raise MississippiIndividualError("Line 32 cannot exceed adjusted overpayment on line 31.", line="32")
    lines["line33"] = _amount(inputs, 33)
    if lines["line32"] + lines["line33"] > lines["line31"]:
        raise MississippiIndividualError("Lines 32 and 33 cannot exceed line 31.", line="32-33",
            fix="Reduce the estimated-tax credit and voluntary contribution to the adjusted overpayment.")
    lines["line34"] = lines["line31"] - lines["line32"] - lines["line33"]
    lines["line35"] = max(0, lines["line23"] - lines["line28"])
    lines["line36"] = _amount(inputs, 36)
    lines["line37"] = lines["line35"] + lines["line36"]
    return {"tax_year": YEAR, "form": "80-105", "filing_status": status,
            "lines": lines, "source_evidence": SOURCES, "can_file": False}
