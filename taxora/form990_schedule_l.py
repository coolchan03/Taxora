"""Schedule L (Form 990): Part I lines 2-3 and the Part II loan totals with the Part X tie.

Sources (pinned, data/irs-990-schedules-pdf-sha256.json): f990sl--2024.pdf and i990sl--2024.pdf
(both Rev. December 2024, the continuous-use revision before the Rev. December 2026 posting;
confirm the revision before filing).
- Part I line 2: section 4958 tax incurred; line 3: the part reimbursed by the organization.
- Part II column (e) original principal, column (f) balance due at year end. For Form 990 filers
  the column (f) total equals Part X column (B) lines 5 and 6 (owed to the organization) and
  line 22 (owed by the organization). The Part X tie is skipped for Form 990-EZ.

Refused (DiagnosticError): line 3 above line 2, a tie mismatch, negative entries. Not built: who is
an interested person, Parts III and IV (lists only), the section 4958 tax computation, printing.
"""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedule L (Form 990)"
ZERO = Decimal("0.00")


def _amount(value, line):
    try:
        v = money(str(value))
    except ValueError:
        raise refuse(FORM, line, "Entry is not a dollar amount.", "Enter the amount or 0.")
    if v < ZERO:
        raise refuse(FORM, line, "Entry cannot be negative.", "Correct the amount.")
    return v


def schedule_l(*, reviewed, section_4958_tax="0", tax_reimbursed="0", loans=(), form_990ez=False,
               part_x_lines=None):
    """loans: {"name", "original", "balance", "owed_to_organization": bool}.
    part_x_lines: {"5", "6", "22"} column (B), required for Form 990 filers."""
    if reviewed is not True:
        raise refuse(FORM, "II", "Inputs are not reviewed.", "Review the loan records and set reviewed.")
    line2 = _amount(section_4958_tax, "I line 2")
    line3 = _amount(tax_reimbursed, "I line 3")
    if line3 > line2:
        raise refuse(FORM, "I line 3", "Reimbursed tax is more than the tax on line 2.", "Correct line 3.")
    owed_to = owed_by = original = ZERO
    for loan in loans:
        if not str(loan.get("name") or "").strip() or type(loan.get("owed_to_organization")) is not bool:
            raise refuse(FORM, "II column a", "Each loan needs a name and a direction.",
                         "Enter the interested person and owed_to_organization.")
        original += _amount(loan.get("original"), "II column e")
        balance = _amount(loan.get("balance"), "II column f")
        if loan["owed_to_organization"]:
            owed_to += balance
        else:
            owed_by += balance
    if not form_990ez:
        if part_x_lines is None or set(part_x_lines) != {"5", "6", "22"}:
            raise refuse(FORM, "II column f", "Part X column (B) lines 5, 6 and 22 are needed.",
                         "Enter them from the balance sheet.")
        x = {k: _amount(v, f"Part X line {k}") for k, v in part_x_lines.items()}
        if owed_to != x["5"] + x["6"]:
            raise refuse(FORM, "II column f", f"Loans owed to the organization total {owed_to}; Part X lines "
                         f"5 and 6 total {x['5'] + x['6']}.", "Make them agree.")
        if owed_by != x["22"]:
            raise refuse(FORM, "II column f", f"Loans owed by the organization total {owed_by}; Part X line "
                         f"22 is {x['22']}.", "Make them agree.")
    return {"I_2": line2, "I_3": line3, "II_total_original": original,
            "II_total_balance": owed_to + owed_by, "II_owed_to_organization": owed_to,
            "II_owed_by_organization": owed_by, "confirm_revision": "Rev. December 2024"}
