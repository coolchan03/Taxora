"""Wages from a firm that withheld no social security or Medicare tax, on a 2025 or 2026 Form 1040 filing copy: Form 8919, one for each person.

The lines come from `form8919_uncollected`. Line 6 is income on Form 1040 line 1g. Line 13 goes to Schedule 2 line 6 for 2025 and line 16b
for 2026 (f8919--2025.pdf and f8919--2026.pdf, pinned). Whether someone was an employee is the filer's position, given as a reason code.

Refused rather than guessed: railroad pay, pay over the Additional Medicare Tax limit (Form 8959 line 3), self-employment earnings beside it
(Schedule SE line 8c), and Form 4137 on the same return.
"""
import re
from datetime import date
from decimal import Decimal

from .corporate_filing import mail_problems
from .form8919_uncollected import CODES, uncollected_tax
from .form8959 import THRESHOLD
from .individual_schedules import _no, _whole_amount
from .text_fit import too_wide

ENTRY, ZERO = "uncollected_tax_wages", Decimal("0.00")
FACTS = ("worked_as_an_employee", "wages_are_not_on_a_w2_or_entered_as_business_income", "form_ss_8_is_filed_for_every_reason_g", "no_railroad_retirement_pay")
FACT_LABELS = ("The work was done as an employee, not as an independent contractor",
               "These wages are not on a W-2, and are not entered as wages, business income or other income",
               "A Form SS-8 is filed by the day this return is, for every firm with reason G",
               "No filer had railroad retirement pay")
REASONS = (("A", "A: an IRS determination letter says employee"), ("C", "C: other IRS mail says employee"),
           ("G", "G: Form SS-8 is filed, with no reply yet"), ("H", "H: the firm gave both a W-2 and a Form 1099"))
ROW = ("who", "firm", "ein", "reason", "form_1099", "wages")
BESIDE = ("business", "second_business", "farm", "k1_income", "high_income", "unreported_tips")
ROWS = 5
LINES = ("6", "8", "9", "10", "11", "12", "13")


def _dated(row, year):
    """Column (d), MM/DD/YYYY, or blank. Only reasons A and C have a letter."""
    if (row["reason"] in ("A", "C")) != ("letter_date" in row):
        raise _no(f"{row['firm'].strip()}: letter_date is needed exactly for reasons A and C.", "Enter the date on the IRS letter.")
    if "letter_date" not in row:
        return ""
    try:
        day = date.fromisoformat(row["letter_date"])
    except (TypeError, ValueError):
        raise _no(f"{row['firm'].strip()}: letter_date must be a date as YYYY-MM-DD.") from None
    if day.year > year + 1:
        raise _no(f"{row['firm'].strip()}: letter_date is after the return is due.")
    return day.strftime("%m/%d/%Y")


def figure(q, medicare_wages, year=2025):
    """{"income": line 6 for everyone, "tax": line 13 for everyone, "people": {who: lines}}, or None."""
    if ENTRY not in q:
        return None
    given = q[ENTRY]
    beside = [name for name in BESIDE if name in q]
    if beside:
        raise _no("Wages with no social security tax withheld are not figured together with: " + ", ".join(beside) + ".", "Prepare this return by hand.")
    rows = given.get("firms") if type(given) is dict else None
    if type(rows) is not list or not rows or set(given) != {"firms", "social_security_wages", "facts"} \
            or any(type(row) is not dict or set(row) - {"letter_date"} != set(ROW) for row in rows):
        raise _no("uncollected_tax_wages needs facts, social_security_wages, and firms with: " + ", ".join(ROW) + "; and letter_date for reasons A and C.")
    filers, boxes = [who for who in ("taxpayer", "spouse") if who in q], given["social_security_wages"]
    if type(boxes) is not dict or set(boxes) != set(filers):
        raise _no("uncollected_tax_wages social_security_wages needs an amount for each person on the return.")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("uncollected_tax_wages needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Form 8919 by hand.")
    problems = []
    for n, row in enumerate(rows, 1):
        if row["who"] not in filers:
            raise _no(f"uncollected_tax_wages firm {n}: who must be taxpayer, or spouse on a joint return.")
        if not isinstance(row["firm"], str) or not row["firm"].strip():
            raise _no(f"uncollected_tax_wages firm {n} needs a name.")
        if row["reason"] not in CODES:
            raise _no(f"{row['firm'].strip()}: reason must be A, C, G or H.")
        if type(row["form_1099"]) is not bool or row["reason"] == "H" and not row["form_1099"]:
            raise _no(f"{row['firm'].strip()}: form_1099 must be true or false, and true for reason H.")
        if not isinstance(row["ein"], str) or not re.fullmatch(r"\d{2}-?\d{7}", row["ein"]):
            problems.append(f"uncollected_tax_wages firm {n} ein must have nine digits")
    names = [(f"uncollected_tax_wages firm {n}", row["firm"], 178) for n, row in enumerate(rows, 1)]
    problems += mail_problems(None, {label: value for label, value, _ in names}) + too_wide(names, 9)
    if problems:
        raise _no("; ".join(problems) + ".")
    out, total = {}, ZERO
    for who in filers:
        box = _whole_amount(boxes[who], f"uncollected_tax_wages social_security_wages {who}")
        total += box
        own = [row for row in rows if row["who"] == who]
        if len(own) > ROWS:
            raise _no(f"Form 8919 has room for {ROWS} firms.", "More need another form this printer does not produce.")
        firms = []
        for row in own:
            paid = _whole_amount(row["wages"], f"{row['firm'].strip()} wages")
            if not paid:
                raise _no(f"{row['firm'].strip()}: wages must be more than zero.", "Remove that firm.")
            firms.append({"reason_code": row["reason"], "determination_date": _dated(row, year), "form_1099_received": row["form_1099"], "wages": paid})
        if own:
            out[who] = uncollected_tax(firms, other_ss_wages=f"{box:.2f}", reviewed=True, tax_year=year)
    if total > medicare_wages:
        raise _no("uncollected_tax_wages social_security_wages can't add up to more than medicare_wages.")
    limit = min(Decimal(THRESHOLD[q["filing_status"]]) / 100, Decimal(200000))
    if medicare_wages + sum(lines["line6"] for lines in out.values()) > limit:
        raise _no("Pay this high can call for Form 8959, which is not figured with Form 8919.", "Prepare this return by hand.")
    return {"income": sum(lines["line6"] for lines in out.values()), "tax": sum(lines["line13"] for lines in out.values()), "people": out}


def print_values(q, done, year=2025):
    """One Form 8919 for each person."""
    sheets = []
    for who, lines in done["people"].items():
        person, digits = q[who], q[who]["ssn"].replace("-", "")
        sheet = {(1, "w_name" if year == 2026 else "w1"): f"{person['first'].strip()} {person['last'].strip()}",
                 (1, "w_ssn" if year == 2026 else "w2"): f"{digits[:3]}-{digits[3:5]}-{digits[5:]}",
                 **{(1, line): f"{lines['line' + line]:.2f}" for line in LINES}}
        for n, row in enumerate(row for row in q[ENTRY]["firms"] if row["who"] == who):
            number = row["ein"].replace("-", "")
            texts = (row["firm"].strip(), f"{number[:2]}-{number[2:]}", row["reason"], _dated(row, year), f"{Decimal(str(row['wages'])):.2f}")
            sheet.update({(1, f"w{3 + 5 * n + k}"): text for k, text in enumerate(texts) if text})
            if row["form_1099"]:
                sheet[1, f"cb{n + 1}"] = "X"
        sheets.append(sheet)
    return sheets
