"""Education credits on the Form 1040 filing copy: Form 8863 and Schedule 3 line 3 (26 USC 25A).

Rules are figured by taxora.form8863; this module checks the student and school facts the form asks for and
places them on the pages. One Part III page per student, one school per student.
"""
import re
from decimal import Decimal, InvalidOperation

from .corporate_filing import mail_problems
from .diagnostics import refuse
from .form8863 import AOC_QUESTIONS
from .text_fit import too_wide

STUDENTS = 4
STUDENT = {"ssn", "credit", "expenses", "institution"}
SCHOOL = {"name", "address", "ein", "received_1098t", "prior_1098t_box7"}
EXCEPTION = "no_1098t_exception"          # the school need not send one (see the Form 8863 instructions)


def _no(message, fix="Correct the education entry."):
    return refuse("Form 1040", "education", message, fix)


def _digits(value):
    return value.replace("-", "")


def _people(q):
    """{ssn digits: name} of everyone who can be a student on this return."""
    rows = [q.get("taxpayer"), q.get("spouse")] + list(q.get("dependents") or [])
    return {_digits(p["ssn"]): f"{p['first']} {p['last']}" for p in rows if p}


def checked(q, year):
    """The education= argument of form1040_from_data, or None without education."""
    if "education" not in q:
        return None
    given = q["education"]
    if q["filing_status"] == "mfs":
        raise _no("No education credit is allowed on a return filed separately.", "Remove education.")
    if type(given) is not dict or set(given) != {"students", "no_refundable_aoc"} \
            or type(given["no_refundable_aoc"]) is not bool:
        raise _no("education needs exactly students (a list) and no_refundable_aoc (true or false: under 24 and "
                  "barred from the refundable part).")
    students = given["students"]
    if type(students) is not list or not 1 <= len(students) <= STUDENTS:
        raise _no(f"education.students takes one to {STUDENTS} students.")
    people, seen, out = _people(q), set(), []
    for n, s in enumerate(students, 1):
        who = f"student {n}"
        if type(s) is not dict or set(s) - {"answers"} != STUDENT:
            raise _no(f"{who} needs exactly: ssn, credit, expenses, institution (and answers for aoc).")
        ssn = _digits(s["ssn"]) if isinstance(s["ssn"], str) else ""
        if ssn not in people:
            raise _no(f"{who}: the ssn must be the taxpayer, spouse or a listed dependent.")
        if ssn in seen:
            raise _no(f"{who}: list each student once.")
        seen.add(ssn)
        if year == 2026 and any(x.startswith("9") for x in (ssn, _digits(q["taxpayer"]["ssn"]))):
            raise _no("For 2026 the filer and the student each need a social security number valid for work.")
        _school(s["institution"], s["credit"], who)
        try:
            expenses = Decimal(s["expenses"])
        except (InvalidOperation, TypeError, ValueError):
            expenses = Decimal(-1)
        if not isinstance(s["expenses"], str) or not expenses.is_finite() or not 0 < expenses < 10_000_000 \
                or expenses.as_tuple().exponent < -2:
            raise _no(f"{who}: expenses must be a positive amount in dollars and cents, as text.")
        row = {"credit": s["credit"], "expenses": s["expenses"]}
        if s["credit"] == "aoc":
            row["answers"] = s.get("answers")
            if type(row["answers"]) is not dict or set(row["answers"]) != set(AOC_QUESTIONS) \
                    or any(type(v) is not bool for v in row["answers"].values()):
                raise _no(f"{who}: answer Form 8863 lines 23-26 (true or false) for the American opportunity credit.")
            if [row["answers"][q_] for q_ in AOC_QUESTIONS] != [False, True, False, False]:
                raise _no(f"{who}: Form 8863 lines 23-26 rule out the American opportunity credit.",
                          "Use the lifetime learning credit (llc) for this student.")
        out.append(row)
    return {"students": out, "no_refundable_aoc": given["no_refundable_aoc"]}


def _school(school, credit, who):
    if credit not in ("aoc", "llc"):
        raise _no(f"{who}: credit must be aoc (American opportunity) or llc (lifetime learning).")
    if type(school) is not dict or set(school) - {EXCEPTION} != SCHOOL:
        raise _no(f"{who}: institution needs exactly: " + ", ".join(sorted(SCHOOL)) + ".")
    texts = {k: school[k] for k in ("name", "address")}
    if any(not isinstance(v, str) or not v.strip() for v in texts.values()):
        raise _no(f"{who}: the institution needs a name and an address.")
    problems = mail_problems(None, texts) + too_wide([(f"{who} institution {k}", v, 265) for k, v in texts.items()], 8)
    if problems:
        raise _no("; ".join(problems) + ".")
    if any(type(school[k]) is not bool for k in ("received_1098t", "prior_1098t_box7")):
        raise _no(f"{who}: received_1098t and prior_1098t_box7 must be true or false.")
    received = school["received_1098t"]
    if not received and school.get(EXCEPTION) is not True:
        raise _no(f"{who}: the credit needs Form 1098-T unless an exception in the Form 8863 instructions applies.",
                  "Set no_1098t_exception to true only after checking the exception.")
    ein = school["ein"]
    needed = credit == "aoc" or received or school["prior_1098t_box7"]
    if not isinstance(ein, str) or (ein or needed) and not re.fullmatch(r"\d{2}-?\d{7}", ein):
        raise _no(f"{who}: the institution ein must have nine digits.")


def pages(q, figured, names):
    """Form 8863 as [first copy (page 1 and student 1), one page 2 for each further student]."""
    ssn = _digits(q["taxpayer"]["ssn"])
    head = {(page, key): value for page in (1, 2)
            for key, value in (("w1", names), ("w2", ssn[:3]), ("w3", ssn[3:5]), ("w4", ssn[5:]))}
    first = {}
    skipped = set(figured["skipped_lines"])
    for line, value in figured["lines"].items():
        if line in skipped:
            continue
        if line in ("6", "17"):                           # whole part and three decimals have their own boxes
            whole, decimals = value.split(".")
            box = 5 if line == "6" else 7
            first[(1, f"w{box}")], first[(1, f"w{box + 1}")] = whole, decimals
        else:
            first[(1, line)] = value
    if q["education"]["no_refundable_aoc"]:
        first[(1, "cb1")] = "X"
    out = []
    people = _people(q)
    for given, lines in zip(q["education"]["students"], figured["students"]):
        number, school = _digits(given["ssn"]), given["institution"]
        page = {k: v for k, v in head.items() if k[0] == 2}
        page.update({(2, "w5"): people[number], (2, "w6"): number[:3], (2, "w7"): number[3:5], (2, "w8"): number[5:],
                     (2, "w9"): school["name"].strip(), (2, "w11"): school["address"].strip(),
                     (2, "cb1" if school["received_1098t"] else "cb2"): "X",
                     (2, "cb5" if school["prior_1098t_box7"] else "cb6"): "X"})
        page.update({(2, f"w{13 + i}"): digit for i, digit in enumerate(_digits(school["ein"]))})
        if given["credit"] == "aoc":
            answers = given["answers"]
            for i, question in enumerate(AOC_QUESTIONS):
                page[(2, f"cb{9 + 2 * i + (0 if answers[question] else 1)}")] = "X"
        page.update({(2, k): v for k, v in lines.items()})
        out.append(page)
    return [{**{k: v for k, v in head.items() if k[0] == 1}, **first, **out[0]}, *out[1:]]
