"""Installment sales of land and other investments on a 2025 or 2026 Form 1040 filing copy: Form 6252 Parts I and II, one for each sale.

`form6252` figures the lines, and line 26 goes to Schedule D line 4 or 11. Sources: f6252--2025.pdf and f6252--2026.pdf (pinned), which carry their
own instructions: a form every year until the last payment, the code on line 1, and when the method can't be used.

Refused rather than guessed: property that was ever depreciated or used in a business (Form 4797), sales to a related party (Part III),
a main home with excluded gain, a price not known by the end of the year, debts over the seller's basis, pledged or disposed
notes, and sales over $5 million, which can owe interest.
"""
from datetime import date, datetime
from decimal import Decimal

from .corporate_filing import mail_problems
from .form6252 import form6252
from .individual_schedules import _no, _whole_amount, header
from .text_fit import too_wide

ENTRY = "installment_sales"
FACTS = ("investment_or_personal_property_never_depreciated", "not_sold_to_a_related_party", "total_price_known_by_the_end_of_the_year_of_sale",
         "not_publicly_traded_securities_or_dealer_sales", "not_a_main_home_collectible_or_small_business_stock",
         "notes_not_pledged_sold_forgiven_or_repossessed", "interest_received_is_entered_as_interest",
         "no_other_capital_gains_or_carried_over_losses_left_out")
FACT_LABELS = (
    "The property was an investment or for personal use, and was never depreciated or used in a business or rental",
    "No buyer was a relative, or a company or trust related to the seller",
    "The total price was known by the end of the year of the sale",
    "Nothing sold was publicly traded, or sold by a dealer in that kind of property",
    "Nothing sold was the main home, a collectible or small business stock",
    "No buyer's note was pledged for a loan, sold, given away, forgiven or settled by taking the property back",
    "Interest from the buyer is entered with the other interest, and is left out here",
    "Other capital gains, and losses carried over from last year, are entered with the other sales")
SALE = ("description", "personal_use", "acquired", "sold", "selling_price", "debts_assumed", "basis", "selling_expenses", "payments_this_year", "payments_earlier")
AMOUNTS = SALE[4:]
SALES, MOST = 5, Decimal(5000000)
LINES = ("5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "20", "21", "22", "23", "24", "25", "26")


def _day(text, where):
    try:
        return datetime.strptime(text, "%m/%d/%Y").date()
    except (TypeError, ValueError):
        raise _no(f"{where} must be a date as MM/DD/YYYY.") from None


def _one(row, where, year):
    sold = _day(row["sold"], f"{where} sold")
    if not date(2004, 10, 22) <= sold <= date(year, 12, 31):
        raise _no(f"{where}: sold must be from October 22, 2004 to December 31, {year}.")
    long = True
    if row["acquired"] != "INHERITED":
        bought = _day(row["acquired"], f"{where} acquired")
        if bought >= sold:
            raise _no(f"{where}: acquired must be before sold.")
        long = (sold.year, sold.month, sold.day) > (bought.year + 1, bought.month, bought.day)
    price, debts, basis, costs, now, earlier = (_whole_amount(row[name], f"{where} {name}") for name in AMOUNTS)
    this_year = sold.year == year
    if price <= basis + costs:
        raise _no(f"{where} has no gain, so the installment method can't be used.", "Report the whole sale in the year it was made.")
    if debts > basis + costs:
        raise _no(f"{where}: debts_assumed are more than the basis and selling expenses, which is not figured here.", "Prepare Form 6252 by hand.")
    if this_year and earlier:
        raise _no(f"{where} was sold in {year}, so payments_earlier must be 0.")
    if now + earlier > price - debts:
        raise _no(f"{where}: the payments are more than the contract price, ${price - debts:,.2f}.", "Leave out interest.")
    if this_year and now == price - debts:
        raise _no(f"{where} was paid in full in {year}, so it is not an installment sale.", "Enter it with the other sales.")
    text = lambda amount: f"{amount:.2f}"
    return form6252(kind="capital_long" if long else "capital_short", year_of_sale=this_year, line5=text(price), line6=text(debts), line8=text(basis),
                    line11=text(costs), line21=text(now), line23=text(earlier), tax_year=year), price


def figure(q, year=2025):
    """{"short", "long", "forms"}, or None without the entry."""
    if ENTRY not in q:
        return None
    given = q[ENTRY]
    rows = given.get("sales") if type(given) is dict else None
    if type(rows) is not list or not 1 <= len(rows) <= SALES or set(given) != {"sales", "facts"} or any(type(row) is not dict or set(row) != set(SALE) for row in rows):
        raise _no(f"installment_sales needs facts, and one to {SALES} sales with: " + ", ".join(SALE) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("installment_sales needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Form 6252 by hand.")
    names = {f"installment sale {n} description": row["description"] for n, row in enumerate(rows, 1)}
    problems = [f"{label} is missing" for label, name in names.items() if not isinstance(name, str) or not name.strip()]
    problems += mail_problems(None, names) + too_wide([(label, name, 400) for label, name in names.items()], 10)
    problems += [f"installment sale {n} personal_use must be true or false" for n, row in enumerate(rows, 1) if type(row["personal_use"]) is not bool]
    if problems:
        raise _no("; ".join(problems) + ".")
    done = [_one(row, f"installment sale {n}", year) for n, row in enumerate(rows, 1)]
    if sum(price for _, price in done) > MOST:
        raise _no("Installment sales over $5,000,000 in all can owe interest on the tax put off.", "Prepare this return by hand.")
    forms = [one for one, _ in done]
    total = lambda kind: sum((Decimal(one["lines"]["26"]) for one in forms if one["kind"] == kind), Decimal(0))
    return {"short": total("capital_short"), "long": total("capital_long"), "forms": forms}


def print_values(q, done, year=2025):
    name, ssn = header(q)
    return [{(1, "w_name" if year == 2026 else "w1"): name, (1, "w_ssn" if year == 2026 else "w2"): ssn, (1, "w3"): f"{2 if row['personal_use'] else 4} {row['description'].strip()}", (1, "w4"): row["acquired"],
             (1, "w5"): row["sold"], (1, "cb2"): "X", (1, "cb3"): "X", (1, "19"): one["lines"]["19"],
             **{(1, line): f"{Decimal(one['lines'][line]):.2f}" for line in LINES}} for row, one in zip(q[ENTRY]["sales"], done["forms"])]
