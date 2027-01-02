"""The 10% additional tax on early IRA and pension withdrawals on a Form 1040 filing copy: Form 5329 Part I.

`form5329.part1` figures the lines. Sources: f5329--2025.pdf and f1040s2--2025.pdf (line 8 and its check box), both pinned;
i5329--2025.pdf, read as a stored web copy on 2027-01-01 (who must file, line 2 exceptions, a form for each spouse).

Form 5329 isn't needed when every Form 1099-R shows code 1 and the tax is due on the full amount, which it isn't with
IRA basis. Otherwise each filer with an early withdrawal gets one. Refused rather than guessed: SIMPLE IRA withdrawals
taxed at 25%, Roth and modified endowment withdrawals, disaster withdrawals, more than one exception for a person, and
the exceptions not in EXCEPTIONS.

For 2026 (`figure_2026`): f5329--2026.pdf and f1040s2--2026.pdf (line 5 and its check box), pinned; the 2026 Instructions for Form 5329
(Dec 2, 2026), read as a stored web copy on 2027-01-02, keep these exceptions and the same rule on who must file. Their new exception
24, long-term care insurance, is refused.
"""
from decimal import Decimal

from .form5329 import part1
from .individual_schedules import _no, _whole_amount

FACTS = ("no_simple_ira_in_its_first_two_years", "no_roth_or_modified_endowment_distribution", "no_disaster_distribution_or_repayment")
# Line 2 exception numbers, with the account each is limited to.
EXCEPTIONS = {"01": "pension", "02": None, "03": None, "04": None, "05": None, "06": "pension", "07": "ira", "08": "ira",
              "09": "ira", "10": None, "11": None, "12": None, "20": None}
FIRST_HOME = Decimal("10000")
NAMES = {"ira": "IRA", "pension": "pension"}


def figure_2026(q, income, conversion):
    """`figure` for a 2026 return file, whose `income` has the taxable IRA and pension amounts; asks when nothing was said."""
    said = q.get("no_early_withdrawals")
    if "no_early_withdrawals" in q and (said is not True or "early_withdrawals" in q):
        raise _no("no_early_withdrawals can only be true, and not both it and early_withdrawals can be given.")
    retired = {"4b": income["ira_taxable"] - conversion, "5b": income["pensions_taxable"]}
    older = all(q[who].get("born_before_1962") for who in ("taxpayer", "spouse") if who in q)
    if sum(retired.values()) > 0 and not (said or older or "early_withdrawals" in q):
        raise _no("Money taken out of an IRA or pension before age 59½ can owe a 10% additional tax.",
                  "Set no_early_withdrawals true if none was, or give early_withdrawals.")
    return figure(q, retired) if "early_withdrawals" in q else None


def values_2026(done):
    """Form 5329 values for each filer who needs one, in order; [] when the tax goes straight to Schedule 2."""
    return [{(1, n): lines[n] for n in "1234"} | ({(1, "2.exception"): lines["number"]} if lines["number"] != "none" else {})
            for lines in done["people"].values()] if done and not done["direct"] else []


def figure(q, retired):
    """{"people": {who: lines}, "tax": amount, "direct": whether Form 5329 isn't needed}, or None without the entry."""
    if "early_withdrawals" not in q:
        return None
    if "retirement" not in q and q.get("tax_year") != 2026:
        raise _no("early_withdrawals needs the retirement entry too.")
    given, filers = q["early_withdrawals"], [who for who in ("taxpayer", "spouse") if who in q]
    wanted = {*filers, "code_1_on_every_1099r", "facts"}
    if type(given) is not dict or set(given) != wanted:
        raise _no("early_withdrawals needs exactly: " + ", ".join(sorted(wanted)) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("early_withdrawals needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Form 5329 by hand.")
    if type(given["code_1_on_every_1099r"]) is not bool:
        raise _no("early_withdrawals code_1_on_every_1099r must be true or false.")
    people, limited = {}, {"ira": Decimal(0), "pension": Decimal(0)}
    for who in filers:
        row = given[who]
        if type(row) is not dict or set(row) != {"amount", "excepted", "exception"}:
            raise _no(f"early_withdrawals {who} needs exactly: amount, excepted, exception.")
        amount, excepted = (_whole_amount(row[name], f"early_withdrawals {who} {name}") for name in ("amount", "excepted"))
        if excepted > amount:
            raise _no(f"early_withdrawals {who} excepted can't be more than amount.")
        number = row["exception"]
        if number not in (EXCEPTIONS if excepted else ("none",)):
            raise _no(f"early_withdrawals {who} exception must be " + ("one of " + ", ".join(EXCEPTIONS) if excepted else
                      "none when nothing is excepted") + ".", "Prepare Form 5329 by hand for any other exception.")
        if number == "09" and excepted > FIRST_HOME:
            raise _no("The first home exception covers no more than $10,000 in a lifetime.")
        if excepted and EXCEPTIONS[number]:
            limited[EXCEPTIONS[number]] += excepted
        if amount:
            people[who] = {"1": f"{amount:.2f}", "2": f"{excepted:.2f}", "number": number,
                           **part1({"1": f"{amount:.2f}", "2": f"{excepted:.2f}"})}
    if not people:
        raise _no("early_withdrawals has nothing to report.", "Remove the early_withdrawals entry.")
    if sum(Decimal(lines["1"]) for lines in people.values()) > retired["4b"] + retired["5b"]:
        raise _no("early_withdrawals amounts are more than the taxable IRA and pension distributions.")
    for account, line in (("ira", "4b"), ("pension", "5b")):
        if limited[account] > retired[line]:
            raise _no(f"An early withdrawal exception is only for {NAMES[account]} money, and is more than the taxable "
                      f"{NAMES[account]} distributions.", "Check the exception number.")
    direct = given["code_1_on_every_1099r"] and "ira_basis" not in q and not any(Decimal(lines["2"]) for lines in people.values())
    return {"people": people, "tax": sum(Decimal(lines["4"]) for lines in people.values()), "direct": direct}


def print_values(q, done, excess=None):
    """One Form 5329 for each filer with an early withdrawal (Part I) or too much in an HSA (Part VII, `excess`). The address boxes are only for a form filed by itself."""
    out = []
    early, excess = done["people"] if done else {}, excess or {}
    for who in ("taxpayer", "spouse"):
        if who not in early and who not in excess:
            continue
        lines, person, digits = early.get(who), q[who], q[who]["ssn"].replace("-", "")
        sheet = {(1, "w1"): f"{person['first'].strip()} {person['last'].strip()}",
                 (1, "w2"): f"{digits[:3]}-{digits[3:5]}-{digits[5:]}", **{(1, n): lines[n] for n in "1234" if lines}}
        sheet.update({(2, line): text for line, text in excess.get(who, {}).items()})
        if lines and lines["number"] != "none":
            sheet[1, "w9"] = lines["number"]
        out.append(sheet)
    return out
