"""The qualified business income deduction on a 2025 Form 1040 filing copy: Form 8995, or Form 8995-A and its Schedule A.

It comes from the one business, from section 199A dividends (Form 1099-DIV box 5, part of the ordinary dividends) or from both.

Form 8995 stops at $197,300 of taxable income ($394,600 on a joint return). Above that the deduction is limited by the
business's W-2 wages and property, phased in over the next $50,000 ($100,000), and a specified service business loses it
over the same range. `form8995a` figures the lines; this module checks the entry and fills the forms.
Sources: f8995a--2025.pdf and f8995aa--2025.pdf; the 2025 instructions, read as a stored web copy on 2027-01-01
(W-2 wages, the ten-year depreciable period, who files Schedule A).

Refused rather than guessed: a business loss, which needs Schedule C (Form 8995-A); aggregation; cooperative patrons
and publicly traded partnership income.
"""
from decimal import Decimal

from .individual_schedules import _no, _whole_amount, header

FACTS = ("wages_reported_to_social_security_on_time", "no_aggregation_with_another_business", "not_a_cooperative_patron",
         "no_publicly_traded_partnership_income")
LINES_8995 = ("10", "11", "12", "13", "14", "15")
ENTRY = {"specified_service", "w2_wages", "property_basis", "facts"}


def inputs(q, trade):
    """The entry as `form8995a` trade arguments, {} without it."""
    if "business_deduction" not in q:
        return {}
    if not trade:
        raise _no("business_deduction is given but there is no business.", "Remove the business_deduction entry.")
    given = q["business_deduction"]
    if type(given) is not dict or set(given) != ENTRY:
        raise _no("business_deduction needs exactly: " + ", ".join(sorted(ENTRY)) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("business_deduction needs these facts true: " + ", ".join(wrong or FACTS) + ".",
                  "Otherwise prepare Form 8995-A by hand.")
    if type(given["specified_service"]) is not bool:
        raise _no("business_deduction specified_service must be true or false.")
    wages, basis = (_whole_amount(given[name], f"business_deduction {name}") for name in ("w2_wages", "property_basis"))
    if wages and not Decimal(str(q["business"]["expenses"].get("26", "0"))):
        raise _no("business_deduction w2_wages is given but the business has no wages on Schedule C line 26.",
                  "Enter the wages there too, or enter 0. The owner's own W-2 doesn't count.")
    return {"w2": f"{wages:.2f}", "ubia": f"{basis:.2f}", "sstb": given["specified_service"]}


def dividends(income, engine):
    """The `form1040_from_data` qbi argument with the section 199A dividends added, {} without any deduction."""
    special = income["section_199a_dividends"]
    if special + income["qualified_dividends"] > income["dividends"]:
        raise _no("section_199a_dividends and qualified dividends together can't be more than dividends.",
                  "Copy boxes 1a, 1b and 5 of each Form 1099-DIV again.")
    if not special:
        return {}
    return {"qbi": {"trades": [], **engine.get("qbi", {}), "reit_ptp": f"{special:.2f}"}}


def check(q, trade, qbi):
    """Refuses a figured deduction that doesn't match the entry or needs a form not printed."""
    if qbi["form"] == "8995":
        if "business_deduction" in q:
            raise _no("business_deduction is only for taxable income over $197,300, or $394,600 on a joint return.",
                      "Remove the business_deduction entry.")
        return
    if not trade:
        return
    if "business_deduction" not in q:
        raise _no("With this income the business deduction needs Form 8995-A.", "Add the business_deduction entry.")
    if trade["profit"] - trade["adjustments"] < 0 and not _shut_out(qbi):
        raise _no("With this income a business loss needs Schedule C (Form 8995-A), which is not printed.",
                  "Prepare the return by hand.")


def _shut_out(qbi):
    """True for a specified service business over the phase-in range: it has no deduction and files no form."""
    part = qbi["schedule_a"][0] if qbi["schedule_a"] else None
    return bool(part) and not Decimal(part["10"])


def print_values(q, trade, qbi, name="", tin=""):
    """{form: values} for the deduction; {} for a specified service business that gets none."""
    top = dict(zip(((1, "w1"), (1, "w2")), header(q)))
    if qbi["form"] == "8995":
        lines = {str(k): v for k, v in qbi["line_candidates"].items()}
        shown = LINES_8995
        if trade:
            top.update({(1, "w3"): name, (1, "w4"): tin, (1, "w5"): lines["2"], (1, "16"): lines["16"].lstrip("-")})  # the form prints the parentheses
            shown += ("2", "4", "5")
        if Decimal(lines["6"]):
            shown += ("6", "8", "9")
        return {"8995": {**top, **{(1, line): lines[line] for line in shown}}}
    total, out_of_range = qbi["lines"], _shut_out(qbi)
    special = Decimal(total["28"])
    if out_of_range and not special:
        return {}
    sheet = {**top, **{(2, line): total[line] for line in ("27", "32", "33", "34", "35", "36", "37", "39")}}
    if special:
        sheet.update({(2, line): total[line] for line in ("28", "30", "31")})
    if not trade or out_of_range:
        return {"8995a": sheet}
    part2, part = qbi["components"][0], qbi["schedule_a"][0]
    sheet.update({(1, "w3"): name, (1, "w4"): tin, (1, "16"): total["16"],
                  **{(1, line): part2[line] for line in ("2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "13", "15")}})
    if qbi["part_iii"]:
        lines = qbi["part_iii"][0]["lines"]
        sheet.update({(2, line): value for line, value in lines.items()})
        sheet[2, "24"] = f"{Decimal(lines['24'].rstrip('%')):.4f}"  # the form prints the percent sign
        sheet[1, "12"] = part2["12"]
    out = {"8995a": sheet}
    if part:
        sheet[1, "cb1"] = "X"
        given, over = q["business_deduction"], Decimal(total["33"]) - Decimal(qbi["threshold"])
        out["8995aa"] = {
            **top, (1, "w3"): name, (1, "1b"): tin, (1, "2.A"): f"{trade['profit'] - trade['adjustments']:.2f}",
            (1, "3.A"): f"{Decimal(given['w2_wages']):.2f}", (1, "4.A"): f"{Decimal(given['property_basis']):.2f}",
            (1, "5"): total["33"], (1, "6"): qbi["threshold"], (1, "7"): f"{over:.2f}", (1, "8"): qbi["phase_in_range"],
            (1, "9"): part["9"], (1, "10"): f"{Decimal(part['10']) * 100:.4f}",
            **{(1, line + ".A"): part[line] for line in ("11", "12", "13")}}
    return out
