"""Other ordinary income, tax-exempt interest, a small foreign tax credit, IRS identity PINs and direct deposit on a Form 1040
filing copy. A 2026 copy takes them all.

`other_income` fills Schedule 1 lines 1, 7, 8b, 8g, 8h and 8i; `tax_exempt` fills Form 1040 line 2a, which makes more social
security taxable and counts as investment income for the earned income credit. Sources: f1040--2025.pdf and
f1040s1--2025.pdf. The preparer figures the taxable state refund, because the worksheet needs the 2024 return.

`foreign_tax` is the election to claim the foreign tax credit without Form 1116. Its conditions come from i1116--2025.pdf, read
as a stored web copy on 2027-01-01, and its dollar limits from section 904(j), which are not adjusted each year; the regular tax it can't exceed is line 20 of f1116--2025.pdf (pinned).
"""
import re
from decimal import Decimal

from .form1045 import _ACCOUNT as ACCOUNT, _ROUTING as ROUTING
from .individual_schedules import _no, _whole_amount

LINES = {"taxable_state_refund": "1", "unemployment": "7", "gambling_winnings": "8b", "alaska_dividends": "8g",
         "jury_duty_pay": "8h", "prizes": "8i"}
FACTS = ("taxable_state_refund_figured_with_the_worksheet", "no_unemployment_repaid", "jury_pay_kept")
TAX_EXEMPT_FACTS = ("none_from_private_activity_bonds",)
FOREIGN_TAX_FACTS = ("all_on_forms_1099_int_and_1099_div", "no_other_foreign_income", "shares_held_at_least_16_days",
                     "owed_to_a_country_the_credit_allows", "not_deducted_on_schedule_a")
PIN_BOXES = {"taxpayer": "w9", "spouse": "w11"}  # Form 1040 page 2, in both years
DEPOSIT_BOXES = {2025: {"checking": "cb16", "savings": "cb17"}, 2026: {"checking": "cb15", "savings": "cb16"}}


def _facts(given, facts, what):
    wrong = [fact for fact in facts if type(given) is not dict or given.get(fact) is not True]
    if wrong or set(given) != set(facts):
        raise _no(f"{what} needs these facts true: " + ", ".join(wrong or facts) + ".", "Otherwise prepare the return by hand.")


def figure(q):
    """{Schedule 1 line: Decimal}, {} without the entry."""
    if "other_income" not in q:
        return {}
    given = q["other_income"]
    if type(given) is not dict or set(given) - {*LINES, "facts"}:
        raise _no("other_income takes only: " + ", ".join([*LINES, "facts"]) + ".")
    _facts(given.get("facts"), FACTS, "other_income")
    amounts = {LINES[name]: _whole_amount(given[name], f"other_income {name}") for name in LINES if name in given}
    found = {line: amount for line, amount in amounts.items() if amount}
    if not found:
        raise _no("other_income needs at least one amount.", "Remove the other_income entry.")
    return found


def tax_exempt(q):
    """Form 1040 line 2a."""
    given = q.get("tax_exempt")
    if (given is not None) != q["confirm"]["tax_exempt_interest"]:
        raise _no("confirm tax_exempt_interest must be true exactly when tax_exempt is given.")
    if given is None:
        return Decimal(0)
    if type(given) is not dict or set(given) != {"interest", "facts"}:
        raise _no("tax_exempt needs exactly: facts, interest.")
    _facts(given["facts"], TAX_EXEMPT_FACTS, "tax_exempt")
    amount = _whole_amount(given["interest"], "tax_exempt interest")
    if not amount:
        raise _no("tax_exempt interest must be more than zero.", "Remove the tax_exempt entry.")
    return amount


def foreign_tax(q, income, regular_tax):
    """Schedule 3 line 1, zero without the entry. `regular_tax` is Form 1040 line 16 plus Schedule 2 line 1z."""
    if "foreign_tax" not in q:
        return Decimal(0)
    given = q["foreign_tax"]
    if type(given) is not dict or set(given) != {"tax_paid", "facts"}:
        raise _no("foreign_tax needs exactly: facts, tax_paid.")
    _facts(given["facts"], FOREIGN_TAX_FACTS, "foreign_tax")
    paid, most = _whole_amount(given["tax_paid"], "foreign_tax tax_paid"), 600 if "spouse" in q else 300
    if not paid:
        raise _no("foreign_tax tax_paid must be more than zero.", "Remove the foreign_tax entry.")
    if paid > most:
        raise _no(f"Foreign tax over ${most} needs Form 1116, which is not printed here.", "Prepare Form 1116 by hand.")
    if not income["interest"] + income["dividends"]:
        raise _no("foreign_tax needs the interest or dividends it was paid on.", "Enter them as income.")
    return min(paid, regular_tax)


def sheet_values(found):
    """Schedule 1 page 1 print values, without line 10."""
    eights = [amount for line, amount in found.items() if line.startswith("8")]
    lines = {**found, **({"9": sum(eights)} if eights else {})}
    return {(1, line): f"{amount:.2f}" for line, amount in lines.items()}


def pin_values(q):
    """The identity protection PIN boxes on Form 1040 page 2."""
    given = q.get("identity_pins")
    if (given is not None) != q["confirm"]["identity_protection_pin"]:
        raise _no("confirm identity_protection_pin must be true exactly when identity_pins is given.")
    if given is None:
        return {}
    if type(given) is not dict or not given or any(who not in PIN_BOXES or who not in q for who in given):
        raise _no("identity_pins takes taxpayer, and spouse on a joint return.")
    if any(type(pin) is not str or not re.fullmatch(r"\d{6}", pin) for pin in given.values()):
        raise _no("identity_pins must each be the six digits in the IRS notice.")
    return {(2, PIN_BOXES[who]): pin for who, pin in given.items()}


def direct_deposit(q, lines, year=2025):
    """Lines 35b to 35d, {} without the entry. The lines may be left blank."""
    if "direct_deposit" not in q:
        return {}
    given, parts = q["direct_deposit"], ("routing_number", "account_number", "account_type")
    if type(given) is not dict or set(given) != set(parts):
        raise _no("direct_deposit needs exactly: " + ", ".join(parts) + ".")
    if not Decimal(lines["35a"]):
        raise _no("direct_deposit is given but there is no refund.", "Remove direct_deposit.")
    for name, pattern, rule in (("routing_number", ROUTING, "a 9-digit bank routing number"),
                                ("account_number", ACCOUNT, "1 to 17 letters, digits or dashes, without spaces"),
                                ("account_type", re.compile("checking|savings"), "checking or savings")):
        if type(given[name]) is not str or not pattern.fullmatch(given[name]):
            raise _no(f"direct_deposit {name} must be {rule}.")
    digits = [int(d) for d in given["routing_number"]]
    if sum(d * w for d, w in zip(digits, (3, 7, 1) * 3)) % 10:  # the bank routing number's check digit
        raise _no("direct_deposit routing_number has a wrong digit.", "Copy it again from a check or the bank.")
    return {(2, "w3"): given["routing_number"], (2, "w4"): given["account_number"],
            (2, DEPOSIT_BOXES[year][given["account_type"]]): "X"}
