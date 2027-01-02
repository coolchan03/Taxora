"""Child and dependent care on a 2026 Form 1040 filing copy: Form 2441, and Schedule 3 line 2.

Sources: f2441--2026.pdf and i2441--2026.pdf, both pinned. The arithmetic is `form2441_dependent_care`; this module checks the
entry and places it on the pages. A separate return is refused, and so are employer benefits that are taxable.
"""
from datetime import date
from decimal import Decimal

from . import form2441_dependent_care as care
from .individual_filing_credits import NO_BENEFITS, TIN, _benefits, _dependent, _earned, _facts, _rows, _ssn, _text
from .individual_schedules import _no, _whole_amount
from .pdf_fill import Rows
from .text_fit import width

FACTS = ("care_was_so_the_filers_could_work", "care_was_before_age_13_or_for_a_disabled_dependent",
         "providers_were_not_the_spouse_a_parent_a_dependent_or_the_filers_child_under_19",
         "no_dependent_care_benefits_from_an_employer", "no_2025_expenses_paid_in_2026", "no_household_employee")
PROVIDER = {"name", "street", "city", "state", "zip", "tin", "amount"}              # and apt, when there is one
BOX = 105                                                   # a provider's column is 114 points wide, and its print is bold
TURNED_13 = date(2013, 1, 1)                                # born by then: 13 or older on January 1, 2026


def figure(q, wages, business, agi, tax):
    """{lines, children, earned, agi} or None without the entry. ``tax`` is Form 1040 line 18."""
    if "child_care" not in q:
        return None
    given = q["child_care"]
    if q["filing_status"] == "mfs":
        raise _no("The child care credit is not figured on a separate return.", "Remove child_care.")
    if type(given) is not dict or set(given) - {"earned_income", "benefits"} != {"providers", "children", "facts"}:
        raise _no("child_care needs exactly: children, facts, providers; earned_income on a joint return; and benefits with a W-2 box 10.")
    facts = given["facts"]
    if "benefits" in given and type(facts) is dict:
        if facts.get(NO_BENEFITS) is not False:
            raise _no(f"child_care has benefits, so its fact {NO_BENEFITS} must be false.")
        facts = {**facts, NO_BENEFITS: True}
    _facts(facts, FACTS, "child_care")
    paid = Decimal(0)
    for n, row in enumerate(_rows(given, "providers", PROVIDER), 1):
        where = f"child_care provider {n}"
        _two_lines(row["name"], f"{where} name")
        if set(row) - PROVIDER - {"apt"}:
            raise _no(f"{where} takes only: " + ", ".join(sorted(PROVIDER | {"apt"})) + ".")
        for part in ("street", "city", "state", "zip", *(("apt",) if "apt" in row else ())):
            _text(row[part], f"{where} {part}", BOX, 9)
        if type(row["tin"]) is not str or not TIN.fullmatch(row["tin"]):
            raise _no(f"{where} tin must be an SSN like 123-45-6789 or an EIN like 12-3456789.")
        paid += _whole_amount(row["amount"], f"{where} amount")
    children, seen = [], set()
    for n, row in enumerate(_rows(given, "children", {"dependent", "expenses"}), 1):
        person = _dependent(q, row["dependent"], f"child_care child {n} dependent")
        if row["dependent"] in seen:
            raise _no("child_care lists a dependent twice.")
        seen.add(row["dependent"])
        born = date.fromisoformat(person["birth_date"])
        if born <= TURNED_13 and not person["disabled"] or not person["lived_with_you_over_half_year"]:
            raise _no(f"child_care child {n} must live with the filers, and be under 13 in 2026 or disabled.")
        # Line 2, column (c): over age 12 and disabled.
        children.append((person, person["disabled"] and born < date(2014, 1, 1),
                         _whole_amount(row["expenses"], f"child_care child {n} expenses")))
    if sum(spent for *_, spent in children) > paid:
        raise _no("The child care expenses are more than the providers were paid.")
    earned = [max(v, Decimal(0)) for v in _earned(q, given, {"wages": wages}, {"profit": business, "half": 0})]
    help_ = _benefits(given, "spouse" in q, earned, sum(spent for *_, spent in children), len(children), 2026)
    out = {"lines": None, "benefits": help_, "children": children, "earned": earned, "agi": agi}
    if help_ and not help_["line31"]:
        return out                                          # line 29 or 30 is zero: Part III alone
    lines = care.credit(expenses_by_person=[f"{v:.2f}" for *_, v in children], earned_income=f"{earned[0]:.2f}",
                        spouse_earned_income=f"{earned[-1]:.2f}", married_filing_jointly="spouse" in q, agi=f"{agi:.2f}",
                        qualifying_persons=len(children), tax_liability_limit=f"{tax:.2f}", reviewed=True, tax_year=2026,
                        line31=f"{help_['line31']:.2f}" if help_ else None)
    if not lines["line11"] and not help_:
        raise _no("No credit is due for the child care.", "Remove the child_care entry.")
    return {**out, "lines": lines}


def _two_lines(text, name):
    """The provider's name on one line of its box, or split between words onto two."""
    if type(text) is str and width(text.strip(), 9) > BOX - 3:
        words = text.split()
        for cut in range(len(words) - 1, 0, -1):
            first, second = " ".join(words[:cut]), " ".join(words[cut:])
            if width(first, 9) <= BOX - 3:
                return Rows(f"{_text(first, name, BOX, 9)}\n{_text(second, name, BOX, 9)}")
    return _text(text, name, BOX, 9)


def _address(row):
    """The box's six printed rows: street (two rows), apartment, city, state and ZIP code."""
    return Rows("\n".join([row["street"].strip(), "", row.get("apt", "").strip(), *(row[k].strip() for k in ("city", "state", "zip"))]))


def print_values(q, done):
    """{(page, 2026 map key): text} for Form 2441."""
    out = {}
    for n, row in enumerate(q["child_care"]["providers"], 1):
        out.update({(1, f"1a.{n}"): _two_lines(row["name"], "name"),
                    (1, f"1b.{n}"): _address(row), (1, f"1c.{n}"): row["tin"],
                    (1, f"1d.{n}.no"): "X", (1, f"1e.{n}"): f"{Decimal(str(row['amount'])):.2f}"})
    if done["benefits"]:
        part3 = done["benefits"]
        out.update({(2, str(n)): f"{Decimal(part3[f'line{n}']):.2f}" for n in range(12, (29 if part3["no_credit"] else 31) + 1)})
        out[2, "22.no"] = "X"                               # nothing from the filers' own business
    if not done["lines"]:
        return out
    for n, (person, over_12, spent) in enumerate(done["children"], 1):
        out.update({(1, f"2.{n}.first"): person["first"].strip(), (1, f"2.{n}.last"): person["last"].strip(),
                    (1, f"2.{n}.ssn"): _ssn(person["ssn"]), (1, f"2.{n}.amount"): f"{spent:.2f}"})
        if over_12:
            out[1, f"2.{n}.disabled"] = "X"
    lines = done["lines"]
    amounts = {"3": lines["line3"], "4": done["earned"][0], "5": done["earned"][-1], "6": lines["line6"], "7": done["agi"],
               "9a": lines["line9a"], "9b": 0, "9c": lines["line9c"], "10": lines["line10"], "11": lines["line11"]}
    out.update({(1, line): f"{Decimal(value):.2f}" for line, value in amounts.items()})
    out[1, "8"] = f"{lines['line8']:.2f}".split(".")[1]      # the form prints the decimal point
    return out
