"""Kansas business returns, 2025: Forms K-120 and K-120S with their apportionment schedules K-120AS and K-120S AS.

Official forms and booklets, hash-pinned in data/ks-2025-sources-sha256.json. Normal tax 3.5 percent, surtax 3 percent of income over $50,000; an
electing pass-through entity pays 5.58 percent. Combined reports (K-121, K-121S), expensing (K-120EX) and underpayment (K-220) are not built; their
results are entered. Partner tables (K-120S Parts II and III) are written on the form by hand.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, ratio, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FOUR = Decimal("0.0001")


def _add(l, prefix, first, last):
    return total(l, *(f"{prefix}{i}" for i in range(first, last + 1)))


def _percent(value, form):
    share = Decimal(str(value)).quantize(FOUR, rounding="ROUND_HALF_UP")
    if not 0 <= share <= 100:
        raise refuse('State KS Business', 'n/a', f"{form}: a percentage is between 0 and 100.", f"{form}: a percentage is between 0 and 100.")
    return share


CREDITS = ("apprenticeship k 24", "affordable housing k 25", "aviation aerospace k 26", "housing investor k 27", "economic expansion k 28",
           "short line railroad k 29", "entrepreneurship k 31", "agritourism k 33", "business and job development k 34", "historic preservation k 35",
           "disabled access k 37", "swine facility k 38", "plugging well k 39", "assistive technology k 42", "eisenhower foundation k 43",
           "disability employment k 44", "cedar crest k 46", "fiduciary technology k 48", "research and development k 53", "venture capital k 55",
           "seed capital k 55", "high performance k 59", "community service k 60", "alternative fuel k 62", "targeted employment k 69",
           "low income scholarship k 70", "petroleum refinery k 73", "single city port k 76", "qualifying pipeline k 77", "biomass k 79",
           "environmental compliance k 81", "storage and blending k 82", "electric cogeneration k 83", "community college k 84",
           "commercial restoration k 92", "pregnancy resource k 94", "farm net operating loss k 139f")
REFUNDABLE = ("economic expansion k 28", "telecommunications k 36", "child day care k 56", "small employer healthcare k 57", "community service k 60",
              "individual development account k 68", "farm net operating loss k 139f")


@sheet("KS", "Form K-120", "1 federal taxable income; 2 state and municipal interest; 3 income taxes deducted; 4 federal net operating loss deduction; "
       "5 gilti 250 deduction; 6 business interest carryforward deduction; 7 other additions; 9 us government interest; "
       "10 section 78 and foreign dividends; 11 gilti; 12 disallowed business interest; 13 contributions to capital; 14 disallowed business meals; "
       "15 other subtractions; 18 nonbusiness income total company; 22 nonbusiness income kansas; 23 expensing recapture; 24 expensing deduction; "
       "26 kansas net operating loss deduction; 27 combined or separate accounting income; 34 estimated tax and credit forward; "
       "35 other tax payments; 36 paid with extension; 38 paid with original return; 39 overpayment from original return; 42 interest; 43 penalty; "
       "44 estimated tax penalty; 48 credit forward to 2026; " + "; ".join(f"c{i} credit {w}" for i, w in enumerate(CREDITS, 1)) + "; " +
       "; ".join(f"c{i} refundable {w}" for i, w in enumerate(REFUNDABLE, 39)), signed="1 18 22 27", kansas_percent="100", combined_tax_from_k_121="0")
def compute_k_120(l, kansas_percent, combined_tax_from_k_121):
    """c lines are Part I. A combined filer enters line 27 and the tax from Schedule K-121 line 30."""
    require_state_package("KS")
    form = "Form K-120"
    l["8"] = _add(l, "", 2, 7)
    l["16"] = _add(l, "", 9, 15)
    l["17"] = l["1"] + l["8"] - l["16"]
    l["19"] = l["17"] - l["18"]
    l["20"] = _percent(kansas_percent, form)
    l["21"] = whole(l["19"] * l["20"] / 100)
    l["25"] = l["21"] + l["22"] + l["23"] - l["24"]
    combined = Decimal(str(combined_tax_from_k_121 or "0"))
    if combined < 0 or (combined and not l["27"]):
        raise refuse('State KS Business', '27', "Form K-120: the Schedule K-121 tax goes with the combined income on line 27.", "Form K-120: the Schedule K-121 tax goes with the combined income on line 27.")
    if l["27"] and l["26"]:
        raise refuse('State KS Business', '26', "Form K-120 line 26: a combined filer takes the Kansas net operating loss on Schedule K-121.", "Form K-120 line 26: a combined filer takes the Kansas net operating loss on Schedule K-121.")
    at_most(form, l, "26", max(ZERO, l["25"]), "line 25")
    l["28"] = max(ZERO, l["27"] or l["25"] - l["26"])
    if combined:
        l["29"] = l["30"] = ZERO
        l["31"] = whole(combined)
    else:
        l["29"] = whole(l["28"] * Decimal("0.035"))
        l["30"] = whole(max(ZERO, l["28"] - 50000) * Decimal("0.03"))
        l["31"] = l["29"] + l["30"]
    l["c38"] = _add(l, "c", 1, 37)
    l["c46"] = _add(l, "c", 39, 45)
    l["32"] = min(l["c38"], l["31"])
    l["33"] = l["31"] - l["32"]
    l["37"] = l["c46"]
    l["40"] = _add(l, "", 34, 38) - l["39"]
    _balance(l, form, "33", "40", 41, _add(l, "", 34, 36))


def _balance(l, form, tax, paid, first, forward_limit):
    """Balance due, interest, penalty, estimated penalty, total due, overpayment, refund, credit forward: eight lines in a row."""
    due, interest, penalty, estimated, owed, over, refund, forward = (str(first + i) for i in range(8))
    l[due] = max(ZERO, l[tax] - l[paid])
    if not l[due] and (l[interest] or l[penalty]):
        raise refuse('State KS Business', 'see message', f"{form} lines {interest} and {penalty} apply only when line {due} shows a balance due.", f"{form} lines {interest} and {penalty} apply only when line {due} shows a balance due.")
    l[over] = max(ZERO, l[paid] - l[tax] - l[estimated])
    l[owed] = ZERO if l[over] else max(ZERO, l[tax] - l[paid] + l[interest] + l[penalty] + l[estimated])
    at_most(form, l, forward, min(l[over], forward_limit), "the overpayment and the prepayments on the return")
    l[refund] = l[over] - l[forward]


@sheet("KS", "Form K-120S", "1 ordinary income; 2a other income; 2b allowable deductions; 4 state and municipal interest; 5 income taxes deducted; "
       "6 gilti 250 deduction; 7 business interest carryforward deduction; 8 other additions; 10 us government interest; 11 section 78 and foreign dividends; "
       "12 gilti; 13 disallowed business interest; 14 contributions to capital; 15 disallowed business meals; 16 other subtractions; "
       "19 nonbusiness income total company; 23 nonbusiness income kansas; 24 expensing recapture; 25 expensing deduction; "
       "27 kansas income not taxed in the election; 33 estimated tax and credit forward; 34 other tax payments; 35 paid with extension; "
       "36 paid with original return; 37 overpayment from original return; 40 interest; 41 penalty; 42 estimated tax penalty; "
       "46 credit forward to 2026", signed="1 2a 19 23", kansas_percent="100", elects_entity_tax=False, tax_residents_on_all_income=False,
       kansas_resident_percent="0")
def compute_k_120s(l, kansas_percent, elects_entity_tax, tax_residents_on_all_income, kansas_resident_percent):
    """Without the election all Kansas income goes to the owners on line 27. Box O taxes Kansas residents on all their income (line 30 worksheet)."""
    require_state_package("KS")
    form = "Form K-120S"
    l["3"] = l["1"] + l["2a"] - l["2b"]
    l["9"] = _add(l, "", 4, 8)
    l["17"] = _add(l, "", 10, 16)
    l["18"] = l["3"] + l["9"] - l["17"]
    l["20"] = l["18"] - l["19"]
    l["21"] = _percent(kansas_percent, form)
    l["22"] = whole(l["20"] * l["21"] / 100)
    l["26"] = l["22"] + l["23"] + l["24"] - l["25"]
    residents = _percent(kansas_resident_percent, form)
    if tax_residents_on_all_income != bool(residents) or (tax_residents_on_all_income and not elects_entity_tax):
        raise refuse('State KS Business', '30', "Form K-120S line 30: check box O with the entity election and enter the Kansas residents' percentage together.", "Form K-120S line 30: check box O with the entity election and enter the Kansas residents' percentage together.")
    if elects_entity_tax:
        l["28"] = l["26"] - l["27"]
    else:
        if l["27"]:
            raise refuse('State KS Business', '27', "Form K-120S line 27 is the whole of line 26 without the election; leave it blank.", "Form K-120S line 27 is the whole of line 26 without the election; leave it blank.")
        l["27"] = l["26"]
        l["28"] = ZERO
    l["29"] = l["28"]
    l["30"] = whole((l["20"] - l["22"] + l["19"] - l["23"]) * residents / 100)
    l["31"] = l["29"] + l["30"]
    l["32"] = whole(max(ZERO, l["31"]) * Decimal("0.0558"))
    l["38"] = _add(l, "", 33, 36) - l["37"]
    _balance(l, form, "32", "38", 39, _add(l, "", 33, 35))


_PROPERTY = ("inventory", "depreciable assets", "land", "other tangible assets", "construction in progress to subtract")
_PAYROLL = ("officers", "wages salaries and commissions", "in cost of goods sold", "in repairs", "other wages")
_SALES = ("dividends", "interest", "rents", "royalties", "intangible asset gains", "tangible asset sales proceeds", "other income")
_AS = ("; ".join(f"p{i}{c} {w} {t}" for i, w in enumerate(_PROPERTY, 1) for c, t in zip("abcd", ("kansas beginning", "kansas end", "total beginning", "total end"))) +
       "; r1a kansas annual rent; r1b total annual rent; " +
       "; ".join(f"w{i}{c} payroll {w} {t}" for i, w in enumerate(_PAYROLL, 1) for c, t in (("a", "kansas"), ("b", "total"))) +
       "; s1a shipped from outside kansas; s2a shipped from within kansas; s3a shipped to us government; s4a shipped where not taxable; "
       "s0b gross receipts less returns total; " + "; ".join(f"s{i}{c} {w} {t}" for i, w in enumerate(_SALES, 5) for c, t in (("a", "kansas"), ("b", "total"))))


def _apportion(l, two_factor, form):
    for c in "abcd":
        l["p6" + c] = _add_columns(l, "p", 1, 4, c) - l["p5" + c]
        if l["p6" + c] < 0:
            raise refuse('State KS Business', 'n/a', f"{form} line A: construction in progress cannot be more than the property listed.", f"{form} line A: construction in progress cannot be more than the property listed.")
    for half, (start, end) in (("a", "ab"), ("b", "cd")):
        l["p7" + half] = whole((l["p6" + start] + l["p6" + end]) / 2)
        l["p8" + half] = l.pop("r1" + half) * 8
        l["p9" + half] = l["p7" + half] + l["p8" + half]
        l["w6" + half] = _add_columns(l, "w", 1, 5, half)
    l["s12a"] = _add_columns(l, "s", 1, 11, "a")
    l["s12b"] = l["s0b"] + _add_columns(l, "s", 5, 11, "b")
    factors = [("p9", "p10"), ("s12", "s13")] if two_factor else [("p9", "p10"), ("w6", "w7"), ("s12", "s13")]
    used = [(amount, percent) for amount, percent in factors if l[amount + "b"]]
    if not used:
        raise refuse('State KS Business', 'n/a', f"{form} needs total company property, payroll or sales.", f"{form} needs total company property, payroll or sales.")
    for amount, percent in (("p9", "p10"), ("w6", "w7"), ("s12", "s13")):
        at_most(form, l, amount + "a", l[amount + "b"], "the total company column")
        l[percent] = ratio(l[amount + "a"] * 100, l[amount + "b"], 4, cap=False) if l[amount + "b"] else ZERO
    l["d2" if two_factor else "d1"] = sum(l[percent] for _, percent in used)
    l["e"] = (l["d2" if two_factor else "d1"] / len(used)).quantize(FOUR, rounding="ROUND_HALF_UP")


def _add_columns(l, prefix, first, last, column):
    return total(l, *(f"{prefix}{i}{column}" for i in range(first, last + 1)))


@sheet("KS", "Form K-120AS", _AS, signed="s9a s9b s11a s11b", qualified_two_factor_election=False)
def compute_k_120as(l, qualified_two_factor_election):
    """p property, w payroll, s sales, d1 or d2 the sum, e the average for Form K-120 line 20. A factor with no total anywhere is left out."""
    require_state_package("KS")
    _apportion(l, qualified_two_factor_election, "Form K-120AS")


@sheet("KS", "Form K-120S AS", _AS, signed="s9a s9b s11a s11b", qualified_two_factor_election=False)
def compute_k_120s_as(l, qualified_two_factor_election):
    """The same schedule for Form K-120S line 21."""
    require_state_package("KS")
    _apportion(l, qualified_two_factor_election, "Form K-120S AS")
