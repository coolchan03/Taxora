"""Oklahoma refundable credit forms, 2025: 538-S sales tax credit, 538-H property tax credit and the 511-EIC earned income credit worksheet.

Official forms, hash-pinned in data/ok-2025-sources-sha256.json (538-S is inside the Form 511 packet).
The earned income credit uses the federal rules of 2020 and the better of 2024 and 2025. Its table is calculated from the 2020 amounts:
credit rate, full credit, start of the phase-out and phase-out rate, at the middle of each 50 dollar row; every row of the official table matches.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

# Children: credit percent, earned income for the full credit, phase-out start (joint adds 5,890), phase-out percent, income limit.
_EIC = {0: ("0.0765", 7030, 8790, "0.0765", 15820), 1: ("0.34", 10540, 19330, "0.1598", 41756),
        2: ("0.40", 14800, 19330, "0.2106", 47440), 3: ("0.45", 14800, 19330, "0.2106", 50954)}
_JOINT = 5890
_HOUSEHOLD = ("1 wages; 2 interest and dividends; 3 income of dependents; 4 social security; 5 railroad retirement; 6 pensions and iras; 7 alimony; "
              "8 unemployment; 9 earned income credit received; 10 nontaxable income; 11 rents royalties partnerships and property gains; "
              "12 business and farm income; 13 other household income")


def eic_2020(income, children, joint):
    """The 2020 federal earned income credit for one income amount."""
    require_state_package("OK")
    rate, full, start, out, limit = _EIC[children]
    extra = _JOINT if joint else 0
    if income <= 0 or income >= limit + extra:
        return ZERO
    low = Decimal(int(income) // 50 * 50)
    # The first row starts at 1 dollar; the last row ends at the income limit.
    middle = (max(low, Decimal(1)) + min(low + 50, Decimal(limit + extra))) / 2
    most = full * Decimal(rate)
    # The row that holds the full-credit income already shows the full credit, and so does the row where the phase-out starts.
    credit = min(most if low + 50 > full else middle * Decimal(rate), most - (middle - start - extra) * Decimal(out) if low > start + extra else most)
    return max(ZERO, credit).quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _gross(l):
    l["14"] = total(l, *(str(n) for n in range(1, 14)))


@sheet("OK", "Form 538-S", _HOUSEHOLD, full_year_resident=False, received_tanf=False, inmate_visa_or_died_in_2025=False, dependents="0", spouse=False,
       age_65_or_disabled=False)
def compute_538s(l, full_year_resident, received_tanf, inmate_visa_or_died_in_2025, dependents, spouse, age_65_or_disabled):
    require_state_package("OK")
    form = "Form 538-S"
    if not full_year_resident:
        raise refuse('State OK Credits', 'n/a', f"{form}: the credit is only for a resident of Oklahoma for the whole year.", f"{form}: the credit is only for a resident of Oklahoma for the whole year.")
    if received_tanf or inmate_visa_or_died_in_2025:
        raise refuse('State OK Credits', 'n/a', f"{form}: a TANF month, prison time, a visa or a death in 2025 rules out the credit for that person.", f"{form}: a TANF month, prison time, a visa or a death in 2025 rules out the credit for that person.")
    if not str(dependents).isdigit() or int(dependents) > 20:
        raise refuse('State OK Credits', 'n/a', f"{form} Part 2: enter the number of dependents as a whole number.", f"{form} Part 2: enter the number of dependents as a whole number.")
    _gross(l)
    children = int(dependents)
    if l["14"] > (50000 if children or age_65_or_disabled else 20000):
        raise refuse('State OK Credits', '14', f"{form} line 14: household income is over the limit (20,000, or 50,000 with a dependent, age 65 or a disability).", f"{form} line 14: household income is over the limit (20,000, or 50,000 with a dependent, age 65 or a disability).")
    l["a"], l["b"], l["c"] = Decimal(1), Decimal(1 if spouse else 0), Decimal(children)
    l["d"] = l["a"] + l["b"] + l["c"]
    l["15"] = l["d"] * 40


@sheet("OK", "Form 538-H", _HOUSEHOLD + "; 15 real estate tax paid on the home", full_year_resident=False, age_65_or_totally_disabled=False,
       files_oklahoma_income_tax_return=False)
def compute_538h(l, full_year_resident, age_65_or_totally_disabled, files_oklahoma_income_tax_return):
    require_state_package("OK")
    form = "Form 538-H"
    if not full_year_resident or not age_65_or_totally_disabled:
        raise refuse('State OK Credits', 'n/a', f"{form}: the claim needs a full-year resident who is 65 or older or totally disabled all year.", f"{form}: the claim needs a full-year resident who is 65 or older or totally disabled all year.")
    _gross(l)
    if l["14"] > 12000:
        raise refuse('State OK Credits', '14', f"{form} line 14: household income over 12,000 does not qualify.", f"{form} line 14: household income over 12,000 does not qualify.")
    l["16"] = whole(l["14"] / 100)
    l["17"] = min(Decimal(200), max(ZERO, l["15"] - l["16"]))
    l["18" if files_oklahoma_income_tax_return else "19"] = l["17"]


_EARNED = (("1", "wages line 1z"), ("2", "excluded medicaid waiver pay"), ("4", "nontaxable combat pay elected"), ("6", "schedule se line 3"),
           ("7", "schedule se lines 4b and 5a"), ("9", "schedule se line 13"), ("11", "farm profit not on line 6"), ("12", "business profit not on line 6"),
           ("14", "statutory employee receipts"), ("17", "federal agi"))


@sheet("OK", "Form 511-EIC", "; ".join(f"{n}{c} {w} {y}" for n, w in _EARNED for c, y in (("a", 2024), ("b", 2025))),
       signed=" ".join(f"{n}{c}" for n in (6, 11, 12, 17) for c in "ab"), qualifying_children="0", joint_return=False, meets_2020_federal_rules=False)
def compute_511eic(l, qualifying_children, joint_return, meets_2020_federal_rules):
    """Column a is 2024, b is 2025. Line 21 is the larger credit, for Schedule 511-G or 511-NR-F line 1."""
    require_state_package("OK")
    form = "Form 511-EIC"
    if not meets_2020_federal_rules:
        raise refuse('State OK Credits', 'n/a', f"{form}: confirm that the 2020 federal rules are met (work Social Security numbers, investment income up to 3,650, "
                         "not married filing separately, and age 25 to 64 without a child).", f"{form}: confirm that the 2020 federal rules are met (work Social Security numbers, investment income up to 3,650, "
                         "not married filing separately, and age 25 to 64 without a child).")
    if str(qualifying_children) not in ("0", "1", "2", "3"):
        raise refuse('State OK Credits', 'n/a', f"{form}: enter 0 to 3 qualifying children; 3 stands for three or more.", f"{form}: enter 0 to 3 qualifying children; 3 stands for three or more.")
    children = int(qualifying_children)
    for c in "ab":
        if l["2" + c] > l["1" + c]:
            raise refuse('State OK Credits', '2', f"{form} line 2: the excluded waiver pay cannot be more than line 1.", f"{form} line 2: the excluded waiver pay cannot be more than line 1.")
        l["3" + c] = l["1" + c] - l["2" + c]
        l["5" + c] = l["3" + c] + l["4" + c]
        l["8" + c] = l["6" + c] + l["7" + c]
        l["10" + c] = l["8" + c] - l["9" + c]
        l["13" + c] = l["11" + c] + l["12" + c]
        l["15" + c] = l["5" + c] + l["10" + c] + l["13" + c] + l["14" + c]
        credit = l["16" + c] = eic_2020(l["15" + c], children, joint_return)
        if l["17" + c] != l["15" + c] and l["17" + c] >= (19350 if children else 8800) + (5900 if joint_return else 0):
            l["19" + c] = eic_2020(l["17" + c], children, joint_return)
            credit = min(credit, l["19" + c])
        l["20" + c] = credit
    l["21"] = max(l["20a"], l["20b"])
