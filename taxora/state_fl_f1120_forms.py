"""Florida 2025 Form F-1120 Schedules I to V and R as printed pages, and Form F-2220 (underpayment of estimated tax).

Sources pinned in data/fl-2025-sources-sha256.json: f1120.pdf and f1120n.pdf (R. 01/26) and f2220.pdf (R. 01/25). The arithmetic of Schedules III and IV
is in state_fl_f1120_schedules.py. Insurance (direct premiums) and transportation (revenue miles) companies use one factor, Schedule III-D.
F-2220: 90 percent of the tax in four parts, 12 percent yearly penalty, and interest at the floating rate from floridarevenue.com/taxes/rates (entered).
Entered, not computed: the days late, the interest rate, credits and their limits. Citrus processors and single sales factor permits are not built.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import ratio, sheet, total
from taxora.release_scope import require_state_package
from taxora.state_fl_f1120_schedules import apportionment_fraction, schedule_iv
from .diagnostics import refuse


def _add(l, prefix, first, last, column=""):
    return total(l, *(f"{prefix}{i}{column}" for i in range(first, last + 1)))


_ONE = ("interest excluded", "undistributed capital gains", "net operating loss deduction", "capital loss carryover", "charitable carryover",
        "benefit plan carryover", "enterprise zone property tax", "guaranty association credit", "job tax credits", "state housing credit",
        "scholarship credit", "reading initiative credit", "strong families credit", "live local credit", "new markets credit", "research credit",
        "experiential learning credit", "railroad credit", "graywater credit", "milk fortifier credit", "bonus depreciation", "improvement property",
        "business meals", "film production", "other additions")
_TWO = {3: "florida net operating loss", 4: "florida capital loss carryover", 5: "florida charitable carryover", 6: "florida benefit plan carryover",
        7: "nonbusiness income from schedule r", 8: "international banking income", 9: "bonus depreciation", 10: "improvement property", 11: "film production",
        12: "other subtractions"}


@sheet("FL", "F-1120 Schedules I and II", "; ".join(f"a{n} add {name}" for n, name in enumerate(_ONE, 1))
       + "; c1 section 78 income; c2 section 862 dividends; c3 section 951a income; c4 foreign expenses; c5 subpart f income; c6 subpart f expenses; "
       + "; ".join(f"b{n} subtract {name}" for n, name in _TWO.items()), signed="a22 a25 b7 b10 b12", business_outside_florida=False)
def compute_schedules_1_2(l, business_outside_florida):
    """a is Schedule I (total to page 1 line 3), b Schedule II (total to page 1 line 5)."""
    require_state_package("FL")
    if business_outside_florida and any(l[f"b{n}"] for n in (3, 4, 5, 6)):
        raise refuse('State FL F1120 Forms', '3', "F-1120 Schedule II lines 3 to 6 are zero for a taxpayer doing business outside Florida. Enter the carryovers on Schedule IV.", "F-1120 Schedule II lines 3 to 6 are zero for a taxpayer doing business outside Florida. Enter the carryovers on Schedule IV.")
    l["b1"] = max(ZERO, _add(l, "c", 1, 3) - l["c4"])
    l["b2"] = max(ZERO, l["c5"] - l["c6"])
    l["a26"] = _add(l, "a", 1, 25)
    l["b13"] = _add(l, "b", 1, 12)


_ASSETS = ("inventories", "buildings", "land", "other assets")
_WHERE = (("a", "florida at start"), ("b", "florida at end"), ("c", "everywhere at start"), ("d", "everywhere at end"))


@sheet("FL", "F-1120 Schedules III and IV", "; ".join(f"f{n}{c} {name} {where}" for n, name in enumerate(_ASSETS, 1) for c, where in _WHERE)
       + "; r1 annual rent florida; r2 annual rent everywhere; k2a payroll florida; k2b payroll everywhere; h1b sales everywhere; h2a sales to florida; "
       "h3a other receipts florida; h3b other receipts everywhere; m1a insurance premiums florida; m1b insurance premiums everywhere; "
       "m2a revenue miles florida; m2b revenue miles everywhere; n1 adjusted federal income page 1 line 6; u1 loss carryover before 2018; "
       "u2 loss carryover after 2017; n5 capital loss carryover; n6 charitable carryover; n7 benefit plan carryover", signed="n1")
def compute_schedules_3_4(l):
    """k is III-A, f and g III-B, h III-C, m III-D and n Schedule IV; n9 goes to page 1 line 7."""
    require_state_package("FL")
    form = "F-1120 Schedules III and IV"
    special = [n for n in (1, 2) if l[f"m{n}b"]]
    for c in "abcd":
        l["f5" + c] = _add(l, "f", 1, 4, c)
    l["g6a"], l["g6b"] = whole((l["f5a"] + l["f5b"]) / 2), whole((l["f5c"] + l["f5d"]) / 2)
    l["g7a"], l["g7b"] = 8 * l.pop("r1"), 8 * l.pop("r2")
    l["g8a"], l["g8b"] = l["g6a"] + l["g7a"], l["g6b"] + l["g7b"]
    l["h4a"], l["h4b"] = l["h2a"] + l["h3a"], l["h1b"] + l["h3b"]
    if special:
        if len(special) > 1 or any(l[n] for n in ("g8b", "k2b", "h4b")):
            raise refuse('State FL F1120 Forms', 'n/a', f"{form}: use Schedule III-A, or one line of Schedule III-D for insurance or transportation, not both.", f"{form}: use Schedule III-A, or one line of Schedule III-D for insurance or transportation, not both.")
        row = f"m{special[0]}"
        if l[row + "a"] > l[row + "b"]:
            raise refuse('State FL F1120 Forms', 'n/a', f"{form}: the Florida amount cannot be more than the amount everywhere.", f"{form}: the Florida amount cannot be more than the amount everywhere.")
        fraction = l[row + "c"] = ratio(l[row + "a"], l[row + "b"], 6)
    else:
        l["k1a"], l["k1b"], l["k3a"], l["k3b"] = l["g8a"], l["g8b"], l["h4a"], l["h4b"]
        got = apportionment_fraction(property_florida=str(l["k1a"]), property_everywhere=str(l["k1b"]), payroll_florida=str(l["k2a"]),
                                     payroll_everywhere=str(l["k2b"]), sales_florida=str(l["k3a"]), sales_everywhere=str(l["k3b"]), reviewed=True)
        for n, name in ((1, "property"), (2, "payroll"), (3, "sales")):
            l[f"k{n}c"], l[f"k{n}e"] = got[name], got[name + "_weighted"]
        used = {n: weight for n, weight in ((1, 25), (2, 25), (3, 50)) if l[f"k{n}b"]}
        if len(used) < 3:       # the printed 25, 25 and 50 percent are replaced
            for n, weight in used.items():
                l[f"k{n}d"] = (Decimal(weight * 100) / sum(used.values())).quantize(Decimal("0.01"))
        fraction = l["k4e"] = got["line4"]
    four = schedule_iv(adjusted_federal_income=str(l["n1"]), apportionment=str(fraction), nol_pre_2018=str(l.pop("u1")), nol_post_2017=str(l.pop("u2")),
                       capital_loss=str(l["n5"]), charitable=str(l["n6"]), benefit_plan=str(l["n7"]), reviewed=True)
    for n in range(2, 10):
        l[f"n{n}"] = four[f"line{n}"]


_CREDITS = ("health maintenance", "capital investment", "community contribution", "enterprise zone property", "rural job", "urban job", "hazardous waste",
            "alternative minimum tax", "contaminated site", "child care", "state housing", "scholarship", "reading initiative", "strong families",
            "live local", "rural community investment", "new markets", "research", "experiential learning", "railroad", "graywater", "milk fortifier",
            "unique abilities", "other")


@sheet("FL", "F-1120 Schedules V and R", "; ".join(f"v{n} credit {name}" for n, name in enumerate(_CREDITS, 1))
       + "; t tax from page 1 line 11; " + "; ".join(f"q{n} nonbusiness income florida {n}" for n in (1, 2, 3)) + "; "
       + "; ".join(f"q{n} nonbusiness income elsewhere {n - 3}" for n in (4, 5, 6)), signed="q1 q2 q3 q4 q5 q6")
def compute_schedules_5_r(l):
    """v25 goes to page 1 line 12, q7 to page 1 line 8 and q9 to Schedule II line 7."""
    require_state_package("FL")
    l["v25"] = min(_add(l, "v", 1, 24), l.pop("t"))
    l["q7"], l["q8"] = _add(l, "q", 1, 3), _add(l, "q", 4, 6)
    l["q9"] = l["q7"] + l["q8"]


@sheet("FL", "Form F-2220", "1 tax due from f1120 line 13; " + "; ".join(f"4a{c} paid for installment {n}" for n, c in enumerate("abcd", 1))
       + "; 4ba prior year credit; 8aa tax on last year income; 8ba certain credits earned; "
       + "; ".join(f"11{c} days late installment {n}" for n, c in enumerate("abcd", 1)),
       interest_rate_percent="0", full_prior_year=True)
def compute_f2220(l, interest_rate_percent, full_prior_year):
    """Columns a to d are the four installments. The interest rate is Florida's yearly floating rate for the days late."""
    require_state_package("FL")
    form = "Form F-2220"
    rate = Decimal(str(interest_rate_percent or "0")) / 100
    if not 0 <= rate < 1:
        raise refuse('State FL F1120 Forms', 'n/a', f"{form}: the interest rate is a yearly percent, such as 9.", f"{form}: the interest rate is a yearly percent, such as 9.")
    prior, credits = l.pop("8aa"), l.pop("8ba")
    l["2"] = whole(l["1"] * Decimal("0.9"))
    part, paid, short, carry = l["2"] / 4, l["4ba"], ZERO, ZERO
    l["12e"] = l["13e"] = ZERO
    for n, c in enumerate("abcd", 1):
        l["3" + c] = whole(part * n) - whole(part * (n - 1))
        l["4c" + c] = carry
        l["5" + c] = l["4a" + c] + carry + (l["4ba"] if c == "a" else ZERO)
        gap = l["6" + c] = l["3" + c] - l["5" + c]
        paid += l["4a" + c]
        carry = max(ZERO, -gap - short)
        short = max(ZERO, short + gap)
        if gap <= 0:
            if l["11" + c]:
                raise refuse('State FL F1120 Forms', '11', f"{form} line 11: installment {n} was paid in full, so no days are entered.", f"{form} line 11: installment {n} was paid in full, so no days are entered.")
            continue
        l["7" + c] = paid
        if full_prior_year:
            quarter = Decimal(n) / 4
            l["8a" + c], l["8b" + c] = whole(prior * quarter), whole(credits * quarter)
            l["8c" + c] = max(ZERO, l["8a" + c] - l["8b" + c])
            if paid >= l["8c" + c]:
                continue
        if not l["11" + c]:
            raise refuse('State FL F1120 Forms', '11', f"{form} line 11: enter the days from the due date of installment {n} to its payment or the return due date.", f"{form} line 11: enter the days from the due date of installment {n} to its payment or the return due date.")
        l["9" + c] = gap
        l["12" + c] = whole(gap * Decimal("0.12") * l["11" + c] / 365)
        l["13" + c] = whole(gap * rate * l["11" + c] / 365)
        l["12e"] += l["12" + c]
        l["13e"] += l["13" + c]
    if l["12e"] and not rate:
        raise refuse('State FL F1120 Forms', '13', f"{form} line 13: enter Florida's yearly interest rate from floridarevenue.com/taxes/rates.", f"{form} line 13: enter Florida's yearly interest rate from floridarevenue.com/taxes/rates.")
    l["14"] = l["12e"] + l["13e"]
