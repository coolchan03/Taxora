"""Schedule J (Form 990), Parts I, II and III: questions, compensation rows, the Part VII tie.

Sources (pinned, data/irs-990-schedules-pdf-sha256.json): f990sj--2024.pdf and i990sj--2024.pdf
(both Rev. December 2024). That revision governs tax year 2025: it answers to Form 990 Part IV line 23,
the line on the 2025 Form 990 (f990--2025.pdf, SHA-256 0b715d27...); the unsuffixed f990sj.pdf now
posted is Rev. December 2026, which answers to line 24 and is not used (checked 2026-12-22).
- Row (i) is compensation from the organization, row (ii) from related organizations.
- Column (E) is the total of columns (B)(i)-(D); column (F) is the part of column (B) reported as
  deferred on a prior Form 990.
- The sum of columns (B)(i)-(iii) equals the Form 990 Part VII, Section A, columns (D) and (E)
  amounts; related compensation left out of column (E) under the $10,000-per-related-organization
  exception is still included here.

Refused (DiagnosticError): a tie mismatch, column (F) above column (B), negative entries. Not
built: who must be listed, the judgment behind each Part I answer (answers are reviewed inputs),
printing.

Part I: lines 1b and 2 are asked when a line 1a box is checked; lines 5-9 only for section
501(c)(3), (c)(4) and (c)(29) organizations; line 9 only when line 8 is Yes. Part III explanations
are required for line 1a, a "No" on line 1b, and each "Yes" on lines 4a-4c, 5a-7 and 8.
"""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedule J (Form 990)"
ZERO = Decimal("0.00")
COLUMNS = ("B(i)", "B(ii)", "B(iii)", "C", "D", "F")


def _amount(value, column):
    try:
        v = money(str(value))
    except ValueError:
        raise refuse(FORM, f"II column {column}", "Entry is not a dollar amount.", "Enter the amount or 0.")
    if v < ZERO:
        raise refuse(FORM, f"II column {column}", "Entry cannot be negative.", "Correct the amount.")
    return v


def _row(entries, column_label):
    if set(entries) != set(COLUMNS):
        raise refuse(FORM, f"II row {column_label}", f"Each row needs exactly {', '.join(COLUMNS)}.",
                     "Enter -0- where there is no compensation.")
    r = {k: _amount(entries[k], k) for k in COLUMNS}
    r["B"] = r["B(i)"] + r["B(ii)"] + r["B(iii)"]
    r["E"] = r["B"] + r["C"] + r["D"]
    if r["F"] > r["B"]:
        raise refuse(FORM, f"II row {column_label} column F", "Column (F) is more than column (B).",
                     "Column (F) only repeats column (B) amounts reported earlier.")
    return r


def part2(persons, *, reviewed):
    """persons: list of {"name", "i", "ii", "part7_d", "part7_e", "related_excluded_from_e"}."""
    if reviewed is not True:
        raise refuse(FORM, "II", "Inputs are not reviewed.", "Review the payroll records and set reviewed.")
    if not persons:
        raise refuse(FORM, "II", "No individual was entered.", "Enter the listed individuals.")
    out, totals = [], {k: ZERO for k in ("B(i)", "B(ii)", "B(iii)", "B", "C", "D", "E", "F")}
    for p in persons:
        name = str(p.get("name") or "").strip()
        if not name:
            raise refuse(FORM, "II column A", "Name is blank.", "Enter the name and title.")
        org, rel = _row(p["i"], "(i)"), _row(p["ii"], "(ii)")
        d = _amount(p.get("part7_d"), "B (Part VII column D)")
        e = _amount(p.get("part7_e"), "B (Part VII column E)")
        excluded = _amount(p.get("related_excluded_from_e", "0"), "B (excluded from Part VII)")
        if org["B"] != d:
            raise refuse(FORM, "II row (i) column B", f"{name}: columns (B) total {org['B']} but Part VII "
                         f"column (D) is {d}.", "Make the breakdown agree with Part VII.")
        if rel["B"] != e + excluded:
            raise refuse(FORM, "II row (ii) column B", f"{name}: columns (B) total {rel['B']} but Part VII "
                         f"column (E) plus excluded amounts is {e + excluded}.",
                         "Make the breakdown agree with Part VII.")
        for r in (org, rel):
            for k in totals:
                totals[k] += r[k]
        out.append({"name": name, "i": org, "ii": rel})
    return {"persons": out, "totals": totals, "revision": "Rev. December 2024"}


BENEFITS = ("first_class_or_charter_travel", "travel_for_companions", "tax_indemnification_or_gross_up",
            "discretionary_spending_account", "housing_allowance_or_residence",
            "business_use_of_personal_residence", "club_dues_or_initiation_fees", "personal_services")
METHODS = ("compensation_committee", "independent_consultant", "form_990_of_others",
           "written_employment_contract", "compensation_survey_or_study", "board_or_committee_approval")
LINES_4 = ("4a", "4b", "4c")
LINES_5_TO_8 = ("5a", "5b", "6a", "6b", "7", "8")


def _yes_no(answers, line):
    if type(answers.get(line)) is not bool:
        raise refuse(FORM, f"I line {line}", "Answer Yes or No.", f"Set line {line} to true or false.")
    return answers[line]


def part1_and_3(answers, *, explanations=(), section_501c3_c4_c29, reviewed):
    """answers: {"1a": [benefit keys], "1b", "2": bool, "3": [method keys], "4a".."9": bool}.
    explanations: [{"line": "4a", "text": "..."}] for Part III."""
    if reviewed is not True:
        raise refuse(FORM, "I", "Inputs are not reviewed.", "Review the answers and set reviewed.")
    if type(section_501c3_c4_c29) is not bool:
        raise refuse(FORM, "I line 5", "State whether the organization is 501(c)(3), (c)(4) or (c)(29).",
                     "Set section_501c3_c4_c29.")
    for key, line, allowed in (("1a", "1a", BENEFITS), ("3", "3", METHODS)):
        chosen = answers.get(key)
        if not isinstance(chosen, (list, tuple)) or any(c not in allowed for c in chosen) \
                or len(set(chosen)) != len(chosen):
            raise refuse(FORM, f"I line {line}", "List the checked boxes (an empty list if none).",
                         f"Use only: {', '.join(allowed)}.")
    out = {"1a": tuple(answers["1a"]), "3": tuple(answers["3"])}
    asked = []
    if out["1a"]:
        asked += ["1b", "2"]
    asked += list(LINES_4)
    if section_501c3_c4_c29:
        asked += list(LINES_5_TO_8)
        if answers.get("8") is True:
            asked.append("9")
    for line in asked:
        out[line] = _yes_no(answers, line)
    extra = sorted(set(answers) - set(out))
    if extra:
        raise refuse(FORM, f"I line {extra[0]}", "This line is not answered for these facts.",
                     "Remove the answer or correct the lines it depends on.")
    part3 = []
    for e in explanations:
        line, text = str(e.get("line") or "").strip(), str(e.get("text") or "").strip()
        if not line or not text:
            raise refuse(FORM, "III", "Each explanation needs a line number and text.", "Complete the entry.")
        part3.append({"line": line, "text": text})
    needed = (["1a"] if out["1a"] else []) + (["1b"] if out.get("1b") is False else [])
    needed += [ln for ln in LINES_4 + LINES_5_TO_8 if out.get(ln) is True]
    missing = [ln for ln in needed if ln not in {e["line"] for e in part3}]
    if missing:
        raise refuse(FORM, f"III line {missing[0]}", "Part III needs an explanation for this answer.",
                     f"Add an explanation for line {missing[0]}.")
    return {"part1": out, "part3": part3, "revision": "Rev. December 2024"}
