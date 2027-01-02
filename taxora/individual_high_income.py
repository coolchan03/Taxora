"""Additional Medicare Tax (Form 8959) and net investment income tax (Form 8960) on a 2025 Form 1040 filing copy.

A 2026 copy takes only Form 8959 (f8959--2026.pdf, pinned).

`form8959` and `niit_8960` figure the lines; this module decides when they are needed, checks the entry and fills the forms
and Schedule 2 lines 11 and 12. Sources: f8959--2025.pdf and f8960--2025.pdf; their 2025 instructions, read as stored web
copies on 2027-01-01 (who must file; Form 8960 lines 4a, 4b, 5a and 9b).

A business the owner works in pays self-employment tax instead, so Form 8960 line 4b takes its profit or loss back out.
Refused rather than guessed: railroad pay, Forms 4137 and 8919, annuities, foreign company income and other adjustments.
"""
from decimal import Decimal

from .form8959 import THRESHOLD as MEDICARE, form8959
from .individual_schedules import _no, _whole_amount, header
from .niit_8960 import THRESHOLD, form8960

ONE_EMPLOYER = Decimal("200000")  # an employer withholds the extra tax above this, whatever the filing status
FACTS = ("no_railroad_pay_form_4137_or_form_8919", "no_annuity_outside_a_retirement_plan",
         "no_foreign_company_or_special_nii_adjustment")
ENTRY = {"medicare_tax_withheld", "state_tax_on_investment_income", "facts"}


def figure(q, income, trade, gains, rent, itemized, agi, k1=None, work=None):
    """{"8959": lines or None, "8960": lines or None}, or None for a return that needs neither form."""
    earnings = max(Decimal(work["se"]["lines"]["6"]), Decimal(0)) if work and not work["se"]["stop"] else Decimal(0)
    medicare = income["medicare_wages"] + earnings > min(ONE_EMPLOYER, Decimal(MEDICARE[q["filing_status"]]) / 100)
    investment = agi > THRESHOLD[q["filing_status"]]
    if not (medicare or investment):
        if "high_income" in q:
            raise _no("high_income is only for Medicare pay over $200,000 or income over the net investment income tax limit.",
                      "Remove the high_income entry.")
        return None
    given = q.get("high_income")
    if given is None:
        raise _no("This income can call for Forms 8959 and 8960.", "Add the high_income entry.")
    if type(given) is not dict or set(given) != ENTRY:
        raise _no("high_income needs exactly: " + ", ".join(sorted(ENTRY)) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("high_income needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare the forms by hand.")
    withheld = _medicare_withheld(given, income)
    state = _whole_amount(given["state_tax_on_investment_income"], "high_income state_tax_on_investment_income")
    if state > (itemized["7"] if itemized else 0):
        raise _no("high_income state_tax_on_investment_income can't be more than the taxes deducted on Schedule A (itemized).")
    extra = form8959(q["filing_status"], medicare_wages=f"{income['medicare_wages']:.2f}", se_income=f"{earnings:.2f}",
                     medicare_withheld=f"{withheld:.2f}")
    profit, net_rent = trade["profit"] if trade else Decimal(0), rent["net"] if rent else Decimal(0)
    share, active = (k1["net"], k1["active"]) if k1 else (Decimal(0), Decimal(0))  # the active part isn't investment income
    entries = {"1": income["interest"], "2": income["dividends"], "4a": profit + net_rent + share, "4b": -profit - active,
               "5a": gains["line7"] if gains else Decimal(0), "9b": state, "agi": agi}
    net = form8960(q["filing_status"], **{line: f"{value:.2f}" for line, value in entries.items()}) if investment else None
    return {"8959": extra["lines"] if extra["required"] else None, "8960": net["lines"] if net else None}


def needs_8959(q, medicare_wages):
    return medicare_wages > min(ONE_EMPLOYER, Decimal(MEDICARE[q["filing_status"]]) / 100)


def figure_2026(q, income, agi):
    """Form 8959 (2026) lines, or None when it isn't needed. The 2026 Form 8960 is not on hand, so its income is refused."""
    status = q["filing_status"]
    if agi > THRESHOLD[status]:
        raise _no(f"Income over ${THRESHOLD[status]:,.0f} can call for the 2026 Form 8960, which is not printed.")
    earnings = Decimal(income["schedule_se"]["lines"]["6"]) if income["schedule_se"] else Decimal(0)
    # Wages and self-employment earnings share one limit, so together they can pass it when neither does alone.
    needed = needs_8959(q, income["medicare_wages"]) or income["medicare_wages"] + earnings > Decimal(MEDICARE[status]) / 100
    if needed != ("high_income" in q):
        raise _no("These Medicare wages, with any self-employment earnings, can call for Form 8959." if needed else "high_income is only for high Medicare wages and self-employment earnings.",
                  "Add the high_income entry." if needed else "Remove the high_income entry.")
    if not needed:
        return None
    given = q["high_income"]
    if type(given) is not dict or set(given) != {"medicare_tax_withheld", "facts"}:
        raise _no("high_income needs exactly: facts, medicare_tax_withheld.")
    if given["facts"] != {FACTS[0]: True}:
        raise _no(f"high_income needs this fact true: {FACTS[0]}.", "Otherwise prepare Form 8959 by hand.")
    withheld = _medicare_withheld(given, income)
    done = form8959(status, tax_year=2026, medicare_wages=f"{income['medicare_wages']:.2f}", se_income=f"{earnings:.2f}",
                    medicare_withheld=f"{withheld:.2f}")
    return done["lines"] if done["required"] else None


def _medicare_withheld(given, income):
    withheld = _whole_amount(given["medicare_tax_withheld"], "high_income medicare_tax_withheld")
    if withheld < income["medicare_wages"] * Decimal("0.0145") - 1:
        raise _no("high_income medicare_tax_withheld is less than 1.45% of medicare_wages.", "Check box 6 of every W-2.")
    return withheld


def _line(done, form, line):
    return Decimal(done[form][line]) if done and done[form] else Decimal(0)


def taxes(done):
    """Schedule 2 lines 11 and 12 that are more than zero."""
    found = {"11": _line(done, "8959", "18"), "12": _line(done, "8960", "17")}
    return {line: f"{tax:.2f}" for line, tax in found.items() if tax}


def withheld(done):
    """Form 1040 line 25c."""
    return _line(done, "8959", "24")


def print_values(q, done):
    """Forms 8959 and 8960. A line that doesn't apply stays blank, as Form 8959 asks."""
    name, ssn = header(q)
    top, out = {(1, "w1"): name, (1, "w2"): ssn}, {}
    if done["8959"]:
        lines = done["8959"]
        shown = ["1", "4", "5", "6", "7", "18", "19", "20", "21", "22", "24"]
        if Decimal(lines["8"]):
            shown += ["8", "9", "10", "11", "12", "13"]
        out["8959"] = {**top, **{(1, line): lines[line] for line in shown}}
    if done["8960"]:
        lines = done["8960"]
        shown = ["8", "11", "12", "13", "14", "15", "16", "17"] + [n for n in ("1", "2") if Decimal(lines[n])]
        for parts, total in ((("4a", "4b"), "4c"), (("5a",), "5d"), (("9b",), "9d")):
            if any(Decimal(lines[n]) for n in parts):
                shown += [*(n for n in parts if Decimal(lines[n])), total]
        out["8960"] = {**top, **{(1, line): lines[line] for line in shown}}
    return out
