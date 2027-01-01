"""Other ordinary income, tax-exempt interest and IRS identity PINs on a 2025 Form 1040 filing copy.

`other_income` fills Schedule 1 lines 1, 7, 8b, 8g, 8h and 8i; `tax_exempt` fills Form 1040 line 2a, which makes more social
security taxable and counts as investment income for the earned income credit. Sources: f1040--2025.pdf and
f1040s1--2025.pdf. The preparer figures the taxable state refund, because the worksheet needs the 2024 return.
"""
import re
from decimal import Decimal

from .individual_schedules import _no, _whole_amount

LINES = {"taxable_state_refund": "1", "unemployment": "7", "gambling_winnings": "8b", "alaska_dividends": "8g",
         "jury_duty_pay": "8h", "prizes": "8i"}
FACTS = ("taxable_state_refund_figured_with_the_worksheet", "no_unemployment_repaid", "jury_pay_kept")
TAX_EXEMPT_FACTS = ("none_from_private_activity_bonds",)
PIN_BOXES = {"taxpayer": "w9", "spouse": "w11"}  # Form 1040 page 2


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
