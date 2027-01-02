"""Farm land rented for a share of the crops or livestock on a 2025 or 2026 Form 1040 filing copy: Form 4835 and Schedule E Part V.

`farm_rental_4835` adds the lines. Line 32 goes to Schedule E line 40 and line 7 to line 42; the income owes no self-employment tax. Sources:
f4835--2025.pdf, which carries its own instructions (who uses the form, line A, lines 1 to 6), and f4835--2026.pdf, both pinned.

It counts as passive rental income: net investment income, and investment income for the earned income credit.

Refused rather than guessed: a loss (Forms 8582 and 6198), a loss carried over, rentals or a Schedule K-1 beside it (one passive loss limit
covers them all), depreciation, car costs and conservation costs, cooperative distributions, Conservation Reserve payments, putting off crop
insurance, and a rental that is a business for the qualified business income deduction. Averaging (Schedule J) is a choice, and is not offered.
"""
import re
from decimal import Decimal

from .corporate_filing import mail_problems
from .farm_rental_4835 import expense_lines as printed_expense_lines, farm_rental_4835
from .individual_farm import EXPENSE_LABELS as FARM_EXPENSES
from .individual_schedules import _no, _whole_amount, header
from .text_fit import too_wide

ENTRY = "farm_rental"
FACTS = ("rent_was_a_share_of_crops_or_livestock_not_cash", "filers_did_not_materially_participate",
         "no_depreciation_car_or_conservation_costs_to_deduct", "no_cooperative_distributions_or_conservation_reserve_payments",
         "no_crop_insurance_put_off_to_next_year", "no_loss_carried_over_and_no_other_passive_losses",
         "not_a_trade_or_business_for_the_qualified_business_deduction")
FACT_LABELS = ("The rent was a share of the crops or livestock, not a flat amount of cash",
               "No filer materially participated in running the farm",
               "There is no depreciation, car or truck cost, or soil and water conservation cost to deduct",
               "No cooperative distributions and no Conservation Reserve payments are part of this income",
               "No crop insurance or disaster payment is being put off to next year",
               "No passive loss is carried over from an earlier year, and there is no other passive loss this year",
               "The rental is not a trade or business for the qualified business income deduction")
REQUIRED = {"actively_participated", "income", "expenses", "other_expenses", "facts"}
INCOME_LABELS = {"1": "Livestock, produce, grains and other crops received as rent", "3a": "Agricultural program payments",
                 "3b": "Taxable part of the program payments", "4a": "Commodity Credit Corporation (CCC) loans reported under election",
                 "4b": "CCC loans forfeited", "4c": "Taxable part of the forfeited CCC loans", "5a": "Crop insurance and disaster payments received this year",
                 "5b": "Taxable part of the crop insurance", "5d": "Crop insurance put off from last year",
                 "6": "Other income, such as fuel tax credits and refunds"}
INCOME, PAIRS = tuple(INCOME_LABELS), (("3a", "3b"), ("4b", "4c"), ("5a", "5b"))
# Form 4835 line: the Schedule F line for the same cost.
_SAME = {"9": "11", "11": "13", "13": "15", "14": "16", "15": "17", "16": "18", "17": "19", "18": "20", "19a": "21a", "19b": "21b", "19c": "21c",
         "20": "22", "21": "23", "22a": "24a", "22b": "24b", "23": "25", "24": "26", "25": "27", "26": "28", "27": "29", "28": "30", "29": "31"}
EXPENSE_LABELS = {line: FARM_EXPENSES[other] for line, other in _SAME.items()}
ROWS, NAME_WIDTH = 7, 118
BESIDE = ("rentals", "k1_income")
ZERO = Decimal("0.00")
# {what: (2025 key, 2026 key)}
BOXES = {"name": ("w1", "w_name"), "ssn": ("w2", "w_ssn"), "ein": ("w3", "ein"), True: ("cb1", "A.yes"), False: ("cb2", "A.no")}


def expense_lines(year):
    """The lines taken: the other expenses have their own rows, and 2026 line 19b is vehicle loan interest."""
    return tuple(line for line in printed_expense_lines(year) if line in _SAME and not (year == 2026 and line == "19b"))


def check_beside(q):
    """Before anything else, so the reason given is the farm rental."""
    beside = [name for name in BESIDE if name in q]
    if ENTRY in q and beside:
        raise _no("A farm rental is not figured together with: " + ", ".join(beside) + ".", "Prepare this return by hand.")


def _check(given, year):
    if type(given) is not dict or REQUIRED - set(given) or set(given) - REQUIRED - {"ein"}:
        raise _no("farm_rental needs: " + ", ".join(sorted(REQUIRED)) + "; with an ein if there is one.")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("A filing copy needs these farm_rental facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Form 4835 by hand.")
    if type(given["actively_participated"]) is not bool:
        raise _no("farm_rental actively_participated must be true or false.")
    for part, lines in (("income", INCOME), ("expenses", expense_lines(year))):
        if type(given[part]) is not dict or set(given[part]) - set(lines):
            raise _no(f"farm_rental {part} takes only Form 4835 lines " + ", ".join(lines) + ".", "Lines left out here need a form that is not printed.")
    others = given["other_expenses"]
    if type(others) is not list or len(others) > ROWS or any(type(row) is not dict or set(row) != {"name", "amount"}
                                                             or not isinstance(row["name"], str) or not row["name"].strip() for row in others):
        raise _no(f"farm_rental other_expenses is a list of at most {ROWS} rows with name and amount.")
    if "ein" in given and (not isinstance(given["ein"], str) or not re.fullmatch(r"\d{2}-?\d{7}", given["ein"])):
        raise _no("farm_rental ein must have nine digits, or be left out.")
    text = [(f"farm_rental other expense {n}", row["name"], NAME_WIDTH) for n, row in enumerate(others, 1)]
    problems = mail_problems(None, {label: value for label, value, _ in text}) + too_wide(text, 9)
    if problems:
        raise _no("; ".join(problems) + ".")


def figure(q, year=2025):
    """What the rental modules return ("net", "most_amt", "form8582"), with the printed amounts, or None without the entry."""
    if ENTRY not in q:
        return None
    given = q[ENTRY]
    _check(given, year)
    taken = {line: _whole_amount(value, f"farm_rental income line {line}") for line, value in given["income"].items()}
    for gross, taxable in PAIRS:
        if taken.get(taxable, ZERO) > taken.get(gross, ZERO):
            raise _no(f"farm_rental income line {taxable} can't be more than line {gross}.")
    spent = {line: _whole_amount(value, f"farm_rental expenses line {line}") for line, value in given["expenses"].items()}
    spent.update({f"30{letter}": _whole_amount(row["amount"], f"farm_rental {row['name'].strip()}") for letter, row in zip("abcdefg", given["other_expenses"])})
    text = lambda amounts: {line: f"{value:.2f}" for line, value in amounts.items()}
    done = farm_rental_4835(income=text({line: v for line, v in taken.items() if line not in ("3a", "4b", "5a")}), expenses=text(spent), tax_year=year)
    net = Decimal(done["line32"])
    if net <= 0:
        raise _no(f"Form 4835 line 32 is {net:,.2f}. Only a farm rental with a profit is figured here.", "Prepare Forms 4835 and 8582 by hand.")
    return {"net": net, "most_amt": ZERO, "form8582": None, "gross": done["line7"],
            "amounts": {**taken, **spent, **{line: Decimal(done["line" + line]) for line in ("7", "31", "32")}}}


def form_4835(q, done, year):
    """{(page, map key): text}"""
    given, late = q[ENTRY], year == 2026
    name, ssn = header(q)
    out = {(1, BOXES["name"][late]): name, (1, BOXES["ssn"][late]): ssn, (1, BOXES[given["actively_participated"]][late]): "X"}
    if given.get("ein"):
        out[1, BOXES["ein"][late]] = given["ein"].replace("-", "")
    for n, row in enumerate(given["other_expenses"]):
        out[1, f"30{'abcdefg'[n]}.text" if late else f"w{4 + n}"] = row["name"].strip()
    out.update({(1, line): f"{value:.2f}" for line, value in done["amounts"].items() if value or line == "31"})
    return out


def schedule_e(q, done, year):
    """Schedule E lines 40 to 42, with no other part filled in."""
    page = 3 if year == 2026 else 2
    out = {(page, "40"): f"{done['net']:.2f}", (page, "41"): f"{done['net']:.2f}", (page, "42"): done["gross"]}
    if year == 2026:
        return out                                            # the caller adds the name and number
    name, ssn = header(q)
    return {**out, **{(n, box): text for n in (1, 2) for box, text in (("w1", name), ("w2", ssn))}}
