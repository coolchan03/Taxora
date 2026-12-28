"""Colorado business returns, 2025: DR 0112 (corporation) with Schedule RF, DR 0106 (partnership and S corporation), its credit schedule and Colorado K-1.

Official forms with instructions, hash-pinned in data/co-2025-sources-sha256.json. Tax is 4.4 percent. The receipts ratio is kept to six decimals (the
forms name no rounding). DR 0112CR, DR 1366, DR 1370, DR 1330, DR 0619 and DR 1305G are entered as amounts.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, ratio, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATE = Decimal("0.044")
LOSS_SHARE = Decimal("0.80")
CARES_LIMIT, TRANSPORT_LIMIT, AIRCRAFT_LIMIT, PROPERTY_LIMIT = Decimal(150000), Decimal(125000), Decimal(500), Decimal(18000)

_RECEIPTS = ("tangible property sales", "services", "real property", "tangible property rental", "intangible property", "share of partnership factors")
_DIRECT = ("rents and royalties", "capital gains", "interest and dividends", "patents and copyrights", "other nonapportionable")


@sheet("CO", "Colorado receipts factor", "1 modified federal taxable income; " +
       "; ".join(f"{n}a {w} colorado; {n}b {w} everywhere" for n, w in enumerate(_RECEIPTS, 2)) + "; " +
       "; ".join(f"d{n} {w} any state; c{n} {w} colorado" for n, w in enumerate(_DIRECT, 1)),
       signed="1 " + " ".join(f"d{n} c{n}" for n in range(1, 6)), treat_all_as_apportionable=False)
def compute_receipts_factor(l, treat_all_as_apportionable):
    """DR 0112RF and DR 0106 Part V. d1-d5 are lines 10(a)-(e), c1-c5 lines 13(a)-(e). Line 9 prints as a decimal on the RF and a percent on Part V."""
    require_state_package("CO")
    if treat_all_as_apportionable and any(l[f"{c}{n}"] for c in "dc" for n in range(1, 6)):
        raise refuse('State CO Business', '10', "With the election to treat all income as apportionable, lines 10 and 13 are zero. Clear them.", "With the election to treat all income as apportionable, lines 10 and 13 are zero. Clear them.")
    for n in range(2, 8):
        at_most("The Colorado receipts factor", l, f"{n}a", l[f"{n}b"], f"line {n} everywhere")
    l["8a"], l["8b"] = total(l, *(f"{n}a" for n in range(2, 8))), total(l, *(f"{n}b" for n in range(2, 8)))
    if not l["8b"]:
        raise refuse('State CO Business', 'n/a', "The Colorado receipts factor needs receipts everywhere.", "The Colorado receipts factor needs receipts everywhere.")
    l["9"] = ratio(l["8a"], l["8b"], 6)
    l["9p"] = l["9"] * 100
    l["10"] = total(l, *(f"d{n}" for n in range(1, 6)))
    l["11"] = l["1"] - l["10"]
    l["12"] = whole(l["11"] * l["9"])
    l["13"] = total(l, *(f"c{n}" for n in range(1, 6)))
    l["14"] = l["12"] + l["13"]


@sheet("CO", "DR 0112", "1 federal taxable income; 2 income of companies not included; 4 federal net operating loss deduction; 5 colorado tax deduction; "
       "6 business meals addback; 7 other additions; 9 exempt federal interest; 10 excludable foreign source income; 11 marijuana and natural medicine; "
       "12 other subtractions; 15 colorado income from schedule rf line 14; x1 losses from before 2018; x2 losses from 2018 and later; "
       "17 hb21 1002 subtraction; 20 nonrefundable credits dr 0112cr; 21 enterprise zone credits; 22 chips zone credits; 23 strategic capital credit; "
       "25 credit recapture; 26 dr 0619 repayment; 28 estimated and extension payments; 29 lottery withholding; 30 conservation easement credit; "
       "31 innovative vehicle credit; v1 business property actual value; v2 business property tax paid; 33 renewable energy credit; "
       "34 salt parity credit from partnerships; 35 employee owned business credits; 36 alternative transportation credit; "
       "37 energy storage credit; 38 heat pump credit; 39 film incentive credit; 40 food accessibility credit; 41 refundable chips credit; "
       "42 greenhouse gas credits; 43 dr 0619 credit; 44 lawn equipment credit; 45 aircraft fuel credit; 46 apprenticeship credit; "
       "49 penalty; 50 interest; 51 estimated tax penalty; 54 overpayment carried to 2026", signed="1 2 15", apportioning_income=False,
       exempt_under_pl_86_272=False)
def compute_dr0112(l, apportioning_income, exempt_under_pl_86_272):
    """Line 16 applies pre-2018 losses first, then later losses up to 80 percent of what is left. v1 and v2 give line 32, the property tax on $18,000."""
    require_state_package("CO")
    l["3"] = l["1"] - l["2"]
    l["8"] = total(l, "3", "4", "5", "6", "7")
    l["13"] = total(l, "9", "10", "11", "12")
    l["14"] = l["8"] - l["13"]
    if not apportioning_income:
        if l["15"]:
            raise refuse('State CO Business', '15', "DR 0112 line 15 is entered only when income is apportioned on Schedule RF.", "DR 0112 line 15 is entered only when income is apportioned on Schedule RF.")
        l["15"] = l["14"]
    base = max(ZERO, l["15"])
    if base:
        l["16a"] = min(base, l["x1"])
        l["16b"] = base - l["16a"]
        l["16c"] = min(l["x2"], whole(l["16b"] * LOSS_SHARE))
    l["16d"] = l.get("16a", ZERO) + l.get("16c", ZERO)
    at_most("DR 0112", l, "17", min(CARES_LIMIT, base - l["16d"]), "the 2025 limit and the income left")
    l["18"] = l["15"] - l["16d"] - l["17"]
    l["19"] = ZERO if exempt_under_pl_86_272 else max(ZERO, whole(l["18"] * RATE))
    used = total(l, "20", "21", "22", "23")
    if used > l["19"]:
        raise refuse('State CO Business', '20', "DR 0112 lines 20 to 23 together cannot be more than the tax on line 19.", "DR 0112 lines 20 to 23 together cannot be more than the tax on line 19.")
    l["24"] = l["19"] - used
    l["27"] = total(l, "24", "25", "26")
    at_most("DR 0112", l, "36", TRANSPORT_LIMIT, "the yearly limit")
    at_most("DR 0112", l, "45", AIRCRAFT_LIMIT, "one aircraft; more than one must be filed electronically")
    if l["v2"] and not l["v1"]:
        raise refuse('State CO Business', '32', "DR 0112 line 32 needs the actual value of the business personal property.", "DR 0112 line 32 needs the actual value of the business personal property.")
    l["32"] = whole(l["v2"] * min(PROPERTY_LIMIT, l["v1"]) / l["v1"]) if l["v1"] else ZERO
    l["47"] = total(l, *(str(n) for n in range(28, 47)))
    l["48"], l["53"] = max(ZERO, l["27"] - l["47"]), max(ZERO, l["47"] - l["27"])
    l["52"] = total(l, "48", "49", "50", "51")
    at_most("DR 0112", l, "54", l["53"], "line 53")
    l["55"] = l["53"] - l["54"]


@sheet("CO", "DR 0106", "1 ordinary income schedule k; 2 other income; 3 business meals addition; 4 other additions; 6 federal deductions; "
       "7 marijuana and natural medicine; 8 other subtractions; 12 composite colorado income; 14 composite credits dr 0106cr; "
       "15 composite conservation easement credit; 17 resident owners income; 18 nonresident owners colorado income; 22 in lieu of amount; "
       "23 dr 0619 repayment; 25 estimated and extension payments; 26 lottery withholding; 27 dr 0619 credit; 29 penalty; 30 interest; "
       "31 estimated tax penalty; 34 overpayment carried to 2026", signed="1 2", composite_return=False, salt_parity_election=False)
def compute_dr0106(l, composite_return, salt_parity_election):
    """Leave owners with a negative net income out of lines 12, 17 and 18, and guaranteed payments out of line 12."""
    require_state_package("CO")
    if composite_return and salt_parity_election:
        raise refuse('State CO Business', 'n/a', "DR 0106: a composite return and the SALT Parity Act election cannot both be made.", "DR 0106: a composite return and the SALT Parity Act election cannot both be made.")
    l["5"], l["9"] = total(l, "1", "2", "3", "4"), total(l, "6", "7", "8")
    l["10"] = l["5"] - l["9"]
    l["21"] = ZERO
    if composite_return:
        l["13"] = whole(l["12"] * RATE)
        if l["14"] + l["15"] > l["13"]:
            raise refuse('State CO Business', '14', "DR 0106 lines 14 and 15 together cannot be more than line 13.", "DR 0106 lines 14 and 15 together cannot be more than line 13.")
        l["16"] = l["21"] = l["13"] - l["14"] - l["15"]
    elif l["12"] or l["14"] or l["15"]:
        raise refuse('State CO Business', '12', "DR 0106 lines 12 to 16 are only for a composite return.", "DR 0106 lines 12 to 16 are only for a composite return.")
    if salt_parity_election:
        l["19"] = l["17"] + l["18"]
        l["20"] = l["21"] = whole(l["19"] * RATE)
    elif l["17"] or l["18"]:
        raise refuse('State CO Business', '17', "DR 0106 lines 17 to 20 are only for the SALT Parity Act election.", "DR 0106 lines 17 to 20 are only for the SALT Parity Act election.")
    l["24"] = total(l, "21", "22", "23")
    l["28"] = total(l, "25", "26", "27")
    penalties = total(l, "29", "30", "31")
    if l["28"] > l["24"] and penalties:
        raise refuse('State CO Business', '29', "DR 0106 has no line that takes a penalty out of an overpayment. Clear lines 29 to 31; the Department bills them.", "DR 0106 has no line that takes a penalty out of an overpayment. Clear lines 29 to 31; the Department bills them.")
    l["32"] = l["24"] - l["28"] + penalties if l["24"] >= l["28"] else ZERO
    l["33"] = max(ZERO, l["28"] - l["24"])
    at_most("DR 0106", l, "34", l["33"], "line 33")
    l["35"] = l["33"] - l["34"]


_CREDITS = {5: "child care contribution", 6: "child care center investment", 7: "employer child care investment", 8: "contaminated land", 9: "job growth incentive",
            10: "advanced industry investment", 11: "nonrefundable enterprise zone", 12: "chips zone", 13: "chfa housing", 14: "historic structures",
            16: "rural jump start", 17: "strategic capital", 18: "529 plan contributions", 19: "homeless contribution", 21: "home purchase assistance",
            22: "nonrefundable energy storage", 23: "enterprise zone contribution", 24: "business personal property", 25: "innovative vehicle",
            26: "refundable enterprise zone", 27: "employee owned business", 28: "salt parity", 29: "alternative transportation",
            30: "refundable energy storage", 31: "heat pump", 32: "film incentive", 33: "food accessibility", 34: "greenhouse gas", 35: "lawn equipment",
            36: "aircraft fuel", 37: "apprenticeship"}


@sheet("CO", "DR 0106CR", "1 credit recapture; 3 income from the other state; 4a tax paid to other state; 4b allocated outside the composite; "
       "4c allocated to the composite; " +
       "; ".join(f"{n}a {w} available; {n}b {w} on dr 0106k; {n}c {w} on composite return" for n, w in _CREDITS.items()))
def compute_dr0106cr(l):
    require_state_package("CO")
    for n in (4, *_CREDITS):
        if l[f"{n}b"] + l[f"{n}c"] > l[f"{n}a"]:
            raise refuse('State CO Business', 'see message', f"DR 0106CR line {n}: columns B and C together cannot be more than column A.", f"DR 0106CR line {n}: columns B and C together cannot be more than column A.")
    at_most("DR 0106CR", l, "29a", TRANSPORT_LIMIT, "the yearly limit")
    at_most("DR 0106CR", l, "36a", AIRCRAFT_LIMIT, "one aircraft; more than one must be filed electronically")
    for c in "abc":
        l["38" + c] = total(l, *(f"{n}{c}" for n in _CREDITS))


_K1 = ("ordinary business income", "rental real estate income", "other rental income", "guaranteed payments", "interest and dividends", "royalties",
       "net capital gain", "other income", "state income tax addback", "business meals", "other additions", "federal deductions", "colorado subtractions",
       "share of total receipts", "share of nonapportionable income")
_K1_CREDITS = ("recapture of credits", "advanced industry investment", "business personal property", "child care center investment", "child care contribution",
               "job growth incentive", "ez business facility employee", "historic structures", "salt parity from lower tier", "ez agricultural employee",
               "ez commercial vehicle", "ez contribution", "ez employee health insurance", "ez enhanced rural agricultural employee",
               "ez enhanced rural employee", "ez investment", "ez job training", "ez research", "ez vacant building", "heat pump",
               "refundable energy storage", "nonrefundable energy storage", "homeless contribution", "alternative transportation",
               "home purchase assistance", "film incentive", "food accessibility", "greenhouse gas", "lawn equipment", "aircraft fuel", "apprenticeship",
               "other credits")


@sheet("CO", "DR 0106K", "; ".join(f"{n}a {w} total; {n}b {w} colorado" for n, w in enumerate(_K1, 1)) + "; " +
       "; ".join(f"{n} {w}" for n, w in enumerate(_K1_CREDITS, 17)), signed=" ".join(f"{n}{c}" for n in (1, 2, 3, 5, 7, 8, 15) for c in "ab"),
       resident_owner=False, tax_paid_by_entity=False)
def compute_dr0106k(l, resident_owner, tax_paid_by_entity):
    """Enter deductions and subtractions as positive amounts. Line 16 is 4.4 percent of the owner's income on lines 1-3 and 5-13 when the entity paid."""
    require_state_package("CO")
    c = "a" if resident_owner else "b"
    if tax_paid_by_entity:
        income = total(l, *(f"{n}{c}" for n in (1, 2, 3, 5, 6, 7, 8, 9, 10, 11))) - l["12" + c] - l["13" + c]
        l["16"] = max(ZERO, whole(income * RATE))
