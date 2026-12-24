"""Schedule L (Form 990): Part I lines 2-3, Part II loans, Part III grants and Part IV transactions.

Sources (pinned, data/irs-990-schedules-pdf-sha256.json): f990sl--2024.pdf and i990sl--2024.pdf
(both Rev. December 2024). That revision governs tax year 2025: its Form 990 Part IV references
(lines 25a-28c) match f990--2025.pdf; the Rev. December 2026 posting cites later line numbers and is
not used (checked 2026-12-22).
- Part I line 2: section 4958 tax incurred; line 3: the part reimbursed by the organization.
- Part II column (e) original principal, column (f) balance due at year end. For Form 990 filers
  the column (f) total equals Part X column (B) lines 5 and 6 (owed to the organization) and
  line 22 (owed by the organization). The Part X tie is skipped for Form 990-EZ.

Refused (DiagnosticError): line 3 above line 2, a tie mismatch, negative entries. Not built: who is
an interested person, the section 4958 tax computation, printing.

Part III lists each grant or assistance to an interested person, regardless of amount; grants to a
section 501(c)(3) organization are excluded; a school groups assistance by type with no names.
Part IV reports a person when any of the instruction thresholds is exceeded: all payments over
$100,000; one transaction over the greater of $10,000 and 1% of total revenue; compensation to a
family member over $10,000; or a joint venture investment of $10,000 or more where each side's
profits or capital interest exceeds 10%. The other Part III and IV exceptions (class members, bank
deposits, dues, publicly traded companies, Part VII compensation) are the preparer's screening.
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
               part_x_lines=None, part2_required=True):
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
    if not part2_required:
        # Form 990 Part IV line 26 No (nothing on Part X line 5 or 22): Part I only, no Part II loans.
        if loans:
            raise refuse(FORM, "II", "Part II isn't required (Part IV line 26 is No), so no loans go on it.",
                         "Leave the loans out, or correct Part X lines 5 and 22.")
    elif not form_990ez:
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
            "II_owed_by_organization": owed_by, "revision": "Rev. December 2024"}


def _text(row, key, part, column):
    v = str(row.get(key) or "").strip()
    if not v:
        raise refuse(FORM, f"{part} column {column}", f"{key} is blank.", f"Enter {key}.")
    return v


def part3(grants, *, school=False, reviewed):
    """grants: {"name", "relationship", "amount", "type", "purpose", "recipient_501c3": bool}."""
    if reviewed is not True:
        raise refuse(FORM, "III", "Inputs are not reviewed.", "Review the assistance records and set reviewed.")
    rows, excluded = [], []
    for g in grants:
        amount = _amount(g.get("amount"), "III column c")
        if type(g.get("recipient_501c3")) is not bool:
            raise refuse(FORM, "III", "State whether the recipient is a 501(c)(3) organization.",
                         "Set recipient_501c3.")
        row = {"c": amount, "d": _text(g, "type", "III", "d"), "e": _text(g, "purpose", "III", "e")}
        if school:
            if g.get("name") or g.get("relationship"):
                raise refuse(FORM, "III column a", "A school leaves columns (a) and (b) blank and groups "
                             "by type of assistance.", "Remove the names; report one line per type.")
            row["a"] = row["b"] = ""
        else:
            row["a"] = _text(g, "name", "III", "a")
            row["b"] = _text(g, "relationship", "III", "b")
        (excluded if g["recipient_501c3"] else rows).append(row)
    return {"rows": rows, "excluded_501c3": excluded, "revision": "Rev. December 2024"}


def part4(persons, *, total_revenue, reviewed):
    """persons: {"name", "relationship", "description", "revenue_share": bool,
    "family_compensation": bool, "payments": [amounts], "joint_venture": None or
    {"invested", "organization_percent", "person_percent"}}."""
    if reviewed is not True:
        raise refuse(FORM, "IV", "Inputs are not reviewed.", "Review the payment records and set reviewed.")
    try:
        revenue = money(str(total_revenue))
    except ValueError:
        raise refuse(FORM, "IV", "Total revenue is not a dollar amount.", "Enter Form 990 line 12.")
    single_limit = max(Decimal("10000"), revenue / 100)
    rows, below = [], []
    for p in persons:
        for key in ("revenue_share", "family_compensation"):
            if type(p.get(key)) is not bool:
                raise refuse(FORM, "IV", f"State {key} as yes or no.", f"Set {key}.")
        a, b = _text(p, "name", "IV", "a"), _text(p, "relationship", "IV", "b")
        d = _text(p, "description", "IV", "d")
        payments = [_amount(v, "IV column c") for v in p.get("payments", ())]
        total = sum(payments, ZERO)
        jv = p.get("joint_venture")
        if (jv is None) == (not payments):
            raise refuse(FORM, "IV column c", f"{a}: enter payments or a joint venture, one row for each.",
                         "Use a separate row for the joint venture.")
        if jv is not None:
            total = _amount(jv.get("invested"), "IV column c")
            shares = [_amount(jv.get(k), "IV column d") for k in ("organization_percent", "person_percent")]
            reportable = total >= Decimal("10000") and all(s > Decimal("10") for s in shares)
        else:
            reportable = (total > Decimal("100000") or any(v > single_limit for v in payments)
                          or (p["family_compensation"] and total > Decimal("10000")))
        row = {"a": a, "b": b, "c": total, "d": d, "e": p["revenue_share"]}
        (rows if reportable else below).append(row)
    return {"rows": rows, "below_thresholds": below, "single_transaction_limit": single_limit,
            "revision": "Rev. December 2024"}
