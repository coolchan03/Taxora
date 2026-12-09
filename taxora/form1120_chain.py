"""Form 1120 page 1 income, deductions and tax chain (flat corporate rate).

Printed lines: 1c = 1a - 1b; 3 = 1c - 2; 11 = 3 through 10; 27 = 12 through 26;
28 = 11 - 27; 29c = 29a + 29b; 30 = 28 - 29c; 31 = tax on line 30; 35 owed; 36 overpayment.
Scope: page 1 with one flat 21% rate; Schedule J income tax lines (schedule_j), reviewed aggregate credits and other taxes.
NOL 80% limit applied to post-2017 NOLs only (pre-2018 NOL layer not built).
RATE: 21% flat under IRC 11(b). Verify the Schedule J instruction text before marking DONE.
Exact Decimal money. Blank input is refused. Negative taxable income yields zero tax.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

CORPORATE_RATE = Decimal("0.21")
CENT = Decimal("0.01")

INCOME_FIELDS = ("dividends", "interest", "other_income")  # lines 4, 5, 10
DEDUCTION_FIELDS = ("salaries", "taxes_licenses", "depreciation", "advertising",
                    "other_deductions")  # lines 13, 17, 20, 22, 26


class Form1120DiagnosticError(DiagnosticError):
    """Backward-compatible structured refusal for Form 1120 inputs."""


def _refused(line, message, fix):
    raise Form1120DiagnosticError(make("blocker", "Form 1120", line, message, fix))


def _req(name, value):
    if value is None:
        _refused(name.split()[1] if name.startswith("line ") else "input",
                 f"Missing Form 1120 input: {name}.",
                 "Enter a reviewed amount for this Form 1120 line; enter zero explicitly when applicable.")
    try:
        return money(value)
    except ValueError as exc:
        _refused(name.split()[1] if name.startswith("line ") else "input",
                 f"Invalid Form 1120 input for {name}: {exc}",
                 "Enter a valid reviewed money amount for this Form 1120 line.")


def compute(*, gross_receipts, returns_allowances, cost_of_goods_sold, payments,
            nol_deduction, special_deductions, credits="0.00", credit_lines=None,
            other_taxes="0.00", **amounts) -> dict:
    gross = _req("line 1a gross receipts", gross_receipts)
    returns = _req("line 1b returns and allowances", returns_allowances)
    cogs = _req("line 2 cost of goods sold", cost_of_goods_sold)
    paid = _req("line 33 total payments", payments)
    nol = _req("line 29a net operating loss deduction", nol_deduction)
    special = _req("line 29b special deductions", special_deductions)

    income_items = {k: _req(k, amounts.get(k)) for k in INCOME_FIELDS}
    deduction_items = {k: _req(k, amounts.get(k)) for k in DEDUCTION_FIELDS}

    l1c = gross - returns
    l3 = l1c - cogs
    l11 = l3 + sum(income_items.values(), Decimal("0.00"))
    l27 = sum(deduction_items.values(), Decimal("0.00"))
    l28 = l11 - l27
    base = l28 - special                                   # 80% limit base: taxable income before NOL
    if nol > Decimal("0.80") * max(base, Decimal("0.00")):
        _refused("29a", "Line 29a NOL deduction exceeds 80% of taxable income before the NOL.",
                 "Reduce the NOL deduction to the reviewed 80% limitation or complete the applicable NOL workpaper.")
    l29c = nol + special
    l30 = l28 - l29c
    l31 = schedule_j(taxable_income=f"{l30:.2f}", credits=credits, credit_lines=credit_lines,
                     other_taxes=other_taxes)["12"]
    l35 = max(l31 - paid, Decimal("0.00"))
    l36 = max(paid - l31, Decimal("0.00"))
    return {"1c": l1c, "3": l3, "11": l11, "27": l27, "28": l28,
            "29c": l29c, "30": l30, "31": l31, "35": l35, "36": l36}

def review_record(record):
    """Validate and calculate a reviewed Form 1120 page-one record."""
    required = {"gross_receipts", "returns_allowances", "cost_of_goods_sold", "payments",
                "nol_deduction", "special_deductions", *INCOME_FIELDS, *DEDUCTION_FIELDS,
                "credits", "credit_lines", "other_taxes"}
    if not isinstance(record, dict) or set(record) != required:
        raise Form1120DiagnosticError(make("blocker", "Form 1120", "review record",
            "Form 1120 review requires all bounded page-one and Schedule J inputs.",
            "Provide reviewed amounts for page one and explicitly provide credits, credit lines, and other taxes."))
    return compute(**record)


def schedule_j(*, taxable_income, credits="0.00", credit_lines=None, other_taxes="0.00") -> dict:
    """Schedule J lines 1a through 12 with reviewed aggregate credits and other taxes.

    1a = page 1 line 30 x 21% (printed 2025 Instructions for Form 1120, line 1a).
    ``credits`` is a reviewed aggregate for lines 5a-5f, reported on 5a;
    alternatively ``credit_lines`` supplies explicit reviewed values for 5a-5f;
    ``other_taxes`` is a reviewed aggregate for line 9.
    """
    l30 = _req("page 1 line 30 taxable income", taxable_income)
    credit_total = _req("Schedule J credits", credits)
    if credit_total < 0:
        _refused("5a-5f", "Schedule J credits cannot be negative.",
                 "Enter nonnegative reviewed Schedule J credit amounts.")
    lines = {f"5{letter}": Decimal("0.00") for letter in "abcdef"}
    if credit_lines is not None:
        if credit_total != 0:
            _refused("5a-5f", "Supply either aggregate credits or explicit Schedule J credit lines, not both.",
                     "Remove the aggregate credit or the explicit credit lines before recalculating Schedule J.")
        if not isinstance(credit_lines, dict):
            _refused("5a-5f", "Schedule J credit lines must be a mapping.",
                     "Provide explicit Schedule J credit lines as a mapping keyed 5a through 5f.")
        for key, value in credit_lines.items():
            if key not in lines:
                _refused("5a-5f", f"Unsupported Schedule J credit line: {key}.",
                         "Use only Schedule J credit lines 5a through 5f.")
            lines[key] = _req(f"Schedule J credit line {key}", value)
            if lines[key] < 0:
                _refused(key, "Schedule J credits cannot be negative.",
                         "Enter a nonnegative reviewed credit amount.")
        credit_total = sum(lines.values(), Decimal("0.00"))
    else:
        lines["5a"] = credit_total
    other_tax_total = _req("Schedule J other taxes", other_taxes)
    l1a = (max(l30, Decimal("0.00")) * CORPORATE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    l2 = l1a
    l4 = l2
    l5a = credit_total
    l6 = min(l4, l5a)
    l7 = l4 - l6
    l10 = other_tax_total
    l11a = l7 + l10
    l12 = l11a
    return {"1a": l1a, "2": l2, "4": l4, **lines, "6": l6, "7": l7, "9": l10, "10": l10,
            "11a": l11a, "12": l12}
