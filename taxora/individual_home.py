"""The home office of the one sole proprietorship on a Form 1040 filing copy: Schedule C line 30.

`home_office` is the simplified method: the Simplified Method Worksheet in the 2025 Instructions for Schedule C
(https://www.irs.gov/pub/irs-prior/i1040sc--2025.pdf) and Publication 587 (2025). `home_expenses` is actual expenses:
`form8829_home_office` figures Form 8829 (f8829--2025.pdf), and this module checks the entries against the 2025
Instructions for Form 8829 (https://www.irs.gov/pub/irs-prior/i8829--2025.pdf). The instructions and the publication
were read as stored web copies on 2027-01-01, not downloaded here (KNOWN_ISSUES.md). A 2026 return takes the
simplified method too: i1040sc--2026.pdf, read as a stored web copy, has the same rate, limit and worksheet. For
actual expenses it takes f8829--2026.pdf, which has the same lines.

Actual expenses only with the standard deduction: then all mortgage interest and real estate taxes go on lines 16
and 17, and lines 10 and 11 stay blank. Itemizing splits them with Schedule A, which is refused. Also refused: an
owned home first used for business before May 13, 1993 or in the return's year (Form 4562), daycare, casualty losses, and home
improvements (a separate statement).
"""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .form8829_home_office import home_office as figure_8829
from .individual_schedules import _no, _whole_amount

ENTRIES = {"home_office", "home_expenses"}
_COMMON = ("regular_and_exclusive_business_use", "main_place_of_business_or_meets_clients_there",
           "only_home_and_only_business_using_it", "not_daycare_or_rental", "no_sale_of_business_assets")
SIMPLE_FACTS = (*_COMMON, "same_area_every_month_used")
FACTS = (*_COMMON, "used_through_the_end_of_2025", "no_casualty_loss_or_home_improvement",
         "mortgage_only_to_buy_build_or_improve")
FACTS_2026 = tuple(fact.replace("2025", "2026") for fact in FACTS)
SIMPLE = {"home_square_feet", "office_square_feet", "months_used", "gross_income_from_home", "facts"}
ACTUAL = {"home_square_feet", "office_square_feet", "first_used", "owns_home", "gross_income_from_home", "indirect",
          "direct", "carryover_operating", "carryover_depreciation", "home_basis", "land_value", "facts"}
RATE, LIMIT = 5, 300  # dollars a square foot, and the most square feet
INDIRECT = ("16", "17", "18", "19", "20", "21", "22")
DIRECT = ("18", "20", "21", "22")
# Form 8829 boxes for the indirect column; the direct column and every total use the line number.
INDIRECT_BOXES = dict(zip(INDIRECT, ("w8", "w9", "w10", "w11", "w12", "w13", "w14")))
TOTALS = ("1", "2", "3", "7", "8", "15", "24", "26", "27", "28", "32", "33", "34", "36", "43", "44")
WHEN_ANY = ("25", "30", "31", "37", "38", "39", "40", "41", "42")


def _facts(facts, names, what):
    wrong = [fact for fact in names if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(names):
        raise _no(f"{what} needs these facts true: " + ", ".join(wrong or names) + ".",
                  "Otherwise figure the deduction by hand.")


def _area(given, entry):
    for name in ("home_square_feet", "office_square_feet"):
        if type(given[name]) is not int or not 1 <= given[name] <= 999999:
            raise _no(f"business {entry} {name} must be a whole number from 1 to 999999.")
    if given["office_square_feet"] > given["home_square_feet"]:
        raise _no("The home office is larger than the home.")


def _income(given, entry, before):
    income = _whole_amount(given["gross_income_from_home"], f"business {entry} gross_income_from_home")
    if income > Decimal(before["line7"]):
        raise _no(f"business {entry} gross_income_from_home is more than Schedule C line 7.")
    return income


def simplified(given, before):
    """Line 30 by the Simplified Method Worksheet; `before` is Schedule C without a home office."""
    if type(given) is not dict or set(given) != SIMPLE:
        raise _no("business home_office needs exactly: " + ", ".join(sorted(SIMPLE)) + ".")
    _facts(given["facts"], SIMPLE_FACTS, "The simplified home office method")
    _area(given, "home_office")
    if type(given["months_used"]) is not int or not 1 <= given["months_used"] <= 12:
        raise _no("business home_office months_used must be a whole number from 1 to 12.")
    income = _income(given, "home_office", before)
    # Line 2 is the average of the monthly areas, each at most 300; a month under 15 days counts as zero.
    amount = Decimal(RATE * min(given["office_square_feet"], LIMIT) * given["months_used"]) / 12
    limit = max(income - Decimal(before["line28"]), Decimal(0))
    return min(amount, limit).quantize(Decimal("0.01"), ROUND_HALF_UP)


def _lines(given, column, allowed):
    lines = given[column]
    if type(lines) is not dict or set(lines) - set(allowed):
        raise _no(f"business home_expenses {column} takes only Form 8829 lines " + ", ".join(allowed) + ".")
    return {line: f"{_whole_amount(value, f'home_expenses {column} line {line}'):.2f}" for line, value in lines.items()}


def actual(q, given, before, year=2025):
    """Every Form 8829 line, with the entered columns under "direct" and "indirect"."""
    if type(given) is not dict or set(given) != ACTUAL:
        raise _no("business home_expenses needs exactly: " + ", ".join(sorted(ACTUAL)) + ".")
    _facts(given["facts"], FACTS if year == 2025 else FACTS_2026, "Form 8829")
    if "itemized" in q:
        raise _no("With itemized deductions, Form 8829 shares mortgage interest and taxes with Schedule A, which is "
                  "not figured here.", "Use the simplified method, or prepare Form 8829 by hand.")
    _area(given, "home_expenses")
    try:
        first = date.fromisoformat(given["first_used"])
    except (TypeError, ValueError):
        raise _no("business home_expenses first_used must be a date as YYYY-MM-DD.") from None
    if first > date(year, 12, 31):
        raise _no(f"The home was first used for the business after {year}.")
    if type(given["owns_home"]) is not bool:
        raise _no("business home_expenses owns_home must be true or false.")
    indirect, direct = _lines(given, "indirect", INDIRECT), _lines(given, "direct", DIRECT)
    basis, land = (_whole_amount(given[name], f"home_expenses {name}") for name in ("home_basis", "land_value"))
    if land > basis:
        raise _no("The land is worth more than the home_basis it is part of.")
    if given["owns_home"]:
        if not date(1993, 5, 13) <= first <= date(year - 1, 12, 31):
            raise _no(f"An owned home first used for business before May 13, 1993 or in {year} needs other depreciation "
                      "percentages or Form 4562.", "Prepare Form 8829 by hand.")
        if not basis:
            raise _no("An owned home needs home_basis, because depreciation counts even when it is not claimed.")
    elif basis or land or {"16", "17"} & set(indirect):
        raise _no("A renter has no home_basis, land_value, mortgage interest or real estate taxes.")
    carried = {name: f"{_whole_amount(given[name], f'home_expenses {name}'):.2f}"
               for name in ("carryover_operating", "carryover_depreciation")}
    line8 = _income(given, "home_expenses", before) - Decimal(before["line28"])
    lines = figure_8829(area_business=str(given["office_square_feet"]), area_total=str(given["home_square_feet"]),
                        line8=f"{line8:.2f}", direct=direct, indirect=indirect, home_basis=f"{basis:.2f}",
                        land_value=f"{land:.2f}", carryover_operating=carried["carryover_operating"],
                        carryover_casualty_depr=carried["carryover_depreciation"], reviewed=True, tax_year=year)
    return {**lines, "direct": direct, "indirect": indirect}


def figure(q, before):
    """{"amount", "form"} for line 30, or None; `before` is Schedule C without a home office."""
    given = q["business"]
    if ENTRIES <= set(given):
        raise _no("Give home_office or home_expenses, not both.")
    if "home_office" in given:
        return {"amount": simplified(given["home_office"], before), "form": None}
    if "home_expenses" in given:
        form = actual(q, given["home_expenses"], before)
        return {"amount": form["schedule_c_line30"], "form": form}
    return None


def form_8829(lines):
    """{(page, map key): text} for the figured Form 8829; lines that don't apply stay blank."""
    plain = lambda value: f"{Decimal(value):.0f}"
    out = {(1, n): plain(lines["line" + n]) for n in TOTALS}
    out.update({(1, n): plain(lines["line" + n]) for n in WHEN_ANY if lines["line" + n]})
    out.update({(1, n): f"{lines['line' + n]:.2f}" for n in ("3", "7")})
    if lines["line37"]:
        out[1, "41"] = f"{lines['line41']:.3f}"
    else:
        out.pop((1, "41"), None)
    rounded = lambda value: Decimal(value).quantize(Decimal(1), ROUND_HALF_UP)
    out.update({(1, n): plain(rounded(v)) for n, v in lines["direct"].items() if rounded(v)})
    out.update({(1, INDIRECT_BOXES[n]): plain(rounded(v)) for n, v in lines["indirect"].items() if rounded(v)})
    for key, name in (("23", "line23a"), ("w15", "line23b")):
        if lines[name]:
            out[1, key] = plain(lines[name])
    return out


def form_8829_2026(lines):
    """The same values with the 2026 map's names for the indirect column."""
    names = {**{box: f"{line}.b" for line, box in INDIRECT_BOXES.items()}, "w15": "23.b"}
    return {(page, names.get(key, key)): text for (page, key), text in form_8829(lines).items()}
