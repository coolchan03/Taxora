"""One swap of investment land for other land on a 2025 or 2026 Form 1040 filing copy: Form 8824 Parts I and III.

`form8824_part3.part3` figures the lines, and a taxed gain (line 22) goes to Schedule D line 4 or 11. Sources: f8824--2025.pdf and
f8824--2026.pdf (pinned); the 2025 and 2026 Instructions for Form 8824, read as stored web copies on 2027-01-02: lines 1 and 2 (the address and
type), 5 (45 days; the date received when that comes sooner), 6 (180 days or the due date of the return), 15 and 18 (net liabilities and amounts paid).

Refused rather than guessed: anything but land on either side (Form 4797 and lines 25a to 25c), a related party (Part II), other property in the
swap, cash both paid and received (a statement replaces lines 12 to 18), and money received on a swap that ends the next year (installment method).
"""
from datetime import timedelta
from decimal import Decimal

from .corporate_filing import mail_problems
from .form8824_part3 import part3
from .individual_installment import _day
from .individual_schedules import _no, _whole_amount, header
from .text_fit import too_wide

ENTRY = "land_exchange"
FACTS = ("both_are_land_held_for_investment_and_never_depreciated", "both_are_in_the_united_states_and_neither_was_a_home",
         "not_with_a_related_party", "nothing_but_land_cash_and_debt_changed_hands", "an_intermediary_held_any_money_until_the_swap_was_done",
         "land_identified_in_writing_and_received_by_the_due_date_of_this_return", "the_only_exchange_this_year")
FACT_LABELS = (
    "Both properties are land held as an investment, without buildings, and the land given up was never depreciated",
    "Both are in the United States, and neither was ever used as a home",
    "No relative, or company or trust related to the filers, was on either side, directly or through someone else",
    "Nothing but land, cash and debt changed hands",
    "The filers could not get at any sale money before the swap was finished; an intermediary held it, or the swap was direct",
    "The new land was named in writing in time, and received by the due date of this return with any extension",
    "There was no other exchange this year")
TEXT = ("gave_up", "received")
DATES = ("acquired", "transferred", "identified", "received_on")
AMOUNTS = ("basis", "value_received", "cash_received", "cash_paid", "debt_given_up", "debt_taken_on", "exchange_costs")
LINES = tuple(str(n) for n in range(15, 26) if n != 21)
FIELDS = (("gave_up", "Land given up: what and where"), ("received", "Land received: what and where"), ("acquired", "Date the old land was acquired"),
          ("transferred", "Date the old land was given up"), ("identified", "Date the new land was named in writing"), ("received_on", "Date the new land was received"),
          ("basis", "Cost or other basis of the old land"), ("value_received", "Fair market value of the new land"), ("cash_received", "Cash received"),
          ("cash_paid", "Cash paid to the other side"), ("debt_given_up", "Debt on the old land that the other side took over"),
          ("debt_taken_on", "Debt on the new land that the filers took over"), ("exchange_costs", "Costs of the exchange"))


def figure(q, year=2025):
    """{"short", "long", "lines"}: the gain taxed now and the lines of Part III, or None without the entry."""
    if ENTRY not in q:
        return None
    given = q[ENTRY]
    if type(given) is not dict or set(given) != {*TEXT, *DATES, *AMOUNTS, "facts"}:
        raise _no("land_exchange needs exactly: " + ", ".join((*TEXT, *DATES, *AMOUNTS)) + ", facts.")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("land_exchange needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Form 8824 by hand.")
    names = {f"land_exchange {name}": given[name] for name in TEXT}
    problems = [f"{label} is missing" for label, text in names.items() if not isinstance(text, str) or not text.strip()]
    if not problems:
        problems = mail_problems(None, names) + too_wide([(label, text, 500) for label, text in names.items()], 10)
    if problems:
        raise _no("; ".join(problems) + ".")
    bought, gone, named, came = (_day(given[name], f"land_exchange {name}") for name in DATES)
    if gone.year != year:
        raise _no(f"land_exchange transferred must be in {year}. Form 8824 goes with the return for the year the old land was given up.")
    if bought >= gone:
        raise _no("land_exchange acquired must be before transferred.")
    if came < gone:
        raise _no("land_exchange received_on is before transferred. An exchange that starts with the new land is not figured here.", "Prepare Form 8824 by hand.")
    if came > gone + timedelta(days=180):
        raise _no("The new land was received more than 180 days after the old land was given up, so this is a sale.", "Enter it with the other sales.")
    if not gone <= named <= min(came, gone + timedelta(days=45)):
        raise _no("land_exchange identified must be within 45 days after transferred, and no later than received_on.",
                  "If the new land came sooner, use the date it was received.")
    amounts = {name: _whole_amount(given[name], f"land_exchange {name}") for name in AMOUNTS}
    if not amounts["value_received"]:
        raise _no("land_exchange value_received must be more than zero.")
    if amounts["cash_received"] and amounts["cash_paid"]:
        raise _no("land_exchange has cash both paid and received, which needs a statement instead of lines 12 to 18.", "Prepare Form 8824 by hand.")
    text = {name: f"{value:.2f}" for name, value in amounts.items()}
    done = part3(basis_like_kind_given=text["basis"], fmv_like_kind_received=text["value_received"], cash_received=text["cash_received"],
                 cash_paid=text["cash_paid"], liabilities_assumed_by_other=text["debt_given_up"], liabilities_assumed_by_you=text["debt_taken_on"],
                 exchange_expenses=text["exchange_costs"], line22_character="capital", reviewed=True, tax_year=year)["lines"]
    gain = Decimal(done["22"])
    if gain and came.year != year:
        raise _no(f"Money or debt relief on an exchange that ends after {year} falls under the installment method, which is not figured here.", "Prepare Forms 8824 and 6252 by hand.")
    long = (gone.year, gone.month, gone.day) > (bought.year + 1, bought.month, bought.day)
    return {"short": Decimal(0) if long else gain, "long": gain if long else Decimal(0), "lines": done}


def with_installments(monthly, swap):
    """The gains for Schedule D lines 4 and 11 from both forms, or None when neither has any."""
    if not swap or not swap["short"] + swap["long"]:
        return monthly
    if not monthly:
        return {"short": swap["short"], "long": swap["long"], "forms": []}
    return {**monthly, **{kind: monthly[kind] + swap[kind] for kind in ("short", "long")}}


def print_values(q, done, year=2025):
    given, late = q[ENTRY], year == 2026
    name, ssn = header(q)
    out = {(page, box): text for page in (1, 2) for box, text in ((("w_name", name), ("w_ssn", ssn)) if late else (("w1", name), ("w2", ssn)))}
    out.update({(1, "1" if late else "w3"): given["gave_up"].strip(), (1, "2" if late else "w5"): given["received"].strip(),
                (1, "7.no" if late else "cb2"): "X"})
    out.update({(1, line): given[key] for line, key in zip("3456", DATES)})
    out.update({(2, line): done["lines"][line] for line in LINES})
    return out
