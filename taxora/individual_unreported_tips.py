"""Tips an employee didn't report to the employer, on a 2025 or 2026 Form 1040 filing copy: Form 4137, one for each person.

The lines come from `form4137_unreported_tips`. Line 4 is income on Form 1040 line 1c. Line 13 goes to Schedule 2 line 5 for 2025 and
line 16a for 2026 (f4137--2025.pdf and f4137--2026.pdf, pinned).

Refused rather than guessed: tips from a government job or railroad, pay and tips over the Additional Medicare Tax limit (Form 8959 line 2),
self-employment earnings beside them (Schedule SE line 8b), and the tips deduction on Schedule 1-A. The penalty for not reporting tips
(half of this tax, unless there was reasonable cause) is billed by the IRS and isn't figured.
"""
import re
from decimal import Decimal

from .corporate_filing import mail_problems
from .form4137_unreported_tips import unreported_tips
from .form8959 import THRESHOLD
from .individual_schedules import _no, _whole_amount
from .text_fit import too_wide

ENTRY, ZERO = "unreported_tips", Decimal("0.00")
FACTS = ("none_from_a_government_or_railroad_job", "allocated_tips_in_box_8_are_counted_unless_records_show_less", "no_tips_deduction_is_claimed")
FACT_LABELS = ("None of these tips came from a government or railroad job",
               "Allocated tips in box 8 of a W-2 are counted, unless written records show a smaller amount",
               "No deduction for tips is claimed on this return (it isn't figured together with these tips)")
ROW = ("who", "employer", "ein", "received", "reported")
PERSON = ("under_20_in_a_month", "social_security_wages")
BESIDE = ("business", "second_business", "farm", "k1_income", "high_income", "tips", "tips_by_employer")
ROWS = 5
LINES = ("2", "3", "4", "5", "6", "8", "9", "10", "11", "12", "13")


def figure(q, medicare_wages, year=2025):
    """{"income": line 4 for everyone, "tax": line 13 for everyone, "people": {who: lines}}, or None."""
    if ENTRY not in q:
        return None
    given = q[ENTRY]
    beside = [name for name in BESIDE if name in q]
    if beside:
        raise _no("Unreported tips are not figured together with: " + ", ".join(beside) + ".", "Prepare this return by hand.")
    rows = given.get("employers") if type(given) is dict else None
    if type(rows) is not list or not rows or any(type(row) is not dict or set(row) != set(ROW) for row in rows):
        raise _no("unreported_tips needs facts, a part for each person on the return, and employers with exactly: " + ", ".join(ROW) + ".")
    people = {row["who"] for row in rows if isinstance(row["who"], str)}
    filers = {who for who in ("taxpayer", "spouse") if who in q}
    if people - filers or not all(isinstance(row["who"], str) for row in rows):
        raise _no("unreported_tips who must be taxpayer, or spouse on a joint return.")
    if set(given) != {"employers", "facts"} | filers or any(type(given[who]) is not dict or set(given[who]) != set(PERSON) for who in filers):
        raise _no("unreported_tips needs, for each person on the return, exactly: " + ", ".join(PERSON) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("unreported_tips needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Form 4137 by hand.")
    problems = []
    for n, row in enumerate(rows, 1):
        if not isinstance(row["employer"], str) or not row["employer"].strip():
            raise _no(f"unreported_tips employer {n} needs a name.")
        if not isinstance(row["ein"], str) or not re.fullmatch(r"\d{2}-?\d{7}", row["ein"]):
            problems.append(f"unreported_tips employer {n} ein must have nine digits, from box b of the W-2")
    names = [(f"unreported_tips employer {n}", row["employer"], 235) for n, row in enumerate(rows, 1)]
    problems += mail_problems(None, {label: value for label, value, _ in names}) + too_wide(names, 9)
    if problems:
        raise _no("; ".join(problems) + ".")
    out, wages = {}, ZERO
    for who in ("taxpayer", "spouse"):
        if who not in filers:
            continue
        small, box = (_whole_amount(given[who][name], f"unreported_tips {who} {name}") for name in PERSON)
        wages += box
        if who not in people:
            if small:
                raise _no(f"unreported_tips {who} under_20_in_a_month needs an employer.")
            continue
        own = [row for row in rows if row["who"] == who]
        if len(own) > ROWS:
            raise _no(f"Form 4137 has room for {ROWS} employers.", "More need a statement this printer does not produce.")
        amounts = [{name: _whole_amount(row[name], f"{row['employer'].strip()} tips {name}") for name in ("received", "reported")} for row in own]
        for row, amount in zip(own, amounts):
            if amount["reported"] >= amount["received"]:
                raise _no(f"{row['employer'].strip()}: tips received must be more than tips reported.", "Leave out an employer that was told about every tip.")
        if small > sum(a["received"] - a["reported"] for a in amounts):
            raise _no(f"unreported_tips {who} under_20_in_a_month can't be more than the tips not reported.")
        out[who] = unreported_tips(amounts, tips_under_20=f"{small:.2f}", social_security_wages=f"{box:.2f}", reviewed=True, tax_year=year)
    if wages > medicare_wages:
        raise _no("unreported_tips social_security_wages can't add up to more than medicare_wages.")
    limit = Decimal(THRESHOLD[q["filing_status"]]) / 100
    if medicare_wages + sum(lines["line6"] for lines in out.values()) > min(limit, Decimal(200000)):
        raise _no("Pay and tips this high can call for Form 8959, which is not figured with unreported tips.", "Prepare this return by hand.")
    return {"income": sum(lines["line4"] for lines in out.values()), "tax": sum(lines["line13"] for lines in out.values()), "people": out}


def print_values(q, done, year=2025):
    """One Form 4137 for each person."""
    sheets = []
    for who, lines in done["people"].items():
        person, digits = q[who], q[who]["ssn"].replace("-", "")
        sheet = {(1, "w_name" if year == 2026 else "w1"): f"{person['first'].strip()} {person['last'].strip()}",
                 (1, "w_ssn" if year == 2026 else "w2"): f"{digits[:3]}-{digits[3:5]}-{digits[5:]}",
                 **{(1, line): f"{lines['line' + line]:.2f}" for line in LINES}}
        for n, row in enumerate(row for row in q[ENTRY]["employers"] if row["who"] == who):
            texts = (row["employer"].strip(), row["ein"].replace("-", ""), *(f"{Decimal(str(row[name])):.2f}" for name in ("received", "reported")))
            sheet.update({(1, f"w{3 + 4 * n + k}"): text for k, text in enumerate(texts)})
        sheets.append(sheet)
    return sheets
