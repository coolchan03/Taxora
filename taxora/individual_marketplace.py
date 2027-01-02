"""Marketplace health insurance on a 2025 Form 1040 filing copy: Form 8962, and its line on Schedule 2 or Schedule 3.

`form8962_ptc.ptc` figures the lines. Sources: f8962--2025.pdf (pinned) and i8962--2025.pdf, read as a stored web copy on
2027-01-01 (tax family, modified AGI, line 10, unpaid premiums, Table 5).

Household income is adjusted gross income plus tax-exempt interest and the social security left out of income. Refused
rather than guessed: policies shared with another tax family (Part IV), income under the poverty line, a dependent who must
file, a job's reimbursement arrangement, and the deduction for a self-employed person's premiums, which needs Publication 974.
The alternative calculation for the year of a marriage (Part V) is a choice, and is not offered.
"""
from decimal import Decimal

from .form8962_ptc import line5_percent, poverty_line, ptc
from .individual_schedules import _no, _whole_amount, header

FACTS = ("every_form_1095a_is_entered", "covers_only_people_on_this_return", "no_one_eligible_for_other_coverage_in_these_months",
         "premiums_paid_by_april_15_2026", "benchmark_premiums_are_right", "no_dependent_must_file_a_return", "everyone_lawfully_present")
REGIONS = {"AK": "cb2", "HI": "cb3", "48": "cb4"}
AMOUNTS = ("premiums", "benchmark", "advance")  # Form 1095-A columns A, B and C
ANNUAL, JANUARY = 4, 10  # the first box of line 11 and of line 12; each line has six


def _row(given, where, extra=()):
    if type(given) is not dict or set(given) != {*AMOUNTS, *extra}:
        raise _no(f"marketplace {where} needs exactly: " + ", ".join([*extra, *AMOUNTS]) + ".")
    row = {column: f"{_whole_amount(given[name], f'marketplace {where} {name}'):.2f}" for column, name in zip("abf", AMOUNTS)}
    if not Decimal(row["a"]):
        raise _no(f"marketplace {where} premiums must be more than zero.", "Leave out a month without coverage.")
    return row


def _months(given):
    rows = [dict.fromkeys("abf", "0.00") for _ in range(12)]
    used = set()
    if type(given) is not list or not given:
        raise _no("marketplace months needs at least one month of coverage.")
    for n, entry in enumerate(given, 1):
        row = _row(entry, f"months row {n}", ("month",))
        month = entry["month"]
        if month not in [str(m) for m in range(1, 13)]:
            raise _no(f"marketplace months row {n} month must be 1 to 12.")
        if month in used:
            raise _no(f"marketplace months lists month {month} twice.", "Add the policies of one month together.")
        used.add(month)
        rows[int(month) - 1] = row
    return rows, used


def figure(q, agi, tax_exempt, retired, dependents):
    """The `ptc` result with what the form needs to print, or None without the entry."""
    if "marketplace" not in q:
        return None
    given = q["marketplace"]
    if q["confirm"]["marketplace_insurance"] is not True:
        raise _no("confirm marketplace_insurance must be true exactly when the marketplace entry is given.")
    if type(given) is dict and type(given.get("same_every_month")) is not bool:
        raise _no("marketplace same_every_month must be true or false.")
    wanted = {"region", "same_every_month", "facts", "annual" if type(given) is not dict or given["same_every_month"] else "months"}
    if type(given) is not dict or set(given) != wanted:
        raise _no("marketplace needs exactly: " + ", ".join(sorted(wanted)) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("marketplace needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Form 8962 by hand.")
    if given["region"] not in REGIONS:
        raise _no("marketplace region must be 48 (the 48 states and DC), AK or HI.")
    if "health_insurance" in q.get("business", {}):
        raise _no("Marketplace insurance with the business health_insurance deduction needs the Publication 974 computation.",
                  "Prepare Form 8962 by hand.")
    family = 1 + ("spouse" in q) + len(dependents)
    income = agi + tax_exempt + max(retired["6a"] - retired["6b"], Decimal(0))
    if line5_percent(income, poverty_line(family, given["region"])) < 100:
        raise _no("Household income is under the poverty line, where the premium tax credit depends on facts not asked here.",
                  "Prepare Form 8962 by hand.")
    amounts, used = ({"annual": _row(given["annual"], "annual"), "annual_allowed": True}, set()) if given["same_every_month"] \
        else (None, None)
    if amounts is None:
        rows, used = _months(given["months"])
        amounts = {"months": rows}
    done = ptc(filing_status=q["filing_status"], mfs_exception=None, family_size=family, region=given["region"],
               modified_agi=f"{income:.2f}", dependents_modified_agi="0", calculation="annual" if given["same_every_month"] else "monthly",
               reviewed=True, **amounts)
    return {**done, "family": family, "income": income, "inputs": amounts, "used": used}


def credit(done):
    """Schedule 3 line 9."""
    return done["line26"] if done else Decimal(0)


def repayment(done):
    """Schedule 2 line 1a."""
    return done["line29"] if done else Decimal(0)


def print_values(q, done):
    name, ssn = header(q)
    money = lambda v: f"{Decimal(v):.2f}"
    given = q["marketplace"]
    out = {(1, "w1"): name, (1, "w2"): ssn, (1, "1"): str(done["family"]), (1, "2a"): money(done["income"]), (1, "2b"): "0.00",
           (1, "3"): money(done["line3"]), (1, REGIONS[given["region"]]): "X", (1, "4"): money(done["line4"]), (1, "5"): str(done["line5"]),
           (1, "7"): f"{done['line7']:.4f}", (1, "w3"): money(done["line8a"]), (1, "8b"): money(done["line8b"]),
           (1, "cb6"): "X", (1, "cb7" if given["same_every_month"] else "cb8"): "X",
           (1, "24"): money(done["line24"]), (1, "25"): money(done["line25"])}
    annual = done["inputs"].get("annual")
    shown = [(ANNUAL, annual, done["rows"][0])] if annual else \
        [(JANUARY + 6 * n, done["inputs"]["months"][n], done["rows"][n]) for n in range(12) if str(n + 1) in done["used"]]
    for first, entered, row in shown:
        for n, value in enumerate((entered["a"], entered["b"], row["c"], row["d"], row["e"], entered["f"])):
            out[1, f"w{first + n}"] = money(value)
    if "line27" not in done:
        out[1, "26"] = money(done["line26"])
    else:
        out[1, "27"], out[1, "29"] = money(done["line27"]), money(done["line29"])
        if done["line28"] is not None:
            out[1, "28"] = money(done["line28"])
    return out
