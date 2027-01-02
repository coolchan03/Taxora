"""Who makes the filer head of household on a 2025 Form 1040 filing copy, and children the other parent claims.

Sources: Publication 501 (2025), Head of household and Table 4, and f1040--2025.pdf, read as stored web copies on 2027-01-01.

`released_children` are the filer's own children who lived with the filer but whom the other parent claims with a signed
Form 8332. They give head of household and the earned income credit, not the child tax credit, so they are never dependents
here. `home_person` names the listed parent or relative who gives head of household when no qualifying child does.

Refused rather than guessed: a married child who isn't a dependent, a multiple support agreement, and a parent or relative
who is not a dependent on the return.
"""
from .corporate_filing import mail_problems
from .individual_filing_credits import _dependent
from .individual_schedules import _age, _no
from .text_fit import ssn_problems, too_wide

RELATIONSHIPS = {"child", "son", "daughter", "stepchild", "stepson", "stepdaughter"}
TRUE = ("unmarried", "lived_with_you_in_us_over_half_of_2025", "form_8332_signed_for_2025")
ANSWERS = ("student", "disabled", "ssn_valid_for_work")
TEXT = ("first", "last", "relationship")
RELEASED = {*TRUE, *ANSWERS, *TEXT, "ssn", "birth_date", "months_lived_with_you"}
PARENTS = {"mother", "father", "parent"}
FACTS = {"parent": ("filers_own_parent", "paid_over_half_of_the_parents_main_home_all_year", "not_claimed_under_a_multiple_support_agreement"),
         "relative": ("related_by_blood_marriage_or_adoption_closely_enough", "not_claimed_under_a_multiple_support_agreement")}
NAME_WIDTH = 210  # points, the child's name below the head of household box


def check(q):
    """Refuse released children or a head of household answer that does not fit. Runs after the dependents are checked."""
    given = released(q)
    head = q["filing_status"] == "hoh"
    if "home_person" in q:
        if not head:
            raise _no("home_person is only for a head of household.", "Remove home_person, or correct the filing status.")
        _home_person(q)
    elif head and not given and not _child_at_home(q):
        raise _no("Head of household needs a qualifying child who lived with the filer, a parent, or another close relative.",
                  "List the child, give released_children for a child the other parent claims, or home_person for a parent or relative.")


def _child_at_home(q):
    return any(p["qualifying_child"] and p["lived_with_you"] for p in q.get("dependents", []))


def facts(year):
    return tuple(name.replace("2025", str(year)) for name in TRUE)


def released(q, year=2025):
    """The released children, checked for the year."""
    if "released_children" not in q:
        return []
    rows = q["released_children"]
    if type(rows) is not list or not 1 <= len(rows) <= 3:
        raise _no("released_children must list one to three children the other parent claims.", "Remove it when there are none.")
    problems = []
    for n, row in enumerate(rows, 1):
        where = f"released child {n}"
        if type(row) is not dict or set(row) != (RELEASED - set(TRUE)) | set(facts(year)):
            raise _no(f"{where} needs exactly: " + ", ".join(sorted((RELEASED - set(TRUE)) | set(facts(year)))) + ".")
        if any(type(row[name]) is not bool for name in ANSWERS):
            raise _no(f"{where}: answer true or false for " + ", ".join(ANSWERS) + ".")
        wrong = [name for name in facts(year) if row[name] is not True]
        if wrong:
            raise _no(f"{where} needs these true: " + ", ".join(wrong) + ".", "Otherwise remove the child from this list.")
        text = {key: row[key] for key in TEXT}
        missing = [key for key, value in text.items() if not isinstance(value, str) or not value.strip()]
        if missing:
            raise _no(f"{where} is missing: " + ", ".join(missing) + ".")
        if " ".join(row["relationship"].lower().split()) not in RELATIONSHIPS:
            raise _no(f"{where}: the relationship must be one of " + ", ".join(sorted(RELATIONSHIPS)) + ".",
                      "Form 8332 is only for the filer's own child.")
        months = row["months_lived_with_you"]
        if type(months) is not int or not 7 <= months <= 12:
            raise _no(f"{where}: months_lived_with_you must be 7 to 12.", f"Enter 7 for just over half the year, 12 for a child born in {year}.")
        age = _age(row["birth_date"], year)
        if age >= 19 and not (row["student"] and age < 24) and not row["disabled"]:
            raise _no(f"{where} must be under 19, a full-time student under 24, or permanently and totally disabled.")
        problems += [f"{where} {p}" for p in mail_problems(None, text)]
        problems += too_wide([(f"{where} name", name(row), NAME_WIDTH)], 8)
    people = {**{who: q[who] for who in ("taxpayer", "spouse") if who in q},
              **{f"dependent {n}": p for n, p in enumerate(q.get("dependents", []), 1)},
              **{f"released child {n}": p for n, p in enumerate(rows, 1)}}
    problems += ssn_problems({who: p.get("ssn") for who, p in people.items()})
    if problems:
        raise _no("; ".join(problems) + ".")
    return rows


def _home_person(q):
    given = q["home_person"]
    if type(given) is not dict or set(given) != {"kind", "dependent", "facts"}:
        raise _no("home_person needs exactly: dependent, facts, kind.")
    kind = given["kind"]
    if kind not in FACTS:
        raise _no("home_person kind must be parent or relative.")
    person = _dependent(q, given["dependent"], "home_person dependent")
    facts = given["facts"]
    wrong = [fact for fact in FACTS[kind] if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS[kind]):
        raise _no("home_person needs these facts true: " + ", ".join(wrong or FACTS[kind]) + ".",
                  "Otherwise this person doesn't make the filer head of household.")
    if person["qualifying_child"]:
        raise _no("home_person is for a parent or relative, not a qualifying child.",
                  "Remove home_person when a qualifying child lived with the filer.")
    if kind == "parent" and person["relationship"].strip().lower() not in PARENTS:
        raise _no("home_person kind parent needs the filer's mother or father.", "For anyone else who lived with the filer, use relative.")
    if kind == "relative" and not person["lived_with_you"]:
        raise _no("A relative other than a parent must have lived with the filer more than half of 2025.")


def name(person):
    return f"{person['first'].strip()} {person['last'].strip()}"


def children(q):
    return q.get("released_children", [])


def with_months(q, months):
    """[(child or dependent, months lived with the filer)] for the earned income credit, which counts released children too."""
    return [*zip(q.get("dependents", []), months),
            *(({**row, "lived_with_you": True, "lived_in_us": True, "qualifying_child": True}, row["months_lived_with_you"])
              for row in children(q))]


def header_values(q):
    """The child's name below the filing status boxes, when no dependent on the return gives head of household."""
    if q["filing_status"] != "hoh" or "home_person" in q or _child_at_home(q) or not children(q):
        return {}
    return {(1, "w29"): name(children(q)[0])}
