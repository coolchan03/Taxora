"""Schedule 1-A on a 2026 Form 1040 filing copy: tips, overtime, car loan interest and the senior deduction.

Source: f1040s1a--2026.pdf, pinned. `individual_deductions` figures the lines; this module checks the entries and places them on
the pages. The 2026 instructions for Form 1040 are not posted, so the facts asked are the ones the 2025 deductions need.

Refused rather than guessed: tips or overtime on a Form 1099 or from a business, Form 4137, and a vehicle whose interest is
partly deducted on another schedule.
"""
import re
from decimal import Decimal

from .individual_deductions import _schedule_1a_2026
from .individual_filing_1a import CAR_FACTS, _entry, _positive, _vin_ok
from .individual_filing_credits import _text
from .individual_schedules import _no

ENTRIES = {"tips": "15", "overtime": "27", "car_loans": "36"}              # and the line with each deduction
TIP_FACTS = ("ssn_valid_for_work", "listed_occupation_and_voluntary_cash_or_charged_tips", "amounts_are_in_w2_box_12_code_tp",
             "no_form_4137")
OVERTIME_FACTS = ("ssn_valid_for_work", "only_the_premium_the_fair_labor_standards_act_requires", "amounts_are_in_w2_box_12_code_tt")
EMPLOYERS = 5                                                              # the rows on lines 4 and 16
NAME_WIDTH = 218                                                           # points, in column (i) of line 4


def _employers(q, name, facts):
    rows = _entry(q, name, "employers", facts)
    if type(rows) is not list or not 1 <= len(rows) <= EMPLOYERS or any(
            type(r) is not dict or set(r) != {"name", "ein", "amount"} for r in rows):
        raise _no(f"{name} takes one to five employers with exactly: amount, ein, name.", "Prepare Schedule 1-A by hand for more.")
    out, seen = [], set()
    for n, row in enumerate(rows, 1):
        where = f"{name} employer {n}"
        employer = _text(row["name"], f"{where} name", NAME_WIDTH)
        if " ".join(employer.split()).casefold() in seen:
            raise _no(f"{name} lists an employer twice.",
                      "Add up the amounts from one employer. If both spouses worked there, put each one's name after the employer's.")
        seen.add(" ".join(employer.split()).casefold())
        if type(row["ein"]) is not str or not re.fullmatch(r"\d\d-\d{7}", row["ein"]):
            raise _no(f"{where} ein must look like 12-3456789.", "Copy it from box b of the W-2.")
        out.append((employer, row["ein"], _positive(row["amount"], f"{where} amount")))
    return out


def _vehicles(q):
    rows = _entry(q, "car_loans", "vehicles", CAR_FACTS)
    if type(rows) is not list or not 1 <= len(rows) <= 2 or any(type(r) is not dict or set(r) != {"vin", "interest"} for r in rows):
        raise _no("car_loans takes one or two vehicles with exactly: interest, vin.")
    for n, row in enumerate(rows, 1):
        if not _vin_ok(row["vin"]):
            raise _no(f"car_loans vehicle {n} vin is not a valid 17-character number.", "Copy it again from the vehicle or its title.")
    if len({row["vin"] for row in rows}) < len(rows):
        raise _no("car_loans lists a vehicle twice.")
    return [(row["vin"], _positive(row["interest"], f"car_loans vehicle {n} interest")) for n, row in enumerate(rows, 1)]


def figure(q, wages, agi, seniors):
    """Schedule 1-A lines, with the entries under "tips", "overtime" and "car_loans"; None without a deduction to take.

    ``seniors`` is {"taxpayer": bool, "spouse": bool}: who takes the senior deduction.
    """
    given = {name: [] for name in ENTRIES}
    if "tips" in q:
        given["tips"] = _employers(q, "tips", TIP_FACTS)
    if "overtime" in q:
        given["overtime"] = _employers(q, "overtime", OVERTIME_FACTS)
    if "car_loans" in q:
        given["car_loans"] = _vehicles(q)
    if not any(given.values()) and not any(seniors.values()):
        return None
    status = q["filing_status"]
    if status == "mfs" and (given["tips"] or given["overtime"]):
        raise _no("The tips and overtime deductions need a joint return for a married couple.", "Remove tips and overtime.")
    if sum(amount for name in ("tips", "overtime") for *_, amount in given[name]) > wages:
        raise _no("The tips and overtime are more than the wages on the return.")
    people = {who: {"role": who, "ssn": True, "senior": bool(seniors.get(who))} for who in ("taxpayer", "spouse") if who in q}

    def rows(name, **keys):
        return [{"owner_id": "taxpayer", "source_document_id": f"{name}-{n}", "reviewed": True,
                 **{key: f"{row[-1]:.2f}" if value is None else value for key, value in keys.items()}}
                for n, row in enumerate(given[name], 1)]

    cars = [{**row, "vehicle_id": vin} for row, (vin, _) in zip(rows("car_loans", qualified_interest=None, deducted_elsewhere="0.00"),
                                                                given["car_loans"])]
    done = _schedule_1a_2026({"employee_tips": rows("tips", qualified_w2_tp=None, qualified_4137_col_c="0.00"), "business_tips": [],
                              "overtime": rows("overtime", kind="w2", qualified_premium=None), "vehicles": cars},
                             people, status, status == "mfj", int(agi * 100))["line_candidates"]
    for name, line in ENTRIES.items():
        if given[name] and not Decimal(done[line]):
            raise _no(f"No deduction is due for {name} at this income.", f"Remove the {name} entry.")
    return {**{line: str(value) for line, value in done.items()}, **given}


def print_values(done):
    """{(page, map key): text}. Only the parts that were used, and the total."""
    out = {(1, "1"): done["1"], (1, "3"): done["3"], (3, "44"): done["44"]}

    def put(page, lines, excess="", steps=()):
        # An excess of zero sends the form past the two lines that figure the reduction.
        out.update({(page, line): done[line] for line in lines.split() + (list(steps) if Decimal(done[excess]) else [])})

    for letter, (name, ein, amount) in zip("abcde", done["tips"]):
        out.update({(1, f"4{letter}.name"): name, (1, f"4{letter}.ein"): ein, (1, f"4{letter}.iii"): f"{amount:.2f}",
                    (1, f"4{letter}.iv"): "0.00", (1, f"4{letter}.v"): f"{amount:.2f}"})
    for letter, (name, ein, amount) in zip("abcde", done["overtime"]):
        out.update({(2, f"16{letter}.name"): name, (2, f"16{letter}.ein"): ein, (2, f"16{letter}.iii"): f"{amount:.2f}"})
    for letter, (vin, interest) in zip("ab", done["car_loans"]):
        out.update({(3, f"28{letter}.vin"): vin, (3, f"28{letter}.ii"): "0.00", (3, f"28{letter}.iii"): f"{interest:.2f}",
                    (3, f"28{letter}.1.yes"): "X", (3, f"28{letter}.2.yes"): "X"})
    if done["tips"]:
        put(1, "5 8 9 10 11 12 15", "12", ("13", "14"))
    if done["overtime"]:
        put(2, "17 20 21 22 23 24 27", "24", ("25", "26"))
    if done["car_loans"]:
        put(3, "29 30 31 32 33 36", "33", ("34", "35"))
    if Decimal(done["43"]):
        put(3, "37 38 41 43", "39", ("39", "40"))
        out.update({(3, line): done[line] for line in ("42a", "42b") if Decimal(done[line])})
    return out
