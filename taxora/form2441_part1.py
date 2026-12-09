"""Form 2441 (2025) Part I, care providers, checked against the printed form and the
2025 instructions (i2441--2025.pdf, "Part I. Persons or Organizations Who Provided the Care").

Columns: (a) provider name, (b) address, (c) SSN/ITIN/EIN or "Tax-Exempt" or "LAFCP",
(d) household employee Yes/No, (e) amount paid in 2025. Review-only.

The instructions give no formula from the Part I total (column e) to Part II line 2 column (d),
so this module reports the column (e) total as a figure and links it to no line. It refuses rows
that break printed rules: missing name/address, bad identifier, missing Yes/No, a negative amount,
more than three providers without the statement box, and the employer-plan rule (employer-paid
care is entered as "See W-2" with column (c) blank, "No", and -0-).
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

SPECIAL_IDS = ("Tax-Exempt", "LAFCP")
_SSN = re.compile(r"\d{3}-?\d{2}-?\d{4}\Z|\d{9}\Z")
_EIN = re.compile(r"\d{2}-?\d{7}\Z")


class Form2441Part1Error(DiagnosticError):
    """Structured refusal for invalid Form 2441 Part I provider data."""

    def __init__(self, message):
        super().__init__(make("blocker", "Form 2441", "Part I", str(message),
                              "Correct the reviewed Part I provider row and recalculate."))


def _check_id(value):
    if value in SPECIAL_IDS:
        return
    if _SSN.fullmatch(value) or _EIN.fullmatch(value):
        return
    raise Form2441Part1Error("Form 2441 Part I column (c) must be an SSN, ITIN or EIN, "
                             "'Tax-Exempt' or 'LAFCP'.")


def part1(rows, *, more_than_three_statement=False, no_providers=False, employer_paid=False):
    """Validate Part I rows and return the column (e) total as a cent string.

    rows: list of dicts with keys name, address, identifier, household ("Yes" or "No"), paid.
    employer_paid: the employer's dependent care plan furnished the care (the "See W-2" row).
    no_providers: no care providers for 2025 (line 1 column (a) is "none").
    """
    if no_providers:
        if rows:
            raise Form2441Part1Error("Form 2441 Part I: 'none' cannot be combined with provider rows.")
        return "0.00"
    if not rows:
        raise Form2441Part1Error("Form 2441 Part I needs a provider row, or 'none' if there were no providers.")
    if len(rows) > 3 and not more_than_three_statement:
        raise Form2441Part1Error("Form 2441 Part I: more than three providers need the statement box checked.")
    total = Decimal("0")
    for i, row in enumerate(rows, 1):
        label = f"provider {i}"
        if employer_paid and i == 1:
            if (row.get("name") != "Your employer" or row.get("address") != "See W-2"
                    or row.get("identifier") not in ("", None) or row.get("household") != "No"):
                raise Form2441Part1Error(
                    "Form 2441 Part I: employer-paid care is entered as your employer, 'See W-2', "
                    "column (c) blank, 'No', and -0- in column (e).")
            total += Decimal("0")
            continue
        if not row.get("name") or not row.get("address"):
            raise Form2441Part1Error(f"Form 2441 Part I {label}: name and address are required.")
        if row.get("identifier") in (None, ""):
            raise Form2441Part1Error(f"Form 2441 Part I {label}: identifier (column c) is required.")
        _check_id(row["identifier"])
        if row.get("household") not in ("Yes", "No"):
            raise Form2441Part1Error(f"Form 2441 Part I {label}: column (d) must be Yes or No.")
        try:
            paid = money(row.get("paid"))
        except (ValueError, TypeError) as exc:
            raise Form2441Part1Error(f"Form 2441 Part I {label} column (e): {exc}") from None
        if paid < 0:
            raise Form2441Part1Error(f"Form 2441 Part I {label} column (e) cannot be negative.")
        total += paid
    return format(total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f")
