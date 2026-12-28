"""Schedule N (Form 1120) 2025, Foreign Operations of U.S. Corporations, page 1 checks.

Source (pinned, data/irs-2025-pdf-sha256.json): f1120sn--2025.pdf, SHA-256
4fe7f3cc61edf97ace089b5889b045581f25ad9d06d1d51bbd37ada8dd1c0444.  The form's page 2
carries its instructions.  Schedule N has no tax computation: the module records the
answers, checks the printed cross-requirements, and lists the forms or statements the
answers call for.

Checked against the printed form and page 2 instructions:
- Lines 1a, 3, 5, 6a, 7a and 8 are Yes/No answers.  Counts on lines 1b, 1c, 2, 4b, 7b
  and the line 7c dollar total are whole numbers / nonnegative cents.
- Question 1a Yes: the corporation generally attaches Form 8858 for each FDE and FB, or
  the statement in lieu of Form 8858 described on page 2.  A zero line 1b count does
  not fail here because the statement exception is reviewed outside this module.
- Question 6a Yes: the form asks for the name of the foreign country (line 6b).  It is
  required here.  FinCEN Form 114 is filed separately, not attached to the return.
- Question 7a Yes: attach a separate Form 8873 for each transaction or group, so at
  least one Form 8873 (line 7b) is required.  When 7a is No, lines 7b and 7c must be
  zero.
- Question 3 Yes: a statement listing the foreign partnerships is required (page 2
  gives the four items).  Question 5 Yes: Form 3520 may be required.  Question 8 Yes:
  attach Form 8938.
- The schedule is required when any answer is Yes or any attachment count / line 7c is
  more than zero.  All No with zero counts means it is not required.

Reviewed facts only: the module does not judge the underlying ownership, CFC status,
foreign account balances, or whether a statement exception applies.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedule N (Form 1120)"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
SOURCES = {
    "file": "f1120sn--2025.pdf",
    "url": "https://www.irs.gov/pub/irs-prior/f1120sn--2025.pdf",
    "sha256": "4fe7f3cc61edf97ace089b5889b045581f25ad9d06d1d51bbd37ada8dd1c0444",
}


def _yesno(value, line, label, *, required=True):
    if value is None or value == "":
        if required:
            raise refuse(FORM, line, f"Answer line {line}: {label}.", f"Choose Yes or No for line {line}.")
        return None
    if type(value) is bool:
        return value
    if type(value) is int and value in (0, 1):
        return bool(value)
    if type(value) is str:
        text = value.strip().lower()
        if text in ("yes", "y", "true", "1"):
            return True
        if text in ("no", "n", "false", "0"):
            return False
    raise refuse(FORM, line, f"Line {line} must be Yes or No.", f"Choose Yes or No for line {line}.")


def _count(value, line, label):
    if value is None or value == "":
        return 0
    if type(value) is bool:
        raise refuse(FORM, line, f"{label} must be a whole number.", f"Enter a whole number on line {line}.")
    if type(value) is int:
        number = value
    elif type(value) is str and value.strip().isdigit():
        number = int(value.strip())
    else:
        raise refuse(FORM, line, f"{label} must be a whole number.", f"Enter a whole number on line {line}.")
    if number < 0:
        raise refuse(FORM, line, f"{label} cannot be negative.", f"Enter zero or more on line {line}.")
    return number


def _amount(value, line, label):
    if value is None or value == "":
        return ZERO
    if isinstance(value, bool):
        raise refuse(FORM, line, f"{label} must be an amount.", f"Enter line {line} as a number such as 1200.50.")
    try:
        result = money(str(value))
    except ValueError:
        raise refuse(FORM, line, f"{label} must be an amount with at most two decimals.",
                     f"Enter line {line} as a number such as 1200.50.") from None
    if result < ZERO:
        raise refuse(FORM, line, f"{label} cannot be negative.", f"Enter line {line} as zero or more.")
    return result


def _fmt(value):
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"


def schedule_n(*, line_1a=None, line_3=None, line_5=None, line_6a=None, line_7a=None, line_8=None,
               forms_8858=0, forms_8964_tra_us=0, forms_8964_tra_cfc=0, forms_8865=0, forms_5471=0,
               foreign_country=None, forms_8873=0, line_7c="0", reviewed=False, tax_year=2025):
    """Check Schedule N (Form 1120) 2025 page 1 and list the attachments it calls for."""
    if type(tax_year) is not int or tax_year != 2025:
        raise refuse(FORM, "Tax year", "Schedule N is built for 2025 from the pinned 2025 form.",
                     "Use tax_year 2025.")
    if reviewed is not True:
        raise refuse(FORM, "Review", "Review the answers and counts, then mark the workpaper reviewed.",
                     "Set reviewed to true after checking the entries.")
    a1 = _yesno(line_1a, "1a", "foreign disregarded entity or foreign branch")
    a3 = _yesno(line_3, "3", "10% or more interest in another foreign partnership")
    a5 = _yesno(line_5, "5", "distribution from, grantor of, or transferor to a foreign trust")
    a6 = _yesno(line_6a, "6a", "foreign financial account interest or signature authority")
    a7 = _yesno(line_7a, "7a", "extraterritorial income exclusion claimed")
    a8 = _yesno(line_8, "8", "specified domestic entity required to file Form 8938")

    counts = {
        "forms_8858": _count(forms_8858, "1b", "Forms 8858 attached"),
        "forms_8964_tra_us": _count(forms_8964_tra_us, "1c", "Forms 8964-TRA (U.S.) attached"),
        "forms_8964_tra_cfc": _count(forms_8964_tra_cfc, "1c", "Forms 8964-TRA (CFC) attached"),
        "forms_8865": _count(forms_8865, "2", "Forms 8865 attached"),
        "forms_5471": _count(forms_5471, "4b", "Forms 5471 attached"),
        "forms_8873": _count(forms_8873, "7b", "Forms 8873 attached"),
    }
    country = "" if foreign_country is None else str(foreign_country).strip()
    if a6 and not country:
        raise refuse(FORM, "6b", "Line 6a is Yes, so enter the name of the foreign country on line 6b.",
                     "Enter the foreign country or countries on line 6b.")
    if not a6 and country:
        raise refuse(FORM, "6b", "Line 6b is completed only when line 6a is Yes.",
                     "Clear line 6b or change line 6a to Yes.")
    total_7c = _amount(line_7c, "7c", "Total of line 52 of all Forms 8873")
    if a7:
        if counts["forms_8873"] == 0:
            raise refuse(FORM, "7b", "Line 7a is Yes, so attach at least one Form 8873 and enter its count on line 7b.",
                         "Enter the number of Forms 8873 attached on line 7b.")
    else:
        if counts["forms_8873"] or total_7c != ZERO:
            raise refuse(FORM, "7b", "Lines 7b and 7c are completed only when line 7a is Yes.",
                         "Enter zero on lines 7b and 7c, or change line 7a to Yes.")

    attachments = []
    notes = []
    if a1:
        attachments.append("Form 8858 for each FDE and FB, or the page 2 statement in lieu of Form 8858")
        notes.append("Line 1a Yes: attach Form 8858 for each foreign disregarded entity and foreign branch, "
                     "or the statement in lieu of Form 8858 if the exception applies.")
    if counts["forms_8858"]:
        attachments.append(f"{counts['forms_8858']} Form(s) 8858")
    if counts["forms_8964_tra_us"] or counts["forms_8964_tra_cfc"]:
        attachments.append("Form 8964-TRA")
    if counts["forms_8865"]:
        attachments.append(f"{counts['forms_8865']} Form(s) 8865")
    if a3:
        attachments.append("Statement listing each foreign partnership (name and EIN, forms filed, "
                           "partnership representative, tax year dates)")
    if counts["forms_5471"]:
        attachments.append(f"{counts['forms_5471']} Form(s) 5471")
    if a5:
        attachments.append("Form 3520 if the foreign trust rules require it (page 2 instructions)")
    if a6:
        attachments.append("FinCEN Form 114 (BSA e-Filing System; not attached to the return)")
    if a7:
        attachments.append(f"{counts['forms_8873']} Form(s) 8873")
    if a8:
        attachments.append("Form 8938")

    required = any((a1, a3, a5, a6, a7, a8)) or any(counts.values()) or total_7c != ZERO
    out = {
        "form": FORM,
        "tax_year": 2025,
        "answers": {"1a": a1, "3": a3, "5": a5, "6a": a6, "7a": a7, "8": a8},
        "counts": counts,
        "line_6b": country or None,
        "line_7c": _fmt(total_7c),
        "lines": {"7c": _fmt(total_7c)},
        "schedule_required": required,
        "attachments": attachments,
        "review_notes": notes,
        "sources": dict(SOURCES),
    }
    return out
