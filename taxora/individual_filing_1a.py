"""Tips, overtime and car loan interest on Schedule 1-A of a 2025 Form 1040 filing copy (Parts II, III and IV).

`schedule_1a_1040` figures the lines; this module checks the entries and fills the form. Sources: f1040s1a--2025.pdf;
Notice 2025-69 (tips and overtime in 2025), Publication 6126 and the IRS page "Working Families Tax Cuts: Tax deductions for
working Americans and seniors" (car loan interest), read as stored web copies on 2027-01-01. The Schedule 1-A pages of the
2025 Instructions for Form 1040 were not in the stored copy.

Tips from several employers: the form puts zero on lines 4a and 4b and sends line 4c to the instructions. UNVERIFIED: that 4c
adds up each employer's larger amount comes from practicereturns.com (2027-01-02). The final 2026 Schedule 1-A, pinned, adds
the same amounts on lines 4a to 5. Without Form 4137 each employer's amount is its box 7 tips.

Refused rather than guessed: tips from a business (they also change the qualified business income deduction), tips from
more than one occupation, Form 4137, overtime on a Form 1099, and a vehicle whose interest is partly deducted
on another schedule.
"""
import re
from decimal import Decimal

from .individual_schedules import _no, _whole_amount

ENTRIES = ("tips", "tips_by_employer", "overtime", "car_loans")
TIP_FACTS = ("ssn_valid_for_work", "listed_occupation_and_voluntary_cash_or_charged_tips", "one_employer_and_one_occupation",
             "in_w2_box_7_with_box_5_of_176100_or_less", "no_form_4137")
EMPLOYER_FACTS = tuple("one_tipped_occupation_for_each_person" if fact == "one_employer_and_one_occupation" else fact
                       for fact in TIP_FACTS)
OVERTIME_FACTS = ("ssn_valid_for_work", "only_the_premium_the_fair_labor_standards_act_requires", "included_in_w2_box_1")
CAR_FACTS = ("loan_after_2024_secured_by_a_first_lien", "bought_new_for_personal_use_not_leased",
             "final_assembly_in_the_united_states", "passenger_vehicle_under_14000_pounds", "lender_not_related",
             "interest_not_deducted_elsewhere")
# 49 CFR 565.15: the value of each letter, the weight of each place, and the check digit in place 9.
LETTERS = dict(zip("ABCDEFGHJKLMNPRSTUVWXYZ", (1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 7, 9, 2, 3, 4, 5, 6, 7, 8, 9)))
WEIGHTS = (8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2)


# Shown on the form screen and with the finished copy.
SEVERAL_JOBS_NOTE = ("UNVERIFIED: Schedule 1-A line 4c adds up the tips from each job. The 2025 instructions for that line could not be "
                     "read from an official copy. Check line 4c against them before mailing.")


def _entry(q, name, amounts, facts):
    given = q[name]
    if type(given) is not dict or set(given) != {amounts, "facts"}:
        raise _no(f"{name} needs exactly: {amounts}, facts.")
    wrong = [fact for fact in facts if type(given["facts"]) is not dict or given["facts"].get(fact) is not True]
    if wrong or set(given["facts"]) != set(facts):
        raise _no(f"{name} needs these facts true: " + ", ".join(wrong or facts) + ".", "Otherwise prepare Schedule 1-A by hand.")
    return given[amounts]


def _positive(value, name):
    amount = _whole_amount(value, name)
    if not amount:
        raise _no(f"{name} must be more than zero.", "Remove the entry if there is nothing to deduct.")
    return amount


def _vin_ok(vin):
    if type(vin) is not str or not re.fullmatch("[A-HJ-NPR-Z0-9]{17}", vin):
        return False
    total = sum(weight * (LETTERS[c] if c in LETTERS else int(c)) for c, weight in zip(vin, WEIGHTS))
    return vin[8] == "0123456789X"[total % 11]


def _tips_by_employer(q):
    rows = _entry(q, "tips_by_employer", "employers", EMPLOYER_FACTS)
    if "tips" in q:
        raise _no("Give tips or tips_by_employer, not both.", "Use tips_by_employer for every job when there was more than one.")
    if type(rows) is not list or not 2 <= len(rows) <= 10 or any(type(r) is not dict or set(r) != {"employer", "amount"} for r in rows):
        raise _no("tips_by_employer takes two to ten employers with exactly: amount, employer.")
    names = [" ".join(r["employer"].split()).casefold() if type(r["employer"]) is str else "" for r in rows]
    if not all(names):
        raise _no("tips_by_employer needs each employer's name.")
    if len(set(names)) < len(names):
        raise _no("tips_by_employer lists an employer twice.",
                  "Add up the tips from one employer. If both spouses worked there, put each one's name after the employer's.")
    return sum(_positive(r["amount"], f"tips_by_employer employer {n} amount") for n, r in enumerate(rows, 1))


def inputs(q, wages):
    """The `schedule_1a` amounts for these entries, {} without any."""
    out = {}
    if "tips" in q:
        out["line4a"] = _positive(_entry(q, "tips", "amount", TIP_FACTS), "tips amount")
    if "tips_by_employer" in q:
        out["line4c"] = _tips_by_employer(q)
    if "overtime" in q:
        out["line14a"] = _positive(_entry(q, "overtime", "amount", OVERTIME_FACTS), "overtime amount")
    if sum(out.values()) > wages:
        raise _no("The tips and overtime are more than the wages on the return.")
    if "car_loans" in q:
        rows = _entry(q, "car_loans", "vehicles", CAR_FACTS)
        if type(rows) is not list or not 1 <= len(rows) <= 2 or any(type(r) is not dict or set(r) != {"vin", "interest"} for r in rows):
            raise _no("car_loans takes one or two vehicles with exactly: interest, vin.")
        for n, row in enumerate(rows, 1):
            if not _vin_ok(row["vin"]):
                raise _no(f"car_loans vehicle {n} vin is not a valid 17-character number.", "Copy it again from the vehicle or its title.")
            out[f"line22{'ab'[n - 1]}_iii"] = _positive(row["interest"], f"car_loans vehicle {n} interest")
        if len({row["vin"] for row in rows}) < len(rows):
            raise _no("car_loans lists a vehicle twice.")
    return {line: f"{amount:.2f}" for line, amount in out.items()}


def check_result(q, done):
    """Refuse an entry whose deduction comes to nothing."""
    for name, line in zip(ENTRIES, ("13", "13", "21", "30")):
        if name in q and not Decimal(done[line]):
            raise _no(f"No deduction is due for {name} at this income.", f"Remove the {name} entry.")


def values(q, done):
    """Schedule 1-A print values for Parts II, III and IV."""
    pages = {"tips": (1, ("4a", "4b", "4c", "6", "7", "8", "9", "10", "13"), "10", ("11", "12")),
             "overtime": (1, ("14a", "14c", "15", "16", "17", "18", "21"), "18", ("19", "20")),
             "car_loans": (2, ("23", "24", "25", "26", "27", "30"), "27", ("28", "29"))}
    pages["tips_by_employer"] = pages["tips"]
    out = {}
    for name, (page, lines, excess, steps) in pages.items():
        if name in q:
            # An excess of zero sends the form past the two lines that figure the reduction.
            out.update({(page, line): done[line] for line in lines + (steps if Decimal(done[excess]) else ())})
    for letter, row in zip("ab", q.get("car_loans", {}).get("vehicles", [])):
        out.update({(2, f"22{letter}.vin"): row["vin"], (2, f"22{letter}.ii"): "0.00",
                    (2, f"22{letter}.iii"): done[f"22{letter}.iii"]})
    return out
