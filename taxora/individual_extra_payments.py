"""Schedule 3 lines 10 and 11 on a Form 1040 filing copy: money paid with an extension, and social security withheld twice.

One person owes social security tax on wages up to the year's wage base (26 USC 3121(a)(1)). When two or more employers together
withhold more than 6.2% of it, the rest is a credit (26 USC 6413(c) and 31(b)), figured for each spouse alone. One employer that
withheld too much must refund it itself. Tier 1 railroad retirement tax shares the same line and is not figured here.
"""
from decimal import Decimal

from . import year_rules
from .individual_schedules import _no, _whole_amount

ENTRIES = ("excess_social_security", "extension_payment")
FACT = "no_railroad_retirement_tax_withheld"
RATE = Decimal("0.062")


def figure(q, medicare_wages, year):
    """{Schedule 3 line: Decimal} for the lines that are used."""
    out = {}
    if "extension_payment" in q:
        out["10"] = _whole_amount(q["extension_payment"], "extension_payment")
        if not out["10"]:
            raise _no("extension_payment is zero.", "Enter what was paid with Form 4868, or remove extension_payment.")
    if "excess_social_security" in q:
        out["11"] = _excess(q, medicare_wages, year)
    return out


def _excess(q, medicare_wages, year):
    given = q["excess_social_security"]
    rows = given.get("employers") if type(given) is dict else None
    if type(rows) is not list or set(given) != {"employers", "facts"} or any(type(r) is not dict or set(r) != {"who", "employer", "withheld"} for r in rows):
        raise _no("excess_social_security needs facts, and employers with exactly: who, employer, withheld.")
    if given["facts"] != {FACT: True}:
        raise _no(f"excess_social_security needs this fact true: {FACT}.", "Otherwise figure the railroad retirement tax by hand.")
    most = (year_rules.rules_for(year)["se"]["wage_base"] * RATE).quantize(Decimal("0.01"))
    people = {}
    for n, row in enumerate(rows, 1):
        if row["who"] not in [w for w in ("taxpayer", "spouse") if w in q]:
            raise _no(f"excess_social_security employer {n}: who must be taxpayer, or spouse on a joint return.")
        if not isinstance(row["employer"], str) or not row["employer"].strip():
            raise _no(f"excess_social_security employer {n} needs a name.")
        withheld = _whole_amount(row["withheld"], f"excess_social_security employer {n} withheld")
        if withheld > most:
            raise _no(f"{row['employer'].strip()} withheld more social security tax than the most for {year}, ${most:,.2f}.",
                      "Ask that employer to refund the difference, and enter the most here.")
        name, own = " ".join(row["employer"].split()).casefold(), people.setdefault(row["who"], {})
        if name in own:
            raise _no(f"excess_social_security lists {row['employer'].strip()} twice for one person.", "Add that employer's amounts together.")
        own[name] = withheld
    if not people:
        raise _no("excess_social_security has no employers.", "Remove the entry.")
    total = sum((sum(own.values()) for own in people.values()), Decimal(0))
    if total > medicare_wages * RATE + len(rows):
        raise _no("The social security tax withheld is more than 6.2% of medicare_wages.", "Check box 4 of every W-2.")
    excess = Decimal(0)
    for who, own in people.items():
        if len(own) < 2:
            raise _no(f"excess_social_security needs at least two employers for the {who}.", "Leave out a person with one employer.")
        if sum(own.values()) <= most:
            raise _no(f"There is no extra social security tax for the {who}: the most for {year} is ${most:,.2f}.", "Remove those employers.")
        excess += sum(own.values()) - most
    return excess


def underpaid(q, lines):
    """A warning when the IRS may bill an underpayment penalty, or "".

    26 USC 6654(e)(1) and (d)(1), and lines 4 to 9 of f2210--2025.pdf: no penalty when less than $1,000 is left after withholding, or
    when 90% of the year's tax, or last year's tax (110% of it over $150,000 of income), was paid in time. Last year's return and the
    payment dates aren't known here, so this warns and doesn't figure the penalty.
    """
    line = lambda name: Decimal(lines.get(name) or "0")
    late = Decimal(str(q.get("extension_payment", "0")))
    tax = line("22") + line("23") - sum(line(n) for n in ("27a", "28", "29", "30")) - (line("31") - late)
    if tax - line("25d") < 1000 or line("25d") + line("26") >= tax * Decimal("0.9"):
        return ""
    return ("The IRS may bill a penalty for paying too little during the year: less than 90% of the tax was withheld or paid in estimates. "
            "There is none if what was paid on time covers all of last year's tax (110% of it if last year's adjusted gross income was over "
            "$150,000, or $75,000 if married filing separately). Taxora doesn't figure it and leaves line 38 blank.")
