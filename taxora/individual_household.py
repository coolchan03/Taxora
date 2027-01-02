"""Household employees on a 2025 Form 1040 filing copy: Schedule H, and Schedule 2 line 9.

`schedule_h_1040` figures the lines. Sources: f1040sh--2025.pdf and i1040sh--2025.pdf, both pinned there; the instructions were
also read as a stored web copy on 2027-01-01.

Printed: Part I, and Part II Section A for one state. Refused rather than guessed: a credit reduction state (California and the
U.S. Virgin Islands for 2025), contributions to more than one state or paid late, state wages that differ from the federal ones,
and an employee paid more than the social security wage base.
"""
import re
from decimal import Decimal

from .individual_schedules import _no, _whole_amount
from .schedule_h_1040 import CREDIT_REDUCTION_RATES, STATE_CODES, schedule_h

FACTS = ("only_cash_wages_that_count_are_entered", "no_employee_was_paid_over_176100", "wages_are_on_forms_w2")
STATE_FACTS = ("paid_to_one_state_only", "paid_by_april_15_2026", "all_federal_unemployment_wages_were_taxed_by_the_state")
ASKED = {"employer", "ein", "paid_one_employee_2800", "paid_1000_in_a_quarter", "income_tax_withheld", "facts"}
UNEMPLOYMENT = {"state", "contributions", "federal_unemployment_wages", "facts"}


def _facts(given, facts, what):
    wrong = [fact for fact in facts if type(given) is not dict or given.get(fact) is not True]
    if wrong or set(given) != set(facts):
        raise _no(f"{what} needs these facts true: " + ", ".join(wrong or facts) + ".", "Otherwise prepare Schedule H by hand.")


def figure(q):
    """The `schedule_h` result, or None without the entry."""
    given = q.get("household")
    if (given is not None) != q["confirm"]["household_employment"]:
        raise _no("confirm household_employment must be true exactly when household is given.")
    if given is None:
        return None
    for name in ("paid_one_employee_2800", "paid_1000_in_a_quarter"):
        if type(given) is dict and type(given.get(name)) is not bool:
            raise _no(f"household {name} must be true or false.")
    wanted = ASKED if type(given) is not dict else ASKED | ({"wages"} if given["paid_one_employee_2800"] else set()) \
        | ({"unemployment"} if given["paid_1000_in_a_quarter"] else set())
    if type(given) is not dict or set(given) != wanted:
        raise _no("household needs exactly: " + ", ".join(sorted(wanted)) + ".")
    _facts(given["facts"], FACTS, "household")
    if given["employer"] not in ("taxpayer", "spouse") or given["employer"] not in q:
        raise _no("household employer must be taxpayer, or spouse on a joint return.")
    if type(given["ein"]) is not str or not re.fullmatch(r"\d{2}-\d{7}", given["ein"]):
        raise _no("household ein must be like 12-3456789.", "A household employer needs an EIN. An SSN can't be used instead.")
    withheld = _whole_amount(given["income_tax_withheld"], "household income_tax_withheld")
    social, quarter = given["paid_one_employee_2800"], given["paid_1000_in_a_quarter"]
    if not social and not withheld and not quarter:
        raise _no("Schedule H isn't needed for these wages.", "Remove the household entry.")
    answers = {"line_a": social, "line7": f"{withheld:.2f}", "line27_required_1040": True, "reviewed": True}
    if social:
        wages = _whole_amount(given["wages"], "household wages")
        if wages < 2800:
            raise _no("household wages must be at least $2,800 when one employee was paid that much.")
        answers.update(line1=f"{wages:.2f}", line3=f"{wages:.2f}")
    else:
        answers["line_b"] = withheld > 0
        if not withheld:
            answers["line_c"] = quarter
    if social or withheld:
        answers["line9"] = quarter
    if quarter:
        state = given["unemployment"]
        if type(state) is not dict or set(state) != UNEMPLOYMENT:
            raise _no("household unemployment needs exactly: " + ", ".join(sorted(UNEMPLOYMENT)) + ".")
        _facts(state["facts"], STATE_FACTS, "household unemployment")
        if state["state"] not in STATE_CODES:
            raise _no("household unemployment state must be two capital letters, such as TX.")
        if CREDIT_REDUCTION_RATES[state["state"]]:
            raise _no(f"{state['state']} is a credit reduction state for 2025, which needs Section B of Schedule H.",
                      "Prepare Schedule H by hand.")
        paid = _whole_amount(state["contributions"], "household unemployment contributions")
        federal = _whole_amount(state["federal_unemployment_wages"], "household federal_unemployment_wages")
        if not federal:
            raise _no("household federal_unemployment_wages must be more than zero.")
        answers.update(line10=True, line11=True, line12=True, line13=state["state"], line14=f"{paid:.2f}" if paid else "0% rate",
                       line15=f"{federal:.2f}")
    return schedule_h(**answers)


def tax(done):
    """{Schedule 2 line: amount} for line 9, {} without tax."""
    return {"9": done["line26"]} if done and Decimal(done["line26"]) else {}


def print_values(q, done):
    """Schedule H print values. Part IV is only for a schedule filed by itself."""
    given, lines = q["household"], done["lines"]
    person, digits = q[given["employer"]], q[given["employer"]]["ssn"].replace("-", "")
    out = {(1, "w1"): f"{person['first'].strip()} {person['last'].strip()}", (1, "w2"): f"{digits[:3]}-{digits[3:5]}-{digits[5:]}",
           (1, "w3"): given["ein"].replace("-", ""), (1, "cb1" if done["line_a"] else "cb2"): "X"}
    if done["line_b"] is not None:
        out[1, "cb3" if done["line_b"] else "cb4"] = "X"
    if done["line_c"]:
        out[1, "cb6"] = "X"
    else:
        shown = range(1, 9) if done["line_a"] else (7, 8)
        out.update({(1, str(n)): lines[str(n)] for n in shown})
        out[1, "cb8" if given["paid_1000_in_a_quarter"] else "cb7"] = "X"
    if not given["paid_1000_in_a_quarter"]:
        return out
    out.update({(2, box): "X" for box in ("cb1", "cb3", "cb5", "cb8")})  # lines 10 to 12 and 27, all Yes
    out.update({(2, "w1"): lines["13"], (2, "14"): lines["14"] if Decimal(lines["14"]) else "0% rate",
                **{(2, n): lines[n] for n in ("15", "16", "25", "26")}})
    return out
