"""Mississippi 2025 Form 80-105 line 18 (Form 80-160) and line 26 (Form 80-161): UNVERIFIED computations.

Status: NOT PINNED. Neither Form 80-160 nor Form 80-161 has a 2025 official copy that is pinned in
`data/ms-2025-sources-sha256.json`. The official copies found locally print "Rev. 09/25" with form
codes "80-160-25-..." and "80-161-25-...", and the pinned 2025 instructions (Form 80-100-25, Rev. 12/25,
`80100251.pdf`) describe the rules for lines 18 and 26. The line structure below follows those forms, but
the printed line-level computation has not been verified against an official 2025 form copy. Therefore:

* Every result carries `"unverified": True` and `"verification_status": "unverified"`.
* Every call refuses unless `allow_unverified=True` is passed. With the flag off the official refusal applies.
* A secondary source was NOT used for any value or rule in this module.

Line 18 (Form 80-160, computed per the reviewed out-of-state columns, up to three states):
  taxable_i = income_i - deduction_i - exemption_i (refused if negative)
  ratio_i = taxable_i / total taxable (columns 3-5 over column 6)
  tax_B = 4.4% of (total taxable - $10,000), floored at zero; rounded to the cent
  line 7_i = tax_B x ratio_i, rounded to the cent (ROUND_HALF_UP)
  line 10_i = lesser of line 7_i (line 6 is zero) and the tax actually paid to that state
  line 12 = lesser of sum(line 10_i) and Mississippi income tax due (line 17)

Line 26 (Form 80-161 line 3D): total of the tax paid on the electing pass-through entities' behalf, summed
across up to 34 rows (page 1 holds ten, the supplemental pages the rest). Line 3C (total Mississippi taxable
income) is returned for reference. Form 80-161 lines 4-6 (the credit limit and excess credit) are not built.

Rounding: cents, ROUND_HALF_UP, per column.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.release_scope import require_state_package

YEAR = 2025
CENT = Decimal("0.01")
ZERO = Decimal("0.00")
RATE_ABOVE_THRESHOLD = Decimal("0.044")
THRESHOLD = Decimal("10000")
MAX_OTHER_STATES = 3
MAX_PASS_THROUGH_ROWS = 34
UNVERIFIED_NOTE = (
    "UNVERIFIED: Form 80-160 (line 18) and Form 80-161 (line 26) 2025 are not pinned to a verified "
    "official source. The computation follows the printed line structure and the pinned 2025 instructions "
    "(Form 80-100-25 Rev. 12/25) and must be checked against the official 2025 form before reliance."
)
SOURCES = {
    "instructions": "references/state-local/US-MS/2025/80100251.pdf",
    "instructions_sha256": "f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824",
    "form_80_160": "not pinned (official copy prints Rev. 09/25 with form code 80-160-25)",
    "form_80_161": "not pinned (official copy prints Rev. 09/25 with form code 80-161-25)",
}


class MSCreditRefused(ValueError):
    """Refusal for an unverified or invalid Mississippi credit input (lines 18 and 26)."""


def _require_flag(allow_unverified, line):
    if allow_unverified is not True:
        raise MSCreditRefused(
            f"Form 80-105 line {line} is refused: the 2025 Form 80-160/80-161 source is not pinned to a "
            "verified official copy. Set allow_unverified_credits=True only for an unverified review computation."
        )


def _reviewed(reviewed, line):
    if reviewed is not True:
        raise MSCreditRefused(f"Form 80-105 line {line} inputs must be reviewed (reviewed=True).")


def _amount(value, label, *, signed=False):
    if isinstance(value, bool) or isinstance(value, float) or not isinstance(value, (Decimal, int, str)):
        raise MSCreditRefused(f"{label} must be an exact decimal amount, not a float or boolean.")
    try:
        amount = Decimal(str(value))
    except Exception as exc:
        raise MSCreditRefused(f"{label} is not a valid amount.") from exc
    if not amount.is_finite():
        raise MSCreditRefused(f"{label} must be finite.")
    if amount != amount.quantize(CENT):
        raise MSCreditRefused(f"{label} has more than two cent digits.")
    if not signed and amount < ZERO:
        raise MSCreditRefused(f"{label} cannot be negative.")
    return amount


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise MSCreditRefused(f"{label} is required.")
    return value.strip()


def other_state_credit_2025(*, ms_tax_due, states, reviewed=False, allow_unverified=False):
    """Form 80-105 line 18 (Form 80-160), UNVERIFIED. `ms_tax_due` is line 17 (whole dollars).

    `states` is a list of 1-3 dicts with keys name, income, deduction, exemption (other-state columns 3-5) and
    tax_paid (income tax actually paid to that state). Returns a dict whose "credit" is the line 18 amount.
    """
    require_state_package("MS")
    _require_flag(allow_unverified, "18")
    _reviewed(reviewed, "18")
    tax_due = _amount(ms_tax_due, "Form 80-105 line 17")
    if type(states) is not list or not 1 <= len(states) <= MAX_OTHER_STATES:
        raise MSCreditRefused("Form 80-160 takes 1 to 3 other-state columns.")
    rows = []
    for index, state in enumerate(states, start=1):
        if type(state) is not dict or set(state) != {"name", "income", "deduction", "exemption", "tax_paid"}:
            raise MSCreditRefused(f"Other-state column {index} needs exactly name, income, deduction, exemption and tax_paid.")
        name = _text(state["name"], f"Other-state column {index} name")
        income = _amount(state["income"], f"{name} income")
        deduction = _amount(state["deduction"], f"{name} deduction")
        exemption = _amount(state["exemption"], f"{name} exemption")
        tax_paid = _amount(state["tax_paid"], f"{name} tax paid")
        taxable = income - deduction - exemption
        if taxable < ZERO:
            raise MSCreditRefused(f"{name} taxable income (line 4) is negative; enter the other state's figures as filed.")
        rows.append({"name": name, "taxable": taxable, "tax_paid": tax_paid})
    total = sum((r["taxable"] for r in rows), ZERO)
    with localcontext() as ctx:
        ctx.prec = 28
        if total > ZERO:
            tax_b = ((total - THRESHOLD if total > THRESHOLD else ZERO) * RATE_ABOVE_THRESHOLD).quantize(CENT, rounding=ROUND_HALF_UP)
        else:
            tax_b = ZERO
        columns = []
        allowed_total = ZERO
        for row in rows:
            ratio = (row["taxable"] / total) if total > ZERO else ZERO
            line7 = (tax_b * ratio).quantize(CENT, rounding=ROUND_HALF_UP)
            line10 = min(line7, row["tax_paid"])
            allowed_total += line10
            columns.append({
                "name": row["name"], "taxable_income": f"{row['taxable']:.2f}",
                "ratio": f"{ratio:.6f}", "line7_tax": f"{line7:.2f}",
                "tax_paid": f"{row['tax_paid']:.2f}", "line10": f"{line10:.2f}",
            })
    credit = min(allowed_total, tax_due)
    return {
        "form": "80-105", "line": "18", "tax_year": YEAR, "credit": f"{credit:.2f}",
        "total_other_state_taxable_income": f"{total:.2f}", "tax_at_mississippi_rates": f"{tax_b:.2f}",
        "line10_total": f"{allowed_total:.2f}", "line17_tax_due": f"{tax_due:.2f}",
        "columns": columns, "unverified": True, "verification_status": "unverified",
        "note": UNVERIFIED_NOTE, "sources": dict(SOURCES), "can_file": False,
    }


def pass_through_credit_2025(*, entities, reviewed=False, allow_unverified=False):
    """Form 80-105 line 26 (Form 80-161 line 3D), UNVERIFIED.

    `entities` is a list of 1-34 dicts with name, fein, ms_taxable_income and tax_paid. Returns the line 26 amount.
    """
    require_state_package("MS")
    _require_flag(allow_unverified, "26")
    _reviewed(reviewed, "26")
    if type(entities) is not list or not 1 <= len(entities) <= MAX_PASS_THROUGH_ROWS:
        raise MSCreditRefused(f"Form 80-161 takes 1 to {MAX_PASS_THROUGH_ROWS} entity rows.")
    total_income = ZERO
    total_tax = ZERO
    rows = []
    for index, entity in enumerate(entities, start=1):
        if type(entity) is not dict or set(entity) != {"name", "fein", "ms_taxable_income", "tax_paid"}:
            raise MSCreditRefused(f"Entity row {index} needs exactly name, fein, ms_taxable_income and tax_paid.")
        name = _text(entity["name"], f"Entity row {index} name")
        fein = _text(entity["fein"], f"Entity row {index} FEIN")
        income = _amount(entity["ms_taxable_income"], f"{name} Mississippi taxable income")
        tax = _amount(entity["tax_paid"], f"{name} tax paid")
        total_income += income
        total_tax += tax
        rows.append({"name": name, "fein": fein, "ms_taxable_income": f"{income:.2f}", "tax_paid": f"{tax:.2f}"})
    return {
        "form": "80-161", "line": "26", "tax_year": YEAR, "credit": f"{total_tax:.2f}",
        "line_3c_mississippi_taxable_income": f"{total_income:.2f}", "line_3d_tax_paid": f"{total_tax:.2f}",
        "entities": rows, "unverified": True, "verification_status": "unverified",
        "note": UNVERIFIED_NOTE, "sources": dict(SOURCES), "can_file": False,
    }
