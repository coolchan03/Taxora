"""Form 1041-T (2025), Allocation of Estimated Tax Payments to Beneficiaries (section 643(g)).

Source (pinned, data/irs-2025-pdf-sha256.json): f1041t--2025.pdf, page 1 lines 1-4 and page 2
instructions: individuals are listed first; column (e) is column (d) divided by line 1 as a
percentage; lines 1-10 on the form and line 3 the total of additional sheets; line 4 must equal
line 1; each amount is also reported on Schedule K-1 box 13 code A and line 1 on Form 1041
Schedule B line 10; due by the 65th day after the close of the tax year (March 6, 2026 for calendar
2025); withholding cannot be allocated.

Refused (DiagnosticError): allocations that do not total line 1, an amount above the estimated
payments made, a zero or negative allocation, and a missing identifying number. Column (e) is
rounded half-up to two decimals. Fiscal-year due dates are not figured (weekend rule not applied).
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context, money

FORM = "Form 1041-T"
ZERO = Decimal("0.00")
ROWS_ON_FORM = 10
SOURCES = {"f1041t--2025.pdf": "d213c64c34676ec766420567c855d760c75f975ce32370937fd92b51eda590c1"}


def _amount(value, line):
    try:
        v = money(str(value))
    except ValueError:
        raise refuse(FORM, line, "Entry is not a dollar amount with at most two cents.",
                     f"Enter line {line}.")
    if v <= ZERO:
        raise refuse(FORM, line, "Amount must be more than zero.", f"Correct line {line}.")
    return v


def allocation(*, allocated_total, estimated_payments_made, beneficiaries, reviewed):
    """beneficiaries: list of {"name", "tin", "individual": bool, "amount"}."""
    if reviewed is not True:
        raise refuse(FORM, "1", "Inputs are not reviewed.", "Review the allocation and set reviewed.")
    line1 = _amount(allocated_total, "1")
    if line1 > _amount(estimated_payments_made, "1"):
        raise refuse(FORM, "1", "Allocation is more than the estimated tax payments made.",
                     "Allocate only estimated tax payments; withholding cannot be allocated.")
    if not beneficiaries:
        raise refuse(FORM, "2", "No beneficiary was entered.", "Enter the beneficiaries.")
    rows = []
    with localcontext(arithmetic_context()):
        for b in beneficiaries:
            if not str(b.get("name") or "").strip() or not str(b.get("tin") or "").strip():
                raise refuse(FORM, "2(c)", "Beneficiary name or identifying number is blank.",
                             "Enter both.")
            if type(b.get("individual")) is not bool:
                raise refuse(FORM, "2(b)", "Say whether the beneficiary is an individual.",
                             "Set individual.")
            amount = _amount(b.get("amount"), "2(d)")
            rows.append({"name": b["name"], "tin": b["tin"], "individual": b["individual"], "d": amount,
                         "e": (amount * 100 / line1).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)})
        rows.sort(key=lambda r: not r["individual"])  # stable: individuals first
        for number, r in enumerate(rows, start=1):
            r["a"] = number
        line4 = sum((r["d"] for r in rows), ZERO)
        if line4 != line1:
            raise refuse(FORM, "4", f"Allocations total {line4}, not the line 1 amount {line1}.",
                         "Make the column (d) amounts add to line 1.")
        line3 = sum((r["d"] for r in rows[ROWS_ON_FORM:]), ZERO)
    return {"1": line1, "2": rows[:ROWS_ON_FORM], "additional_sheet": rows[ROWS_ON_FORM:], "3": line3,
            "4": line4, "schedule_b_line_10": line1,
            "k1_box_13_code_a": {r["tin"]: r["d"] for r in rows}, "sources": dict(SOURCES)}
