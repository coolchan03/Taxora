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
FILING_EXEMPTION = {1: 12000, 3: 12000, 4: 8000, 5: 6000}
STANDARD_DEDUCTION = {1: 4600, 3: 2300, 4: 3400, 5: 2300}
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


def _column_amounts(inputs, line, *, signed=False):
    """Read a complete taxpayer/spouse pair or an aggregate reviewed amount."""
    a_key, b_key = f"line{line}A", f"line{line}B"
    if a_key in inputs or b_key in inputs:
        if a_key not in inputs or b_key not in inputs or f"line{line}" in inputs:
            raise MississippiIndividualError(
                f"Line {line} must use both taxpayer and spouse columns, without an aggregate amount.",
                line=str(line), fix=f"Enter whole-dollar amounts for both lines {line}A and {line}B; use zero when none applies.")
        a, b = inputs[a_key], inputs[b_key]
        for key, value in ((a_key, a), (b_key, b)):
            if type(value) is not int or (not signed and value < 0):
                raise MississippiIndividualError(
                    f"{key} must be a {'signed ' if signed else ''}whole-dollar amount in the supported range.",
                    line=key, fix=f"Enter a valid whole-dollar reviewed amount for {key}.")
        return a + b, a, b
    return _amount(inputs, line, signed=signed), None, None


def individual_return_2025(inputs):
    """Calculate reviewed resident 2025 Form 80-105 arithmetic for supported statuses."""
    if type(inputs) is not dict:
        raise MississippiIndividualError("Form 80-105 inputs must be an object.", line="inputs",
            fix="Provide the reviewed Form 80-105 inputs as an object.")
    allowed = {"filing_status", "filing_method", "line7_dependents", "line8_exemptions", "deduction_kind",
               "amended", "line14", "line14A", "line14B", "line15A", "line15B",
               *(f"line{line}" for line in INCOME_LINES),
               *(f"line{line}" for line in ADJUSTMENT_LINES),
               *(f"line{line}{column}" for line in (*INCOME_LINES, *ADJUSTMENT_LINES) for column in "AB"),
               *(f"line{line}" for line in (18, 19, 21, 22, 24, 25, 26, 27, 30, 32, 33, 36))}
    unknown = set(inputs) - allowed
    if unknown:
        field = sorted(unknown)[0]
        raise MississippiIndividualError(f"Unsupported Form 80-105 input {field!r}.", line=field,
            fix="Use only reviewed resident Form 80-105 input fields.")
    status = inputs.get("filing_status")
    if type(status) is not int or status not in FILING_EXEMPTION:
        raise MississippiIndividualError("This reviewed calculation supports filing statuses 1, 3, 4, and 5 only.",
            line="1-5", fix="Use a joint/combined, MFS, head-of-family, or single resident return; spouse-died and nonresident returns are not supported here.")
    method = inputs.get("filing_method")
    column_fields = {key for key in inputs if key.startswith("line") and key.endswith(("A", "B"))}
    if status == 1:
        if method not in {"joint", "combined"}:
            raise MississippiIndividualError("Married filing status requires an explicit joint or combined method.",
                line="1", fix="Set filing_method to 'joint' or 'combined' after reviewing the Mississippi filing method.")
        if method == "combined" and not column_fields:
            raise MississippiIndividualError("A combined return requires taxpayer and spouse column amounts.",
                line="38-66", fix="Enter each income and adjustment in its reviewed A and B columns.")
        if column_fields and any(f"line{line}{column}" not in inputs for line in (*INCOME_LINES, *ADJUSTMENT_LINES) for column in "AB"):
            raise MississippiIndividualError("Married returns using columns require complete taxpayer and spouse amounts.",
                line="38-64", fix="Enter both A and B amounts for every income and adjustment line; use zero when none applies.")
        if column_fields and any(f"line{line}" in inputs for line in (*INCOME_LINES, *ADJUSTMENT_LINES)):
            raise MississippiIndividualError("Married returns cannot mix aggregate and spouse-column income or adjustment amounts.",
                line="38-64", fix="Use either aggregate amounts for a joint return or complete A/B amounts for a married return.")
        if method == "combined" and not {"line14A", "line14B", "line15A", "line15B"}.issubset(inputs):
            raise MississippiIndividualError("A combined return requires reviewed deduction and exemption allocations.",
                line="14-15", fix="Enter line 14 and line 15 amounts for both spouses and reconcile each pair to its allowed total.")
        if method == "combined" and "line14" in inputs:
            raise MississippiIndividualError("A combined return must enter deductions in the spouse columns.",
                line="14", fix="Remove aggregate line 14 and enter line14A and line14B allocations.")
        if method == "joint" and {"line14A", "line14B", "line15A", "line15B"} & set(inputs):
            raise MississippiIndividualError("Joint returns use the supported aggregate deduction and exemption inputs.",
                line="14-15", fix="Remove column allocation inputs for a joint return and use line14/deduction_kind.")
    elif method is not None or column_fields:
        raise MississippiIndividualError("Joint/combined method and spouse-column inputs apply only to filing status 1.",
            line="1", fix="Remove filing_method and A/B line fields from this non-joint filing status.")
    if status != 1 and {"line14A", "line14B", "line15A", "line15B"} & set(inputs):
        raise MississippiIndividualError("Deduction and exemption column allocations apply only to combined returns.",
            line="14-15", fix="Remove combined-return column allocations from this filing status.")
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
    column_totals = {"income_a": 0, "income_b": 0, "adjustments_a": 0, "adjustments_b": 0}
    for line in INCOME_LINES:
        amount, a, b = _column_amounts(inputs, line, signed=True)
        income[line] = amount
        if a is not None:
            column_totals["income_a"] += a
            column_totals["income_b"] += b
    for line in ADJUSTMENT_LINES:
        amount, a, b = _column_amounts(inputs, line)
        adjustments[line] = amount
        if a is not None:
            column_totals["adjustments_a"] += a
            column_totals["adjustments_b"] += b
    if status == 1 and method == "joint" and column_fields:
        if any(inputs[f"line{line}B"] != 0 for line in (*INCOME_LINES, *ADJUSTMENT_LINES)):
            raise MississippiIndividualError("A joint return's supported income and adjustment amounts must be in column A.",
                line="38-64", fix="For a joint return, report all reviewed income and adjustments in column A and enter zero in column B.")
    if status == 1 and method == "combined":
        has_income_a = any(inputs[f"line{line}A"] != 0 for line in INCOME_LINES)
        has_income_b = any(inputs[f"line{line}B"] != 0 for line in INCOME_LINES)
        if not (has_income_a and has_income_b):
            raise MississippiIndividualError("A combined return requires reviewed income in both spouse columns.",
                line="38-48", fix="Use the joint method when only one spouse has income, or reconcile both spouses' income columns.")
    lines["line49"] = sum(income.values())
    lines["line65"] = sum(adjustments.values())
    if column_fields:
        lines.update({"line49A": column_totals["income_a"], "line49B": column_totals["income_b"],
                      "line65A": column_totals["adjustments_a"], "line65B": column_totals["adjustments_b"],
                      "line66A": column_totals["income_a"] - column_totals["adjustments_a"],
                      "line66B": column_totals["income_b"] - column_totals["adjustments_b"]})
    lines["line66"] = lines["line49"] - lines["line65"]
    lines["line13"] = lines["line66"]
    deduction_kind = inputs.get("deduction_kind")
    if deduction_kind == "standard":
        lines["line14"] = STANDARD_DEDUCTION[status]
        if method == "combined":
            deduction_a, deduction_b = inputs["line14A"], inputs["line14B"]
            if any(type(v) is not int or v < 0 for v in (deduction_a, deduction_b)) or deduction_a + deduction_b != lines["line14"]:
                raise MississippiIndividualError("Combined standard-deduction allocations must total $4,600.",
                    line="14", fix="Allocate the $4,600 standard deduction between the two spouses without exceeding it.")
    elif deduction_kind == "itemized":
        if method == "combined":
            deduction_a, deduction_b = inputs["line14A"], inputs["line14B"]
            if any(type(v) is not int or v < 0 for v in (deduction_a, deduction_b)):
                raise MississippiIndividualError("Combined itemized deductions must be nonnegative whole-dollar amounts.",
                    line="14", fix="Enter each reviewed spouse allocation from Form 80-108 as a whole-dollar amount.")
            lines["line14"] = deduction_a + deduction_b
        else:
            lines["line14"] = _amount(inputs, 14)
    else:
        raise MississippiIndividualError("Choose a reviewed standard or itemized deduction.", line="14",
            fix="Select the standard deduction or enter the reviewed Mississippi Schedule A deduction.")
    if method == "combined":
        exemption_a, exemption_b = inputs["line15A"], inputs["line15B"]
        if any(type(v) is not int or v < 0 for v in (exemption_a, exemption_b)) or exemption_a + exemption_b != lines["line12"]:
            raise MississippiIndividualError("Combined exemption allocations must equal total exemptions on line 12.",
                line="15", fix="Allocate exactly the line 12 exemption total between the spouses.")
        lines["line15"] = exemption_a + exemption_b
        lines["line13A"], lines["line13B"] = column_totals["income_a"] - column_totals["adjustments_a"], column_totals["income_b"] - column_totals["adjustments_b"]
        lines["line16A"] = lines["line13A"] - deduction_a - exemption_a
        lines["line16B"] = lines["line13B"] - deduction_b - exemption_b
        lines["line16"] = lines["line16A"] + lines["line16B"]
        if lines["line16A"] > 0 and lines["line16B"] > 0:
            taxable_above_exemptions = max(0, lines["line16A"] - 10000) + max(0, lines["line16B"] - 10000)
        else:
            taxable_above_exemptions = max(0, lines["line16"] - 10000)
    else:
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
            "filing_method": method,
            "lines": lines, "source_evidence": SOURCES, "can_file": False}
