"""Form 990 (2025) Part V (other IRS filings and tax compliance) and Part VI (governance,
management and disclosure): required answers, dependent sub-questions, derived answers and the
Schedule O explanations they trigger, plus the Part I lines 3-5 values they feed.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f990--2025.pdf Part V lines 1-7
and 14-16, Part VI Sections A-C.

Part V dependencies as printed: 2b only when 2a is at least 1; 3b only when 3a is Yes; 4b (the
country) only when 4a is Yes; 5c only when 5a or 5b is Yes; 6b only when 6a is Yes; 7b only when
7a is Yes; 7d only when 7c is Yes; 14b only when 14a is Yes. Line 3a is derived: unrelated business
gross income of $1,000 or more makes it Yes, and a conflicting answer is refused. Line 1b can't be
more than line 1a.
Part VI dependencies: 1b is no more than 1a; 10b only when 10a is Yes; 12b and 12c only when 12a
is Yes; 16b only when 16a is Yes. Schedule O explanations: a Yes on lines 2-7b, a No on 8a, 8b or
10b (Part VI header), a Yes on 9, 12c, 15a or 15b, a No on Part V 3b or 14b, plus lines 11b and 19
which every filer explains (Part IV line 38).

Refused (ValueError): a missing required answer, an answer to a skipped sub-question, a negative
or inconsistent count, a missing Section C item, and an unreviewed input set.
Not built: the organization-type-specific Part V lines 8-13 and 17, and the explanations' text.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

THOUSAND = Decimal("1000")

PART5_ALWAYS = ("1c", "3a", "4a", "5a", "5b", "6a", "7a", "7c", "7e", "7f", "7g", "7h", "14a", "15",
                "16")
PART5_CONDITIONAL = {"2b": None, "3b": "3a", "5c": None, "6b": "6a", "7b": "7a", "14b": "14a"}
PART6_ALWAYS = ("2", "3", "4", "5", "6", "7a", "7b", "8a", "8b", "9", "10a", "11a", "12a", "13",
                "14", "15a", "15b", "16a")
PART6_CONDITIONAL = {"10b": "10a", "12b": "12a", "12c": "12a", "16b": "16a"}


def _bool(label, value):
    if not isinstance(value, bool):
        raise refuse('Form 990', 'n/a', f"Form 990 {label} needs an explicit Yes or No answer.", f"Form 990 {label} needs an explicit Yes or No answer.")
    return value


def _count(label, value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise refuse('Form 990', 'n/a', f"Form 990 {label} needs a whole number of zero or more.", f"Form 990 {label} needs a whole number of zero or more.")
    return value


def part5(*, answers, line1a, line1b, line2a, unrelated_gross_income, country_4b=None,
          line7d=None, reviewed):
    """Part V. answers: {line: bool}; counts are separate arguments."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Form 990 Part V requires an explicitly reviewed input set.", "Form 990 Part V requires an explicitly reviewed input set.")
    a1, b1 = _count("Part V line 1a", line1a), _count("Part V line 1b", line1b)
    if b1 > a1:
        raise refuse('Form 990', '1b', "Form 990 Part V line 1b can't be more than line 1a.", "Form 990 Part V line 1b can't be more than line 1a.")
    n2a = _count("Part V line 2a", line2a)
    out = {line: _bool(f"Part V line {line}", answers.get(line)) for line in PART5_ALWAYS}
    gross = money(unrelated_gross_income if isinstance(unrelated_gross_income, str)
                  else str(unrelated_gross_income))
    if gross < 0:
        raise refuse('Form 990', 'n/a', "Form 990 Part V unrelated business gross income can't be negative.", "Form 990 Part V unrelated business gross income can't be negative.")
    if gross >= THOUSAND and not out["3a"]:
        raise refuse('Form 990', '3a', "Form 990 Part V line 3a must be Yes: unrelated business gross income "
                         "is $1,000 or more.", "Form 990 Part V line 3a must be Yes: unrelated business gross income "
                         "is $1,000 or more.")
    needs = {"2b": n2a >= 1, "5c": answers.get("5a") is True or answers.get("5b") is True}
    for sub, parent in PART5_CONDITIONAL.items():
        applies = needs[sub] if parent is None else out[parent]
        given = answers.get(sub)
        if applies:
            out[sub] = _bool(f"Part V line {sub}", given)
        elif given is not None:
            raise refuse('Form 990', 'see message', f"Form 990 Part V line {sub} is skipped here; remove the answer.", f"Form 990 Part V line {sub} is skipped here; remove the answer.")
    if out["4a"] and not (country_4b or "").strip():
        raise refuse('Form 990', '4b', "Form 990 Part V line 4b needs the name of the foreign country.", "Form 990 Part V line 4b needs the name of the foreign country.")
    if out["7c"]:
        out["7d"] = _count("Part V line 7d", line7d)
    elif line7d is not None:
        raise refuse('Form 990', '7d', "Form 990 Part V line 7d is skipped when line 7c is No.", "Form 990 Part V line 7d is skipped when line 7c is No.")
    o = []
    if out.get("3b") is False:
        o.append("Part V line 3b: explain why no Form 990-T was filed")
    if out.get("14b") is False:
        o.append("Part V line 14b: explain why no Form 720 was filed")
    return {"answers": out, "line1a": a1, "line1b": b1, "line2a": n2a,
            "part1_line5": n2a, "schedule_o": o}


def part6(*, answers, line1a, line1b, line17_states, line18_methods, line20_contact, reviewed):
    """Part VI Sections A-C."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Form 990 Part VI requires an explicitly reviewed input set.", "Form 990 Part VI requires an explicitly reviewed input set.")
    a1, b1 = _count("Part VI line 1a", line1a), _count("Part VI line 1b", line1b)
    if b1 > a1:
        raise refuse('Form 990', '1b', "Form 990 Part VI line 1b can't be more than line 1a.", "Form 990 Part VI line 1b can't be more than line 1a.")
    out = {line: _bool(f"Part VI line {line}", answers.get(line)) for line in PART6_ALWAYS}
    for sub, parent in PART6_CONDITIONAL.items():
        given = answers.get(sub)
        if out[parent]:
            out[sub] = _bool(f"Part VI line {sub}", given)
        elif given is not None:
            raise refuse('Form 990', 'see message', f"Form 990 Part VI line {sub} is skipped when line {parent} is No.", f"Form 990 Part VI line {sub} is skipped when line {parent} is No.")
    if not isinstance(line17_states, (list, tuple)):
        raise refuse('Form 990', '17', "Form 990 Part VI line 17 needs the list of states (empty if none).", "Form 990 Part VI line 17 needs the list of states (empty if none).")
    methods = {"own_website", "another_website", "upon_request", "other"}
    if not line18_methods or set(line18_methods) - methods:
        raise refuse('Form 990', '18', f"Form 990 Part VI line 18 needs one or more of {sorted(methods)}.", f"Form 990 Part VI line 18 needs one or more of {sorted(methods)}.")
    contact = line20_contact or {}
    for k in ("name", "address", "telephone"):
        if not str(contact.get(k, "")).strip():
            raise refuse('Form 990', '20', f"Form 990 Part VI line 20 needs the {k}.", f"Form 990 Part VI line 20 needs the {k}.")
    o = []
    for line in ("2", "3", "4", "5", "6", "7a", "7b"):
        if out[line]:
            o.append(f"Part VI line {line} (Yes): describe the circumstances")
    for line in ("8a", "8b"):
        if not out[line]:
            o.append(f"Part VI line {line} (No): describe the process or changes")
    if out.get("10b") is False:
        o.append("Part VI line 10b (No): describe the process or changes")
    for line in ("9", "12c", "15a", "15b"):
        if out.get(line):
            o.append(f"Part VI line {line} (Yes): provide the required description")
    o.append("Part VI line 11b: describe the process used to review the Form 990")
    o.append("Part VI line 19: how governing documents, conflict of interest policy and "
             "financial statements were made public")
    return {"answers": out, "part1_line3": a1, "part1_line4": b1, "schedule_o": o,
            "line17_states": list(line17_states), "line18_methods": sorted(set(line18_methods))}
