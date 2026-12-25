"""Oregon 2025 Schedule OR-A, Schedule OR-ASC, Schedule OR-ASC-NP and the Oregon Kids Credit add-back.

Sources (pinned in data/or-2025-sources-sha256.json): 2025 Schedule OR-A (Rev. 07-29-25) with instructions 150-101-007-1 (Rev. 10-07-25),
Schedules OR-ASC and OR-ASC-NP (Rev. 07-29-25) with their instructions, Form OR-40 instructions 150-101-040-1 (page 23, Kids Credit worksheet lines
2, 3 and Part B) and OR-40-N/P instructions 150-101-048-1 (page 29, Part B). Whole dollars.
  OR-A: 4 = medical above 7.5% of federal adjusted gross income; 9 = income and property taxes to $40,000 ($20,000 separate), without Oregon
  income tax; 23 = 4 + 11 + 17 + 21 + 22.
  OR-ASC: each amount needs its code from Publication OR-CODES in the range printed on the form.
  Kids Credit add-back: losses above $20,000, excluded foreign earned income and, for Form OR-40 only, the subtractions for tips, overtime and car
  loan interest (codes 390, 391, 392).
Refused: unreviewed input, negative amounts (line 2 of OR-A may be negative), an amount without a code or a code outside its section, the
federal election to deduct sales tax together with line 5, carryforward credit used above the amount available. State abbreviations for codes 802 and
815 are written by hand.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import sheet, span, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse


@sheet("OR", "Oregon Schedule OR-A", "1 medical and dental; 2 federal agi; 5 state and local income taxes not oregon; 6 real estate taxes; "
       "7 personal property taxes; 10 other taxes; 12 mortgage interest form 1098; 13 mortgage interest not on 1098; 14 points not on 1098; "
       "16 investment interest; 18 gifts by cash; 19 gifts not cash; 20 gift carryover; 22 other miscellaneous", signed="2",
       married_filing_separately=False, sales_tax_deducted_on_federal_return=False)
def compute_or_a(l, married_filing_separately, sales_tax_deducted_on_federal_return):
    require_state_package("OR")
    if sales_tax_deducted_on_federal_return and l["5"]:
        raise refuse('State OR Schedules', '5', "Oregon Schedule OR-A line 5 must be zero when sales tax was deducted on the federal Schedule A.", "Oregon Schedule OR-A line 5 must be zero when sales tax was deducted on the federal Schedule A.")
    l["3"] = whole(max(ZERO, l["2"]) * Decimal("0.075"))
    l["4"] = max(ZERO, l["1"] - l["3"])
    l["9"] = min(l["5"] + l["6"] + l["7"], Decimal(20000 if married_filing_separately else 40000))
    l["11"] = l["9"] + l["10"]
    l["17"] = total(l, "12", "13", "14", "16")
    l["21"] = total(l, "18", "19", "20")
    l["23"] = total(l, "4", "11", "17", "21", "22")


def _codes(prefix, l, pairs, low, high):
    for code, amounts in pairs:
        used = any(l[a] for a in amounts)
        if used and not l[code]:
            raise refuse('State OR Schedules', 'see message', f"{prefix} line {code.upper()} needs the code for the amount entered beside it.", f"{prefix} line {code.upper()} needs the code for the amount entered beside it.")
        if l[code] and not low <= l[code] <= high:
            raise refuse('State OR Schedules', 'see message', f"{prefix} line {code.upper()} must be a code from {low:03d} to {high}.", f"{prefix} line {code.upper()} must be a code from {low:03d} to {high}.")


def _carryforward(prefix, l, s):
    for n in (2, 6):
        if l[f"{s}{n + 2}"] > l[f"{s}{n}"] + l[f"{s}{n + 1}"]:
            raise refuse('State OR Schedules', 'see message', f"{prefix} line {s.upper()}{n + 2}: the credit used cannot be more than the prior-year amount plus this year's award.", f"{prefix} line {s.upper()}{n + 2}: the credit used cannot be more than the prior-year amount plus this year's award.")
    l[f"{s}9"] = l[f"{s}4"] + l[f"{s}8"]


def _pairs(section, count, step=2):
    return "; ".join(f"{section}{1 + step * i} code; {section}{step * i + step} amount" for i in range(count))


def _carry(s):
    return "; ".join(f"{s}{a} code; {s}{a + 1} amount from prior year; {s}{a + 2} awarded this year; {s}{a + 3} used this year" for a in (1, 5))


@sheet("OR", "Oregon Schedule OR-ASC", "; ".join((_pairs("a", 2), _pairs("b", 3), _pairs("c", 2), _pairs("d", 5, 3), _carry("e"), _pairs("f", 3))))
def compute_or_asc(l):
    """A additions, B subtractions, C recaptures, D standard credits, E carryforward credits, F refundable credits."""
    require_state_package("OR")
    p = "Oregon Schedule OR-ASC"
    two = lambda s, n: [(f"{s}{2 * i + 1}", (f"{s}{2 * i + 2}",)) for i in range(n)]
    for s, n, low, high in (("a", 2, 100, 199), ("b", 3, 300, 399), ("c", 2, 950, 999), ("f", 3, 890, 949)):
        _codes(p, l, two(s, n), low, high)
        l[f"{s}{2 * n + 1}"] = sum((l[f"{s}{2 * i + 2}"] for i in range(n)), ZERO)
    _codes(p, l, [(f"d{3 * i + 1}", (f"d{3 * i + 3}",)) for i in range(5)], 800, 834)
    l["d16"] = sum((l[f"d{3 * i + 3}"] for i in range(5)), ZERO)
    _codes(p, l, [("e1", ("e2", "e3", "e4")), ("e5", ("e6", "e7", "e8"))], 835, 889)
    _carryforward(p, l, "e")


def _both(s):
    return "; ".join(f"{s}{a} code; {s}{a + 1} federal amount; {s}{a + 2} oregon amount" for a in (1, 4))


@sheet("OR", "Oregon Schedule OR-ASC-NP", "; ".join((_both("a"), _both("b"), _both("c"), _pairs("d", 3), _pairs("e", 3), _pairs("f", 2),
                                                   _pairs("g", 5, 3), _carry("h"), _pairs("i", 3))))
def compute_or_asc_np(l):
    """A adjustments, B additions, C subtractions, D and E modifications, F recaptures, G standard, H carryforward and I refundable credits."""
    require_state_package("OR")
    p = "Oregon Schedule OR-ASC-NP"
    for s, low, high in (("a", 1, 99), ("b", 100, 199), ("c", 300, 399)):
        _codes(p, l, [(f"{s}{a}", (f"{s}{a + 1}", f"{s}{a + 2}")) for a in (1, 4)], low, high)
        l[s + "7"], l[s + "8"] = l[s + "2"] + l[s + "5"], l[s + "3"] + l[s + "6"]
    for s, n, low, high in (("d", 3, 600, 679), ("e", 3, 680, 699), ("f", 2, 950, 999), ("i", 3, 890, 949)):
        _codes(p, l, [(f"{s}{2 * i + 1}", (f"{s}{2 * i + 2}",)) for i in range(n)], low, high)
        l[f"{s}{2 * n + 1}"] = sum((l[f"{s}{2 * i + 2}"] for i in range(n)), ZERO)
    _codes(p, l, [(f"g{3 * i + 1}", (f"g{3 * i + 3}",)) for i in range(5)], 800, 834)
    l["g16"] = sum((l[f"g{3 * i + 3}"] for i in range(5)), ZERO)
    _codes(p, l, [("h1", ("h2", "h3", "h4")), ("h5", ("h6", "h7", "h8"))], 835, 889)
    _carryforward(p, l, "h")


@sheet("OR", "Oregon Kids Credit add-back", "2 tips overtime and car loan interest subtractions codes 390 to 392 form or40 only; 11a capital loss; "
       "11b business loss; 11c other loss; 11d schedule e loss; 11e farm loss; 11f net operating loss; 11g oregon loss codes 321 355 356 357; "
       "12 excluded foreign earned income schedule 1 line 8d", form_or40n_or_or40p=False)
def compute_kids_addback(l, form_or40n_or_or40p):
    """Losses as positive amounts. `addback` goes to the Kids Credit add-back box of Form OR-40, OR-40-N or OR-40-P."""
    require_state_package("OR")
    if form_or40n_or_or40p and l["2"]:
        raise refuse('State OR Schedules', '2', "Oregon Kids Credit worksheet line 2 (codes 390 to 392) is only on the Form OR-40 worksheet.", "Oregon Kids Credit worksheet line 2 (codes 390 to 392) is only on the Form OR-40 worksheet.")
    l["11h"] = span(l, "11a", "11g")
    l["11"] = max(ZERO, l["11h"] - 20000)
    l["13"] = l["11"] + l["12"]
    l["addback"] = l["2"] + l["13"]
