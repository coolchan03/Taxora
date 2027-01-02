"""Nondeductible IRA contributions, partly taxed IRA withdrawals and Roth conversions on a Form 1040 filing copy: Form 8606.

`individual_retirement.ira_workpaper` figures Parts I and II and `form8606_part3_roth` Part III. Sources: f8606--2025.pdf and
its instructions, pinned; i8606--2025.pdf was also read as a stored web copy on 2027-01-01. Line 10 prints four decimals, and
lines 11 and 12 use the exact fraction.

For 2026 (`figure_2026`): f8606--2026.pdf, pinned, prints the same lines 1 to 25c. Its instructions are not posted, so the facts asked
are the 2025 ones. The most anyone can put in is $8,600 (IRS Notice 2025-67, read as a stored web copy on 2027-01-02).

The taxable amount entered for Form 1040 line 4b has to agree with the form. Refused rather than guessed: a Roth withdrawal of
more than the Roth contributions, which can owe tax and the 10% additional tax; a full conversion that leaves basis behind; and
rollovers open at the end of the year, disaster withdrawals, repayments, and returned or recharacterized contributions.
"""
from decimal import Decimal

from .form8606_part3_roth import roth_distributions
from .individual_payroll import WorkpaperError
from .individual_retirement import ira_workpaper
from .individual_schedules import _no, _whole_amount

AMOUNTS = ("nondeductible", "paid_in_2026", "earlier_basis", "year_end_value", "distributions", "converted", "roth_distributions",
           "roth_contributions")
FACTS = ("figures_cover_every_traditional_sep_and_simple_ira", "earlier_basis_agrees_with_the_last_form_8606",
         "no_rollover_was_open_at_year_end", "no_returned_or_recharacterized_contribution", "no_disaster_distribution_or_repayment",
         "contributions_within_the_yearly_limit")
AMOUNTS_2026 = tuple(name.replace("2026", "2027") for name in AMOUNTS)
LIMIT = {2025: Decimal("8000"), 2026: Decimal("8600")}  # with the extra amount at 50
PAGE_2 = ("15a", "15b", "15c", "16", "17", "18")


def _person(q, who, row, year=2025):
    """(print values or None, all distributions, the taxable part, the taxable conversion) for one filer."""
    names, late = AMOUNTS if year == 2025 else AMOUNTS_2026, f"paid_in_{year + 1}"
    if type(row) is not dict or set(row) != set(names):
        raise _no(f"ira_basis {who} needs exactly: " + ", ".join(names) + ".")
    have = {name: _whole_amount(row[name], f"ira_basis {who} {name}") for name in names}
    if have[late] > have["nondeductible"]:
        raise _no(f"ira_basis {who} {late} is the part of nondeductible paid in {year + 1}, so it can't be more.")
    deducted = _whole_amount(q.get("ira_deduction", {}).get(who, {}).get("contribution", "0"), "ira_deduction contribution")
    if have["nondeductible"] + deducted > LIMIT[year]:
        raise _no(f"The {who}'s IRA contributions are over ${LIMIT[year]:,}, the most anyone can put in for {year}.")
    cents = {name: int(value * 100) for name, value in have.items()}
    try:
        done = ira_workpaper(cents["earlier_basis"], cents["nondeductible"] - cents[late], cents[late],
                             cents["distributions"], cents["converted"], cents["year_end_value"])
    except WorkpaperError as error:
        raise _no(f"ira_basis {who}: the basis can't be figured here. {error}", "Prepare Form 8606 by hand.") from error
    lines = {line: Decimal(value) for line, value in done["line_candidates"].items()}
    sheet = {(2 if line in PAGE_2 else 1, line): f"{value:.2f}" for line, value in lines.items() if line != "10"}
    if "10" in lines:
        sheet[1, "w9"], sheet[1, "w10"] = f"{lines['10']:.4f}".split(".")
        if sheet[1, "w9"] == "1":
            sheet[1, "w10"] = "000"  # the form asks for 1.000
    if have["roth_distributions"]:
        if have["roth_distributions"] > have["roth_contributions"]:
            raise _no(f"The {who}'s Roth withdrawal is more than the Roth contributions left, so some may be taxed.",
                      "Prepare Form 8606 Part III by hand.")
        part3 = roth_distributions(line19=f"{have['roth_distributions']:.2f}", homebuyer_expenses="0", prior_homebuyer_distributions="0",
                                   roth_contribution_basis=f"{have['roth_contributions']:.2f}", conversion_basis="0", reviewed=True, tax_year=year)
        sheet.update({(2, n): f"{part3['line' + n]:.2f}" for n in ("19", "20", "21", "22", "23")})
    if sheet:
        person, digits = q[who], q[who]["ssn"].replace("-", "")
        sheet[1, "w1"] = f"{person['first'].strip()} {person['last'].strip()}"
        sheet[1, "w2"] = f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"
    conversion = Decimal(done["taxable_conversion"])
    return sheet, sum(have[n] for n in ("distributions", "converted", "roth_distributions")), Decimal(done["taxable_cash"]) + conversion, conversion


def figure_2026(q, income, earned, moved=Decimal(0)):
    """One page of values for each filer's 2026 Form 8606, [] without the entry. `income` has the Form 1040 IRA lines."""
    done = figure(q, {"4b": income["ira_taxable"]}, earned, moved, year=2026, gross=income["ira_distributions"])
    boxes = {"w1": "w_name", "w2": "w_ssn", "w9": "10w", "w10": "10d"}
    return [{(page, boxes.get(key, key)): text for (page, key), text in sheet.items()} for sheet in done["sheets"]] if done else []


def figure(q, retired, earned, moved=Decimal(0), year=2025, gross=None):
    """{"sheets": one Form 8606 for each filer who needs it, "conversion": its taxable part}, or None without the entry.

    `moved` is IRA money rolled over, which Form 8606 leaves out.
    """
    if "ira_basis" not in q:
        return None
    given, filers = q["ira_basis"], [who for who in ("taxpayer", "spouse") if who in q]
    if type(given) is not dict or set(given) != {*filers, "facts"}:
        raise _no("ira_basis needs exactly: " + ", ".join([*filers, "facts"]) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("ira_basis needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Form 8606 by hand.")
    people = [_person(q, who, given[who], year) for who in filers]
    sheets = [sheet for sheet, *_ in people if sheet]
    if not sheets:
        raise _no("ira_basis has nothing for Form 8606.", "Remove the ira_basis entry.")
    put_in = sum(_whole_amount(given[who]["nondeductible"], "nondeductible") for who in filers)
    put_in += sum(_whole_amount(q.get("ira_deduction", {}).get(who, {}).get("contribution", "0"), "contribution") for who in filers)
    if put_in > earned:
        raise _no("The IRA contributions are more than the earned income.")
    taken, taxed = sum(row[1] for row in people), sum(row[2] for row in people)
    if gross is None:
        gross = _whole_amount(q.get("retirement", {}).get("ira", {}).get("gross", "0"), "ira gross")
    gross -= moved
    if taken > gross:
        raise _no(f"ira_basis has ${taken:,.2f} of withdrawals and conversions, more than the IRA gross of ${gross:,.2f}.",
                  "The gross covers every IRA withdrawal and conversion, Roth included. A rollover is not one of them here.")
    wanted = taxed + gross - taken  # anything not on Form 8606 is fully taxable
    if retired["4b"] != wanted:
        raise _no(f"With Form 8606 the taxable IRA amount is ${wanted:,.2f}, not ${retired['4b']:,.2f}.", "Correct the taxable IRA amount.")
    return {"sheets": sheets, "conversion": sum(row[3] for row in people)}
