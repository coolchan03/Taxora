"""Child care and education credits on a 2025 Form 1040 filing copy: Forms 2441 and 8863, and Schedule 3 lines 2 and 3.

`form2441_dependent_care` and `form8863` figure the credits; this module checks the entries and fills the forms.
Sources: f2441--2025.pdf, f8863--2025.pdf and f1040s3--2025.pdf; the 2025 Instructions for Form 2441 (earned income, the
Credit Limit Worksheet, who can be a provider) and Form 8863 (Part III, an extra page 2 for each student), read as stored
web copies on 2027-01-01. For benefits from an employer, Part III's own printed lines give the arithmetic; the stored copy of
i2441 read on 2027-01-02 is the 2026 revision, so nothing that it alone says is relied on for 2025.

Refused rather than guessed: a student's or disabled filer's deemed income, benefits that are taxable, from the filers'
own business or carried over from 2024, 2024 expenses paid in
2025, a household employee, a person cared for who isn't a dependent on the return, more than three providers or children, a
second school for one student, and a credit that comes to nothing.
"""
import re
from decimal import Decimal

from . import form2441_dependent_care as care
from .corporate_filing import mail_problems
from .individual_schedules import FORM_8867, _no, _whole_amount, header
from .text_fit import too_wide

CARE_FACTS = ("care_was_so_the_filers_could_work", "care_was_before_age_13_or_for_a_disabled_dependent",
              "providers_were_not_the_spouse_a_parent_a_dependent_or_the_filers_child_under_19",
              "no_dependent_care_benefits_from_an_employer", "no_2024_expenses_paid_in_2025", "no_household_employee")
NO_BENEFITS = "no_dependent_care_benefits_from_an_employer"
BENEFIT_FACTS = ("box_10_leaves_out_amounts_already_in_box_1_wages", "no_2024_benefits_used_in_2025",
                 "no_benefits_from_the_filers_own_business", "employer_did_not_provide_the_care_itself")
BENEFITS = ("w2_box_10", "forfeited_or_carried_to_2026", "plan_maximum", "expenses_incurred")
NEXT_YEAR = {"2024": "2025", "2025": "2026", "2026": "2027"}
STUDENT_FACTS = ("expenses_reduced_by_scholarships_and_refunds", "not_deducted_or_used_for_another_benefit",
                 "student_not_claimed_by_anyone_else", "no_education_credit_denied_before",
                 "filers_and_students_had_tins_by_the_due_date", "form_1098t_received_or_not_required")
PROVIDER = {"name", "address", "tin", "amount"}
# The answers for Form 8863 lines 23 to 26, each with its Yes box; No is the next box. True means the American
# opportunity credit is ruled out, except for line 24.
ANSWERS = (("claimed_four_years_before", 9, "line23_aoc_claimed_4_prior_years"),
           ("half_time_in_a_degree_program", 11, "line24_half_time_degree_program"),
           ("finished_four_years_before_2025", 13, "line25_completed_first_4_years"), ("drug_felony", 15, "line26_drug_felony"))
FORMS_1098T = (("form_1098t_2025", 1), ("form_1098t_2024_box_7", 5))
STUDENT = {"student", "credit", "expenses", "school", "school_address", *(a for a, _, _ in ANSWERS), *(a for a, _ in FORMS_1098T)}
TIN = re.compile(r"\d{3}-\d{2}-\d{4}|\d{2}-\d{7}")
EIN = re.compile(r"\d{2}-\d{7}")


def _facts(given, facts, what):
    wrong = [fact for fact in facts if type(given) is not dict or given.get(fact) is not True]
    if wrong or set(given) != set(facts):
        raise _no(f"{what} needs these facts true: " + ", ".join(wrong or facts) + ".", "Otherwise prepare the form by hand.")


def _text(text, name, width, size=8):
    if type(text) is not str or not text.strip():
        raise _no(f"{name} is missing.")
    problems = mail_problems(None, {name: text}) + too_wide([(name, text, width)], size)
    if problems:
        raise _no("; ".join(problems) + ".")
    return text.strip()


def _dependent(q, number, where):
    people = q.get("dependents", [])
    if type(number) is not str or not re.fullmatch("[1-9]|10", number) or int(number) > len(people):
        raise _no(f"{where} must be the number of a dependent on the return.")
    return people[int(number) - 1]


def _ssn(text):
    digits = text.replace("-", "")
    return f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"


def _rows(given, name, keys, most="three", limit=3):
    rows = given[name]
    if type(rows) is not list or not 1 <= len(rows) <= limit or any(type(r) is not dict or not keys <= set(r) for r in rows):
        raise _no(f"{name} takes one to {most} rows with exactly: " + ", ".join(sorted(keys)) + ".")
    return rows


def _earned(q, given, income, trade):
    """{filer: earned income}, which the filers of a joint return split themselves."""
    total = income["wages"] + (trade["profit"] - trade["half"] if trade else Decimal(0))
    if "spouse" not in q:
        if "earned_income" in given:
            raise _no("child_care earned_income is only for a joint return.")
        return [total]
    split = given.get("earned_income")
    if type(split) is not dict or set(split) != {"taxpayer", "spouse"}:
        raise _no("child_care earned_income needs taxpayer and spouse on a joint return.")
    parts = [_whole_amount(split[who], f"child_care earned_income {who}") for who in ("taxpayer", "spouse")]
    if sum(parts) != total:
        raise _no(f"child_care earned_income must add up to ${total:,.2f}, the wages and business income on the return.")
    return parts


def named_for(name, year):
    """A 2025 entry name as the return file of ``year`` has it."""
    return name if year == 2025 else re.sub(r"202\d", lambda found: NEXT_YEAR[found[0]], name)


def _benefits(given, joint, earned, spent, children, year=2025):
    """Form 2441 Part III lines for benefits in box 10 of a W-2, or None without them."""
    if "benefits" not in given:
        return None
    row = given["benefits"]
    names = [named_for(name, year) for name in BENEFITS]
    if type(row) is not dict or set(row) != {*names, "facts"}:
        raise _no("child_care benefits needs exactly: " + ", ".join(sorted((*names, "facts"))) + ".")
    _facts(row["facts"], [named_for(fact, year) for fact in BENEFIT_FACTS], "child_care benefits")
    amounts = {name: _whole_amount(row[name], f"child_care benefits {name}") for name in names}
    received, returned = amounts[names[0]], amounts[names[1]]
    if not received:
        raise _no("The child_care benefits entry has nothing in W-2 box 10.", "Remove the benefits entry.")
    if returned > received:
        raise _no("The benefits forfeited or carried over are more than box 10.")
    done = care.benefits(
        received=f"{received:.2f}", carryover_used="0", forfeited_or_carried=f"{returned:.2f}",
        qualified_expenses=f"{amounts['expenses_incurred']:.2f}", earned_income=f"{earned[0]:.2f}",
        spouse_earned_income=f"{earned[-1]:.2f}", plan_maximum=f"{amounts['plan_maximum']:.2f}",
        sole_prop_partnership_amount="0", qualifying_persons=children, married_filing_jointly=joint, line30=f"{spent:.2f}",
        reviewed=True, tax_year=year)
    if done["line26"]:
        raise _no(f"${done['line26']:,.2f} of the dependent care benefits is taxable and goes on Form 1040 line 1e, which Taxora "
                  "doesn't fill.", "Check box 10 and the care costs, or prepare the return by hand.")
    if spent + done["line28"] > amounts["expenses_incurred"]:
        raise _no("The costs listed for each child must leave out what the benefits paid.",
                  "Lower them, or correct the total care costs for the year.")
    return {**done, "line12": received, "line13": 0, "line14": returned, "line16": amounts["expenses_incurred"],
            "line18": earned[0], "line19": earned[-1], "line22": 0}


def child_care(q, income, trade, agi, tax):
    """Form 2441, or None without the entry. `tax` is Form 1040 line 18."""
    if "child_care" not in q:
        return None
    given = q["child_care"]
    if type(given) is not dict or set(given) - {"earned_income", "benefits"} != {"providers", "children", "facts"}:
        raise _no("child_care needs exactly: children, facts, providers; earned_income on a joint return; and benefits with a W-2 box 10.")
    facts = given["facts"]
    if "benefits" in given and type(facts) is dict:
        if facts.get(NO_BENEFITS) is not False:
            raise _no(f"child_care has benefits, so its fact {NO_BENEFITS} must be false.")
        facts = {**facts, NO_BENEFITS: True}
    _facts(facts, CARE_FACTS, "child_care")
    paid = Decimal(0)
    for n, row in enumerate(_rows(given, "providers", PROVIDER), 1):
        where = f"child_care provider {n}"
        _text(row["name"], f"{where} name", 98)
        _text(row["address"], f"{where} address", 176)
        if type(row["tin"]) is not str or not TIN.fullmatch(row["tin"]):
            raise _no(f"{where} tin must be an SSN like 123-45-6789 or an EIN like 12-3456789.")
        paid += _whole_amount(row["amount"], f"{where} amount")
    children, seen = [], set()
    for n, row in enumerate(_rows(given, "children", {"dependent", "expenses"}), 1):
        person = _dependent(q, row["dependent"], f"child_care child {n} dependent")
        if row["dependent"] in seen:
            raise _no("child_care lists a dependent twice.")
        seen.add(row["dependent"])
        born = person["birth_date"]
        over_12 = person["disabled"] and born < "2013-01-01"
        if born <= "2012-01-01" and not person["disabled"] or not person["lived_with_you"]:
            raise _no(f"child_care child {n} must live with the filers, and be under 13 in 2025 or disabled.")
        children.append((person, over_12, _whole_amount(row["expenses"], f"child_care child {n} expenses")))
    if sum(spent for _, _, spent in children) > paid:
        raise _no("The child care expenses are more than the providers were paid.")
    earned = [max(v, Decimal(0)) for v in _earned(q, given, income, trade)]
    help_ = _benefits(given, "spouse" in q, earned, sum(spent for _, _, spent in children), len(children))
    out = {"lines": None, "credit": Decimal(0), "benefits": help_, "children": children, "earned": earned, "agi": agi}
    if help_ and not help_["line31"]:
        return out                             # line 29 or 30 is zero: Part III alone
    done = care.credit(expenses_by_person=[f"{v:.2f}" for _, _, v in children], earned_income=f"{earned[0]:.2f}",
                       spouse_earned_income=f"{earned[-1]:.2f}", married_filing_jointly="spouse" in q, agi=f"{agi:.2f}",
                       qualifying_persons=len(children), tax_liability_limit=f"{tax:.2f}", reviewed=True,
                       line31=f"{help_['line31']:.2f}" if help_ else None)
    if not done["line11"] and not help_:
        raise _no("No credit is due for the child care.", "Remove the child_care entry.")
    return {**out, "lines": done, "credit": done["line11"]}


def care_values(q, done):
    """Form 2441 print values."""
    lines, (name, ssn) = done["lines"], header(q)
    out = {(1, "w1"): name, (1, "w2"): ssn}
    for n, row in enumerate(q["child_care"]["providers"]):
        first = 3 + 4 * n
        out.update({(1, f"w{first}"): row["name"].strip(), (1, f"w{first + 1}"): row["address"].strip(),
                    (1, f"w{first + 2}"): row["tin"], (1, f"w{first + 3}"): f"{Decimal(row['amount']):.2f}", (1, f"cb{5 + 2 * n}"): "X"})
    if done["benefits"]:
        part3 = done["benefits"]
        last = 29 if part3["no_credit"] else 31
        out.update({(2, str(n)): f"{Decimal(part3[f'line{n}']):.2f}" for n in range(12, last + 1)})
        out[2, "cb1"] = "X"                    # line 22: nothing from the filers' own business
    if lines is None:
        return out
    for n, (person, over_12, spent) in enumerate(done["children"]):
        first = 15 + 4 * n
        out.update({(1, f"w{first}"): person["first"].strip(), (1, f"w{first + 1}"): person["last"].strip(),
                    (1, f"w{first + 2}"): _ssn(person["ssn"]), (1, f"w{first + 3}"): f"{spent:.2f}"})
        if over_12:
            out[1, f"cb{11 + n}"] = "X"
    amounts = {"3": lines["line3"], "4": done["earned"][0], "5": done["earned"][-1], "6": lines["line6"], "7": done["agi"],
               "9a": lines["line9a"], "9b": 0, "9c": lines["line9c"], "10": lines["line10"], "11": lines["line11"]}
    out.update({(1, line): f"{Decimal(value):.2f}" for line, value in amounts.items()})
    out[1, "8"] = f"{lines['line8']:.2f}".split(".")[1]  # the form prints the decimal point
    return out


def _student(q, number, where):
    """(printed name, SSN) of a filer or a dependent."""
    if number in ("taxpayer", "spouse") and number in q:
        person = q[number]
    else:
        person = _dependent(q, number, f"{where} student")
    return f"{person['first'].strip()} {person['last'].strip()}", _ssn(person["ssn"])


def education(q):
    """The `education` argument of `form1040_from_data`, or None without the entry."""
    if "education" not in q:
        return None
    given = q["education"]
    if type(given) is not dict or set(given) != {"students", "refundable_part_not_allowed", "form_8867", "facts"}:
        raise _no("education needs exactly: facts, form_8867, refundable_part_not_allowed, students.")
    _facts(given["facts"], STUDENT_FACTS, "education")
    if type(given["refundable_part_not_allowed"]) is not bool:
        raise _no("education refundable_part_not_allowed must be true or false.")
    if given["form_8867"] not in FORM_8867:
        raise _no("education form_8867 must be 'not a paid preparer' or 'prepared by hand'.",
                  "A paid preparer attaches Form 8867 for the American opportunity credit; Taxora does not print it here.")
    for other in ("claims", "earned_income_credit"):
        if q.get(other, {}).get("form_8867", given["form_8867"]) != given["form_8867"]:
            raise _no(f"education and {other} give different answers for form_8867.")
    out, seen = [], set()
    for n, row in enumerate(_rows(given, "students", STUDENT, "six", 6), 1):
        where = f"education student {n}"
        if set(row) - STUDENT - {"school_ein"}:
            raise _no(f"{where} takes only: " + ", ".join(sorted(STUDENT | {"school_ein"})) + ".")
        name, _ = _student(q, row["student"], where)
        if row["student"] in seen:
            raise _no("education lists a student twice.")
        seen.add(row["student"])
        if row["credit"] not in ("aoc", "llc"):
            raise _no(f"{where} credit must be aoc or llc.")
        _text(name, f"{where} name", 256)
        _text(row["school"], f"{where} school", 271)
        _text(row["school_address"], f"{where} school_address", 271)
        answers = [name for name, _, _ in ANSWERS] + [name for name, _ in FORMS_1098T]
        if any(type(row[name]) is not bool for name in answers):
            raise _no(f"{where}: answer true or false for " + ", ".join(answers) + ".")
        ein = row.get("school_ein", "")
        needed = row["credit"] == "aoc" or any(row[name] for name, _ in FORMS_1098T)
        if (ein or needed) and (type(ein) is not str or not EIN.fullmatch(ein)):
            raise _no(f"{where} school_ein must be like 12-3456789. The American opportunity credit, or a Form 1098-T, needs it.")
        spent = _whole_amount(row["expenses"], f"{where} expenses")
        entry = {"credit": row["credit"], "expenses": f"{spent:.2f}"}
        if row["credit"] == "aoc":
            if _stopped(row):
                raise _no(f"{where}: lines 23 to 26 rule out the American opportunity credit.", "Use llc if the costs qualify for it.")
            entry["answers"] = {line: row[name] for name, _, line in ANSWERS}
        out.append(entry)
    return {"students": out, "no_refundable_aoc": given["refundable_part_not_allowed"]}


def _stopped(row):
    """Where lines 23 to 26 send the student to line 31: the line's place, or None."""
    return next((n for n, (name, _, _) in enumerate(ANSWERS) if row[name] is (name != "half_time_in_a_degree_program")), None)


def education_values(q, done):
    """One Form 8863 for each student; after the first, only page 2 is filled (`individual_filing` leaves out page 1)."""
    name, ssn = header(q)
    top = dict(zip(("w1", "w2", "w3", "w4"), (name, *ssn.split("-"))))
    if not Decimal(done["line_candidates"]["1040.29"]) and not Decimal(done["line_candidates"]["schedule3.3"]):
        raise _no("No education credit is due.", "Remove the education entry.")
    lines, skipped = done["lines"], set(done["skipped_lines"])
    if not Decimal(lines["1"]):
        skipped |= {str(n) for n in range(2, 9)}
    first = {(1, line): text for line, text in lines.items() if line not in skipped | {"6", "17"}}
    for line, boxes in (("6", ("w5", "w6")), ("17", ("w7", "w8"))):
        if line not in skipped:
            first.update(zip(((1, box) for box in boxes), lines[line].split(".")))
    if q["education"]["refundable_part_not_allowed"]:
        first[1, "cb1"] = "X"
    out = []
    for row, figured in zip(q["education"]["students"], done["students"]):
        student, number = _student(q, row["student"], "education")
        sheet = {(page, box): text for page in (1, 2) for box, text in top.items()}
        sheet.update({(2, "w5"): student, **dict(zip(((2, "w6"), (2, "w7"), (2, "w8")), number.split("-"))),
                      (2, "w9"): row["school"].strip(), (2, "w11"): row["school_address"].strip()})
        sheet.update({(2, f"w{13 + n}"): digit for n, digit in enumerate(row.get("school_ein", "").replace("-", ""))})
        stop = _stopped(row)
        asked = [*FORMS_1098T, *((name, box) for name, box, _ in ANSWERS[:None if stop is None else stop + 1])]
        sheet.update({(2, f"cb{box + (not row[name])}"): "X" for name, box in asked})
        sheet.update({(2, line): text for line, text in figured.items()})
        out.append(sheet if out else {**sheet, **first})
    return out
