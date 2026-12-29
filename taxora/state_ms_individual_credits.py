"""Mississippi 2025 Form 80-105 line 18 (Form 80-160) and line 26 (Form 80-161).

Pinned official sources (references/state-local/US-MS/2025/, SHA-256 in
data/ms-2025-sources-sha256.json):
  * Form 80-160 (80160258.pdf, Rev. 09/25), pages 1-2.
  * Form 80-161 (80161258.pdf, Rev. 09/25), pages 1-2.
  * 2025 Form 80-100 instructions (80100251.pdf, Rev. 12/25), pages 8 and 15-16.

Form 80-160 (credit for income tax paid to another state), lines 1-12:
  Columns 3-5 hold up to three other states; column 6 is the total out-of-state
  taxable income (line 4, column 3 plus columns 4 and 5).
  taxable_i = income_i - deduction_i - exemption_i (refused if negative)
  line 4 column 6 = sum(taxable_i)
  line 5_i = taxable_i / line 4 column 6 (ratio, shown as a percent with 2 decimals)
  line 6 column A = min(10,000, line 4 column 6); column B = 0; columns 3-5 = 0
  line 7 column A = line 4 column 6 - 10,000 (floored at zero)
  line 7 column B = line 7 column A x 4.4% (rounded to the cent)
  line 7 columns 3-5 = line 5 ratio x line 7 column B (rounded to the cent per column)
  line 8 = lines 6 + 7 in columns 3-5
  line 9 = income tax due to the other state (input)
  line 10 = lesser of line 8 or line 9 per column; column 6 = total of columns 3-5
  line 11 = Mississippi income tax due (Form 80-105 line 17 or 80-205 line 20)
  line 12 = lesser of line 10 column 6 or line 11 (the credit)

Form 80-161 (credit for tax paid by an electing pass-through entity):
  Page 1 holds 10 entity rows and page 2 holds 22 rows (32 rows on one form);
  more rows need an additional Form 80-161. Each row has Mississippi taxable
  income (column C) and tax paid (column D). Lines 1C/1D total page 1; 2C/2D
  total page 2; 3C/3D add both pages. Line 3D is entered on Form 80-105 line 26
  (Form 80-205 line 28). When the total Mississippi tax due is supplied as
  `ms_tax_due`: line 4 = that amount; line 5 = lesser of line 3D or line 4;
  line 6 = line 3D minus line 5 (excess credit).

Rounding: cents, ROUND_HALF_UP, per column. The calling Form 80-105 and 80-205
code rounds these lines to whole dollars, as those returns print whole dollars.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.entry_state_tables import Box, rows
from taxora.release_scope import require_state_package

YEAR = 2025
CENT = Decimal("0.01")
ZERO = Decimal("0.00")
RATE_ABOVE_THRESHOLD = Decimal("0.044")
THRESHOLD = Decimal("10000")
MAX_OTHER_STATES = 3
MAX_ENTITIES_PAGE_1 = 10
MAX_ENTITIES_PAGE_2 = 22
MAX_PASS_THROUGH_ROWS = MAX_ENTITIES_PAGE_1 + MAX_ENTITIES_PAGE_2
FORM_80_160_SHA256 = "33bfbc6f193a0ffd1c10237797b53ad52ec3768840d940841558217f5bbaf73f"
FORM_80_161_SHA256 = "a8c534be4d3782004dca6f53f42bea11ef715c0836c7c3d7b450e0e5d2425fe3"
INSTRUCTIONS_SHA256 = "f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824"
VERIFIED_NOTE = ("Computed from the pinned official 2025 Form 80-160 and Form 80-161 "
                 "(data/ms-2025-sources-sha256.json).")
SOURCES = {
    "form_80_160": "references/state-local/US-MS/2025/80160258.pdf",
    "form_80_160_sha256": FORM_80_160_SHA256,
    "form_80_161": "references/state-local/US-MS/2025/80161258.pdf",
    "form_80_161_sha256": FORM_80_161_SHA256,
    "instructions": "references/state-local/US-MS/2025/80100251.pdf",
    "instructions_sha256": INSTRUCTIONS_SHA256,
}

ENTRY_TABLES = {
    "states": rows(Box("name", "Name of state", "text", True),
                   Box("income", "Line 1: income earned in the state", "text", True),
                   Box("deduction", "Line 2: standard or itemized deductions", "text", True),
                   Box("exemption", "Line 3: exemption", "text", True),
                   Box("tax_paid", "Line 9: income tax due to the state", "text", True), limit=3),
    "entities": rows(Box("name", "Column A: entity name", "text", True),
                     Box("fein", "Column B: FEIN", "text", True),
                     Box("ms_taxable_income", "Column C: Mississippi taxable income", "text", True),
                     Box("tax_paid", "Column D: amount of tax paid", "text", True), limit=32),
}
ENTRY_CAPTIONS = {
    "states": "Form 80-160: other states (up to three columns)",
    "entities": "Form 80-161: electing pass-through entities (up to 32 rows on pages 1-2)",
    "ms_tax_due": "Form 80-160 line 11 (Form 80-105 line 17) or Form 80-161 line 4 (total Mississippi tax due)",
}


class MSCreditRefused(DiagnosticError):
    """Refusal for an invalid Mississippi credit input (Forms 80-160 and 80-161)."""
    default_form = 'Mississippi Form 80-105'
    default_fix = 'Enter the reviewed Mississippi credit input named in the message, then recalculate.'


def _reviewed(reviewed, line):
    if reviewed is not True:
        raise MSCreditRefused(f"Mississippi credit input (line {line}) must be reviewed (reviewed=True).")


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


def other_state_credit_2025(*, ms_tax_due, states, reviewed=False):
    """Form 80-105 line 18 (Form 80-160), verified against the pinned 2025 form.

    `ms_tax_due` is line 11 (Form 80-105 line 17; Form 80-205 line 20).
    `states` is a list of 1-3 dicts with keys name, income, deduction, exemption
    and tax_paid. The result has the printed line values (keys `l1_c3` ...
    `l12`, ready for the Form 80-160 print map) plus the credit.
    """
    require_state_package("MS")
    _reviewed(reviewed, "18")
    tax_due = _amount(ms_tax_due, "Form 80-105 line 17")
    if type(states) is not list or not 1 <= len(states) <= MAX_OTHER_STATES:
        raise MSCreditRefused("Form 80-160 takes 1 to 3 other-state columns.")
    rows_out = []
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
        rows_out.append({"name": name, "income": income, "deduction": deduction,
                         "exemption": exemption, "taxable": taxable, "tax_paid": tax_paid})
    total = sum((r["taxable"] for r in rows_out), ZERO)
    with localcontext() as ctx:
        ctx.prec = 28
        tax_b = ((total - THRESHOLD if total > THRESHOLD else ZERO) * RATE_ABOVE_THRESHOLD).quantize(CENT, rounding=ROUND_HALF_UP) if total > ZERO else ZERO
        columns, allowed_total, printed = [], ZERO, {}
        for idx in range(MAX_OTHER_STATES):
            column = idx + 3
            if idx < len(rows_out):
                row = rows_out[idx]
                ratio = (row["taxable"] / total) if total > ZERO else ZERO
                line7 = (tax_b * ratio).quantize(CENT, rounding=ROUND_HALF_UP)
                line10 = min(line7, row["tax_paid"])
                percent = (ratio * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                allowed_total += line10
                columns.append({
                    "name": row["name"], "taxable_income": f"{row['taxable']:.2f}",
                    "ratio": f"{ratio:.6f}", "ratio_percent": f"{percent:.2f}",
                    "line7_tax": f"{line7:.2f}", "tax_paid": f"{row['tax_paid']:.2f}",
                    "line10": f"{line10:.2f}",
                })
                values = {"1": row["income"], "2": row["deduction"], "3": row["exemption"],
                          "4": row["taxable"], "5": percent, "7": line7, "8": line7,
                          "9": row["tax_paid"], "10": line10}
            else:
                values = {k: (Decimal("0.00") if k == "5" else ZERO)
                          for k in ("1", "2", "3", "4", "5", "7", "8", "9", "10")}
            for line, value in values.items():
                printed[f"l{line}_c{column}"] = value
    credit = min(allowed_total, tax_due)
    flat = {
        **printed,
        "l4_c6": total, "l10_c6": allowed_total,
        "l6_a": min(THRESHOLD, total), "l7_a": max(total - THRESHOLD, ZERO), "l7_b": tax_b,
        "l11": tax_due, "l12": credit,
    }
    out = {
        "form": "80-160", "line": "18", "tax_year": YEAR,
        "credit": f"{credit:.2f}",
        "total_other_state_taxable_income": f"{total:.2f}",
        "tax_at_mississippi_rates": f"{tax_b:.2f}",
        "line10_total": f"{allowed_total:.2f}",
        "line17_tax_due": f"{tax_due:.2f}",
        "columns": columns,
        **flat,
        "verification_status": "verified", "note": VERIFIED_NOTE,
        "sources": dict(SOURCES), "can_file": False,
    }
    out["form_80_160"] = dict(flat)
    return out


def pass_through_credit_2025(*, entities, ms_tax_due=None, reviewed=False):
    """Form 80-105 line 26 (Form 80-161), verified against the pinned 2025 form.

    `entities` is a list of 1-32 dicts with name, fein, ms_taxable_income and
    tax_paid. The result has the printed line values (keys `1c` ... `3d`, the
    optional `4`-`6`, and `r1_income` ... row values), the credit (line 3D) and
    the page 1 / page 2 totals. `ms_tax_due` gives line 4 and lines 5-6.
    """
    require_state_package("MS")
    _reviewed(reviewed, "26")
    if type(entities) is not list or not 1 <= len(entities) <= MAX_PASS_THROUGH_ROWS:
        raise MSCreditRefused(f"Form 80-161 takes 1 to {MAX_PASS_THROUGH_ROWS} entity rows; "
                              "more need an additional Form 80-161.")
    rows_out = []
    for index, entity in enumerate(entities, start=1):
        if type(entity) is not dict or set(entity) != {"name", "fein", "ms_taxable_income", "tax_paid"}:
            raise MSCreditRefused(f"Entity row {index} needs exactly name, fein, ms_taxable_income and tax_paid.")
        name = _text(entity["name"], f"Entity row {index} name")
        fein = _text(entity["fein"], f"Entity row {index} FEIN")
        income = _amount(entity["ms_taxable_income"], f"{name} Mississippi taxable income")
        tax = _amount(entity["tax_paid"], f"{name} tax paid")
        rows_out.append({"name": name, "fein": fein, "income": income, "tax": tax})
    page_1, page_2 = rows_out[:MAX_ENTITIES_PAGE_1], rows_out[MAX_ENTITIES_PAGE_1:]
    line_1c = sum((r["income"] for r in page_1), ZERO)
    line_1d = sum((r["tax"] for r in page_1), ZERO)
    line_2c = sum((r["income"] for r in page_2), ZERO)
    line_2d = sum((r["tax"] for r in page_2), ZERO)
    total_income, total_tax = line_1c + line_2c, line_1d + line_2d
    flat = {"1c": line_1c, "1d": line_1d, "2c": line_2c, "2d": line_2d,
            "3c": total_income, "3d": total_tax,
            "p2_total_income": line_2c, "p2_total_tax": line_2d}
    for index, row in enumerate(rows_out, start=1):
        flat[f"r{index}_income"] = row["income"]
        flat[f"r{index}_tax"] = row["tax"]
    ms_tax_due = None if ms_tax_due in (None, "") else ms_tax_due
    line_4 = line_5 = line_6 = None
    if ms_tax_due is not None:
        line_4 = _amount(ms_tax_due, "Form 80-161 line 4 (total Mississippi income tax due)")
        line_5 = min(total_tax, line_4)
        line_6 = total_tax - line_5
        flat.update({"4": line_4, "5": line_5, "6": line_6})
    out = {
        "form": "80-161", "line": "26", "tax_year": YEAR,
        "credit": f"{total_tax:.2f}",
        "line_3c_mississippi_taxable_income": f"{total_income:.2f}",
        "line_3d_tax_paid": f"{total_tax:.2f}",
        "entities": [{"name": r["name"], "fein": r["fein"],
                      "ms_taxable_income": f"{r['income']:.2f}", "tax_paid": f"{r['tax']:.2f}"} for r in rows_out],
        **flat,
        "verification_status": "verified", "note": VERIFIED_NOTE,
        "sources": dict(SOURCES), "can_file": False,
    }
    if line_4 is not None:
        out["line_4_tax_due"] = f"{line_4:.2f}"
        out["line_5_credit_claimed"] = f"{line_5:.2f}"
        out["line_6_excess_credit"] = f"{line_6:.2f}"
    out["form_80_161"] = dict(flat)
    return out
