"""Indiana 2025 Form IT-40 (full-year resident) with Schedule 3 exemptions and Schedule CT-40 county tax.

Sources (pinned in data/in-2025-sources-sha256.json): the 2025 IT-40 form (R24 / 9-25), instruction booklet, Schedule 3
and Schedule CT-40 (2025 county rate chart, codes 01-92). Whole dollars (booklet "Rounding Required": under 50 cents drops).
  3 = 1 + 2; 5 = 3 - 4; Schedule 3: $1,000 each for you and a joint spouse, $1,000 per dependent, $1,500 per qualifying
  dependent child, $1,000 per 65-or-older or blind box, $500 per 65-or-older box when line 1 AGI is under $40,000
  (married filing separately under $20,000), $3,000 per adopted child; 7 = 5 - 6; 8 = 7 x 3.00% (blank below zero);
  9 = county tax (CT-40 lines 1-3 per column); 11 = 8 + 9 + 10; 14 = 12 + 13; 16/18 overpayment; 23 amount due.
Refused: part-year and nonresident (use IT-40PNR in state_in_schedules.py), unreviewed input, unknown filing status or county code, a joint column split
that does not add to line 7, Perry County (CT-40 lines 5-6, Kentucky income), negative amounts other than AGI.
Entered, not computed: Schedule 1 add-backs, Schedule 2 deductions, Schedule 4 other taxes, Schedule 5 and 6 credits
(including the unified tax credit for the elderly), donations, estimated-tax penalty, late penalty and interest.
The schedules are in state_in_schedules.py. Not built: IT-2210, the estimated-tax carryforward lines 19a-19d.
"""
from decimal import Decimal

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole
from .diagnostics import refuse

STATUSES = ("single", "mfj", "mfs")
STATE_RATE = Decimal("0.03")
PERRY = 62
COUNTY_RATES = {
    1: ".016", 2: ".0159", 3: ".0175", 4: ".0179", 5: ".025", 6: ".017", 7: ".025234", 8: ".022733",
    9: ".0295", 10: ".02", 11: ".0235", 12: ".0265", 13: ".0165", 14: ".015", 15: ".014", 16: ".0245",
    17: ".0213", 18: ".015", 19: ".012", 20: ".02", 21: ".0282", 22: ".0189", 23: ".021", 24: ".017",
    25: ".0288", 26: ".013", 27: ".0255", 28: ".0215", 29: ".011", 30: ".0194", 31: ".01", 32: ".017",
    33: ".0202", 34: ".0195", 35: ".0195", 36: ".021", 37: ".02864", 38: ".025", 39: ".0103", 40: ".025",
    41: ".014", 42: ".017", 43: ".01", 44: ".0165", 45: ".015", 46: ".0145", 47: ".0175", 48: ".0225",
    49: ".0202", 50: ".0125", 51: ".025", 52: ".0254", 53: ".0214", 54: ".0265", 55: ".0272", 56: ".01",
    57: ".0175", 58: ".02", 59: ".0175", 60: ".025", 61: ".0265", 62: ".014", 63: ".012", 64: ".005",
    65: ".0145", 66: ".0285", 67: ".023", 68: ".03", 69: ".0238", 70: ".0215", 71: ".0175", 72: ".0216",
    73: ".016", 74: ".008", 75: ".0171", 76: ".0199", 77: ".017", 78: ".0145", 79: ".0128", 80: ".026",
    81: ".02", 82: ".0125", 83: ".015", 84: ".02", 85: ".029", 86: ".0212", 87: ".01", 88: ".02",
    89: ".0125", 90: ".021", 91: ".0232", 92: ".016829",
}


def county_tax(county, taxable):
    """CT-40 line 3 for one column."""
    require_state_package("IN")
    if type(county) is not int or county not in COUNTY_RATES:
        raise refuse('State IN It40', 'n/a', "Indiana CT-40 county code must be 01 to 92.", "Indiana CT-40 county code must be 01 to 92.")
    if county == PERRY:
        raise refuse('State IN It40', '5', "Indiana CT-40 Perry County (lines 5-6, Kentucky income) is not supported.", "Indiana CT-40 Perry County (lines 5-6, Kentucky income) is not supported.")
    t = max(ZERO, signed(taxable))
    return whole(t * Decimal(COUNTY_RATES[county]))


def exemptions(*, filing_status, federal_agi, dependents=0, qualifying_children=0, age_65_or_blind_boxes=0,
               age_65_boxes=0, adopted_children=0):
    require_state_package("IN")
    if filing_status not in STATUSES:
        raise refuse('State IN It40', 'n/a', "Indiana IT-40 filing status must be one of " + ", ".join(STATUSES) + ".", "Indiana IT-40 filing status must be one of " + ", ".join(STATUSES) + ".")
    people = 2 if filing_status == "mfj" else 1
    deps = count("Indiana Schedule 3", "dependents", dependents)
    kids = count("Indiana Schedule 3", "qualifying children", qualifying_children, deps)
    boxes = count("Indiana Schedule 3", "line 4 boxes", age_65_or_blind_boxes, people * 2)
    low = count("Indiana Schedule 3", "line 5 boxes", age_65_boxes, people)
    adopted = count("Indiana Schedule 3", "adopted children", adopted_children, deps)
    if low and signed(federal_agi) >= (20000 if filing_status == "mfs" else 40000):
        raise refuse('State IN It40', '5', "Indiana Schedule 3 line 5 is only allowed below the federal AGI limit.", "Indiana Schedule 3 line 5 is only allowed below the federal AGI limit.")
    return Decimal(1000 * people + 1000 * deps + 1500 * kids + 1000 * boxes + 500 * low + 3000 * adopted)


def compute_it40(*, filing_status, federal_agi, county, spouse_county=None, spouse_taxable=None, add_backs="0",
                 deductions="0", dependents=0, qualifying_children=0, age_65_or_blind_boxes=0, age_65_boxes=0,
                 adopted_children=0, other_taxes="0", credits="0", offset_credits="0", donations="0", penalty="0",
                 part_year_or_nonresident=False, reviewed=False):
    require_state_package("IN")
    check_common("Indiana IT-40", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    l = {"1": signed(federal_agi), "2": amount("Indiana IT-40", "line 2", add_backs)}
    l["3"] = l["1"] + l["2"]
    l["4"] = amount("Indiana IT-40", "line 4", deductions)
    l["5"] = l["3"] - l["4"]
    l["6"] = exemptions(filing_status=filing_status, federal_agi=str(l["1"]), dependents=dependents,
                        qualifying_children=qualifying_children, age_65_or_blind_boxes=age_65_or_blind_boxes,
                        age_65_boxes=age_65_boxes, adopted_children=adopted_children)
    l["7"] = l["5"] - l["6"]
    taxable = max(ZERO, l["7"])
    l["8"] = whole(taxable * STATE_RATE)
    spouse_part = ZERO
    if spouse_county is not None or spouse_taxable is not None:
        if filing_status != "mfj" or spouse_county is None or spouse_taxable is None:
            raise refuse('State IN It40', 'n/a', "Indiana CT-40 column B needs a joint return, the spouse county and the spouse income.", "Indiana CT-40 column B needs a joint return, the spouse county and the spouse income.")
        spouse_part = amount("Indiana CT-40", "line 1B", spouse_taxable)
        if spouse_part > taxable:
            raise refuse('State IN It40', '7', "Indiana CT-40 column B income cannot exceed line 7.", "Indiana CT-40 column B income cannot exceed line 7.")
    l["9"] = county_tax(county, str(taxable - spouse_part))
    if spouse_county is not None:
        l["9"] += county_tax(spouse_county, str(spouse_part))
    l["10"] = amount("Indiana IT-40", "line 10", other_taxes)
    l["11"] = l["8"] + l["9"] + l["10"]
    l["12"] = amount("Indiana IT-40", "line 12", credits)
    l["13"] = amount("Indiana IT-40", "line 13", offset_credits)
    l["14"] = l["12"] + l["13"]
    l["15"] = l["11"]
    l["16"] = max(ZERO, l["14"] - l["15"])
    l["17"] = amount("Indiana IT-40", "line 17", donations)
    if l["17"] > l["16"]:
        raise refuse('State IN It40', '17', "Indiana IT-40 line 17 donations cannot exceed line 16.", "Indiana IT-40 line 17 donations cannot exceed line 16.")
    l["18"] = l["16"] - l["17"]
    l["20"] = amount("Indiana IT-40", "line 20", penalty)
    l["21"] = max(ZERO, l["18"] - l["20"])
    l["23"] = max(ZERO, l["15"] - l["14"]) + max(ZERO, l["20"] - l["18"])
    return l
