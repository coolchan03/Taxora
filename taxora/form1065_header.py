"""Form 1065 (2025) page 1 header, items A through J, and the line 1a caution.

Printed wording read 2026-12-14 from the IRS Assurance Testing System copy of Form 1065
(2025), https://www.irs.gov/pub/irs-wi/ty25-f1065-ats-scenario-a.pdf. Item G has five
boxes on the 2025 form. Item I is the number of Schedules K-1, one "for each person who
was a partner at any time during the tax year", so it is checked against the partner
list. Item F's instructions were not read here; the amount is a reviewed entry.
"""
import re
from datetime import date

from .individual_payroll import WorkpaperError, cents, usd, guided

SOURCE = "Form 1065 (2025) page 1, IRS ATS copy ty25-f1065-ats-scenario-a.pdf"
CAPTIONS = {
    "A": "Principal business activity",
    "B": "Principal product or service",
    "C": "Business code number",
    "D": "Employer identification number",
    "E": "Date business started",
    "F": "Total assets (see instructions)",
    "G": "Check applicable boxes:",
    "H": "Check accounting method:",
    "I": "Number of Schedules K-1. Attach one for each person who was a partner at any time during the tax year:",
    "J": "Check if Schedules C and M-3 are attached",
}
G_BOXES = {"1": "Initial return", "2": "Final return", "3": "Name change", "4": "Address change",
           "5": "Amended return"}
H_METHODS = {"1": "Cash", "2": "Accrual", "3": "Other (specify):"}
CAUTION = ("Caution: Include only trade or business income and expenses on lines 1a through 23 below. "
           "See instructions for more information.")
KEYS = ("A", "B", "C", "D", "E", "F", "G", "H", "H_other", "partners_during_year", "J")


def header(entries, tax_year=2025):
    """Validate items A-J and return the header model.

    Items A-J and the item G/H boxes are printed the same on the 2024 and 2025
    forms; only the tax-year check for item E follows the return year.
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise guided("Form 1065", "tax year",
            "Form 1065 header supports tax years 2024 and 2025.",
            "Set tax_year to 2024 or 2025.")
    if type(entries) is not dict or set(entries) != set(KEYS):
        raise guided("Form 1065", "items A-J",
            "The Form 1065 header needs items A through J.",
            f"Give the header with exactly these keys: {', '.join(KEYS)}.")
    out = {}
    for k in ("A", "B"):
        v = entries[k]
        if type(v) is not str or not v.strip() or len(v) > 100:
            raise guided("Form 1065", f"item {k}",
                f"Form 1065 item {k} needs an entry.",
                f"Enter item {k} ({CAPTIONS[k]}) as 1 to 100 characters.")
        out[k] = v.strip()
    if type(entries["C"]) is not str or not re.fullmatch(r"[0-9]{6}", entries["C"]):
        raise guided("Form 1065", "item C",
            "Form 1065 item C needs a six-digit business code.",
            "Enter the business code as exactly six digits.")
    out["C"] = entries["C"]
    if type(entries["D"]) is not str or not re.fullmatch(r"[0-9]{2}-[0-9]{7}", entries["D"]):
        raise guided("Form 1065", "item D",
            "Form 1065 item D needs an EIN as NN-NNNNNNN.",
            "Enter the EIN as two digits, a hyphen and seven digits.")
    out["D"] = entries["D"]
    try:
        started = date.fromisoformat(entries["E"]) if type(entries["E"]) is str else None
    except ValueError:
        started = None
    if started is None or started.isoformat() != entries["E"] or started > date(tax_year, 12, 31):
        raise guided("Form 1065", "item E",
            "Form 1065 item E needs the date the business started (YYYY-MM-DD).",
            "Enter a real start date as YYYY-MM-DD, no later than December 31 of the tax year.")
    out["E"] = entries["E"]
    out["F"] = usd(cents(entries["F"]))
    g = entries["G"]
    if type(g) is not list or len(set(g)) != len(g) or any(b not in G_BOXES for b in g):
        raise guided("Form 1065", "item G",
            "Form 1065 item G takes boxes 1 to 5.",
            "Give item G as a list of distinct box numbers \"1\" through \"5\", or an empty list.")
    out["G"] = sorted(g)
    if entries["H"] not in H_METHODS:
        raise guided("Form 1065", "item H",
            "Form 1065 item H needs one accounting method box.",
            "Set H to \"1\" (cash), \"2\" (accrual) or \"3\" (other).")
    out["H"] = entries["H"]
    other = entries["H_other"]
    if (entries["H"] == "3") != (other is not None):
        raise guided("Form 1065", "item H",
            "Form 1065 item H 'Other' needs its method, and only it.",
            "With H \"3\" put the method in H_other; with H \"1\" or \"2\" set H_other to null.")
    if other is not None:
        if type(other) is not str or not other.strip() or len(other) > 60:
            raise guided("Form 1065", "item H",
                "Describe the other accounting method.",
                "Enter H_other as 1 to 60 characters naming the accounting method.")
        out["H_other"] = other.strip()
    partners = entries["partners_during_year"]
    if type(partners) is not list or len(set(partners)) != len(partners) or len(partners) < 2:
        raise guided("Form 1065", "item I",
            "List each person who was a partner at any time during the year (at least two).",
            "Give partners_during_year as a list of at least two distinct partners.")
    out["I"] = len(partners)
    if type(entries["J"]) is not bool:
        raise guided("Form 1065", "item J",
            "Form 1065 item J is a checkbox.",
            "Set J to true or false.")
    out["J"] = entries["J"]
    source = (SOURCE if tax_year == 2025 else
              "Form 1065 (2024) page 1 header, printed f1065--2024.pdf")
    return {"items": out, "partners": list(partners), "caution": CAUTION, "source": source}


def render_text(model):
    i = model["items"]
    lines = [f"{k}  {CAPTIONS[k]}  {i[k]}" for k in ("A", "B", "C", "D", "E")]
    lines.append(f"F  {CAPTIONS['F']}  ${i['F']}")
    lines.append("G  " + CAPTIONS["G"] + "  " + "  ".join(
        f"({b}) [{'X' if b in i['G'] else ' '}] {t}" for b, t in G_BOXES.items()))
    lines.append("H  " + CAPTIONS["H"] + "  " + "  ".join(
        f"({b}) [{'X' if b == i['H'] else ' '}] {t}" for b, t in H_METHODS.items())
                 + (f" {i['H_other']}" if "H_other" in i else ""))
    lines.append(f"I  {CAPTIONS['I']}  {i['I']}")
    lines.append(f"J  [{'X' if i['J'] else ' '}] {CAPTIONS['J']}")
    lines.append(model["caution"])
    return "\n".join(lines)
