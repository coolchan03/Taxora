"""Ohio 2025 SD 100 school district income tax return: one or two districts on each tax base.

Sources (pinned in data/oh-2025-sources-sha256.json): sd100.pdf (form), it1040-booklet.pdf pages 57-61 and sd-list.pdf (2025 district list, 210
taxing districts of 611; the table below was read from it by position and its count agrees with the bold entries).
  3 = 1 + 2, not below zero; 5 = 3 - 4, not below zero.
  Traditional base (22-28): the smaller of line 5 and the part received while a resident, times the district rate, less $50 when 65 or older.
  Earned income base (29-38): wages plus net self-employment earnings while a resident, not below zero, limited to that part of line 3, times
  the rate, less $50 when 65 or older. 8 = 6 + 7; 10 = 8 + 9; 13 = 11 + 12; 15 = 13 - 14; 16 or 19 = the difference; 18 = 16 + 17; 21 = 19 - 20.
Refused: unreviewed input, a district number that has no 2025 tax or the other tax base, more than two districts on a base (use another
copy of page 3 and enter its total), a carryforward above the overpayment.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import entered
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_RATES = (
    ("E", ".0025", """1704 8706"""),
    ("E", ".0050", """1505 4509 5403 7403 7711 8503"""),
    ("E", ".0075", """3118 3907 5101 5501 5901 6501 7107 7508 8504"""),
    ("E", ".0100", """0502 0604 1203 1204 1401 2402 2801 4508 4901 5008 5103 5104 5105 5204 5401 6502 6806 7001 7203 7612 8501 8509 8603 8702"""),
    ("E", ".0125", """0302 0404 0908 3603 4902 4904 5505 7502 8605 8705"""),
    ("E", ".0150", """2305 3902 4604 5509 6503 6704 7201 7506"""),
    ("E", ".0175", """2308 2607 5504"""),
    ("E", ".0200", """2301 2302"""),
    ("T", ".0050", """0203 0204 0905 1510 1904 2003 2509 2903 2906 3306 3901 3904 5402 5902 7106 8701 8708"""),
    ("T", ".0075", """0605 1903 2101 2501 2502 2606 3205 4201 4501 4510 5903 6903 6905 6908 7503 7505 7507 8502"""),
    ("T", ".0100", """0209 0601 0602 0606 0907 0909 1205 1303 1305 1502 1503 1907 2001 2102 2307 2603 2604 2605 2904 3201 3207 3208 3303 3305
3604 3903 4503 4506 4507 4715 4903 5010 5405 5904 6302 6901 6902 6904 7007 7008 7405 7406 8001 8003 8101 8104 8301 8601
8602 8604 8707 8801 8802"""),
    ("T", ".0125", """0303 0603 1703 2002 2303 2902 3122 3905 3906 5507 5708 6303 6906 7202 8505 8703 8803"""),
    ("T", ".0150", """1102 1103 1701 1902 1906 2004 2602 3206 3301 3501 5406 6301 6803 6805 6907 7204 7404 7501 7504 8607"""),
    ("T", ".0175", """1105 1901 1905 2306 3202 3203 3302 3304 3502 3504 4202 5502 5506 5713 6802 6804 6909"""),
    ("T", ".0200", """2304 2907 4712 5503"""),)
DISTRICTS = {number: (base, Decimal(rate)) for base, rate, numbers in _RATES for number in numbers.split()}


def district(number, base):
    require_state_package("OH")
    found = DISTRICTS.get(str(number))
    if found is None:
        raise refuse('State OH Sd100', 'n/a', f"Ohio SD 100: district {number} has no 2025 school district income tax on the State's list.", f"Ohio SD 100: district {number} has no 2025 school district income tax on the State's list.")
    if found[0] != base:
        raise refuse('State OH Sd100', 'n/a', f"Ohio SD 100: district {number} uses the {'earned income' if found[0] == 'E' else 'traditional'} tax base.", f"Ohio SD 100: district {number} uses the {'earned income' if found[0] == 'E' else 'traditional'} tax base.")
    return found[1]


def compute_sd100(*, line_1_ohio_agi, line_2_business_income_deduction="0", line_4_exemptions="0", line_9_interest_penalty="0", line_11_withholding="0",
                  line_12_payments="0", line_14_refunded_before="0", line_17_interest="0", line_20_credit_forward="0", age_65_or_older=False,
                  traditional_district_a="", line_22a_line_5_while_resident="0", traditional_district_b="", line_22b_line_5_while_resident="0",
                  earned_district_a="", line_29a_wages="0", line_30a_self_employment="0", line_32a_line_3_while_resident="0", earned_district_b="",
                  line_29b_wages="0", line_30b_self_employment="0", line_32b_line_3_while_resident="0", other_copies_line_28="0", other_copies_line_38="0",
                  reviewed=False):
    """A full-year resident of one district enters all of line 5 on line 22, or all of line 3 on line 32."""
    require_state_package("OH")
    l = entered("Ohio SD 100", locals(), signed=("1", "30a", "30b"))
    other = entered("Ohio SD 100", {"line_1_x": other_copies_line_28, "line_2_x": other_copies_line_38, "reviewed": True})
    l["3"] = max(ZERO, l["1"] + l["2"])
    l["5"] = max(ZERO, l["3"] - l["4"])
    l["28"], l["38"] = other["1"], other["2"]
    senior = Decimal(50) if age_65_or_older else ZERO
    for c, number in (("a", traditional_district_a), ("b", traditional_district_b)):
        if not number:
            if l["22" + c]:
                raise refuse('State OH Sd100', '22', "Ohio SD 100 line 22 needs the school district number.", "Ohio SD 100 line 22 needs the school district number.")
            continue
        l["24" + c] = district(number, "T")
        l["23" + c] = min(l["5"], l["22" + c])
        l["25" + c] = whole(l["23" + c] * l["24" + c])
        l["26" + c] = senior
        l["27" + c] = max(ZERO, l["25" + c] - senior)
        l["28"] += l["27" + c]
    for c, number in (("a", earned_district_a), ("b", earned_district_b)):
        if not number:
            if l["29" + c] or l["30" + c]:
                raise refuse('State OH Sd100', '29', "Ohio SD 100 lines 29 and 30 need the school district number.", "Ohio SD 100 lines 29 and 30 need the school district number.")
            continue
        l["34" + c] = district(number, "E")
        l["31" + c] = max(ZERO, l["29" + c] + l["30" + c])
        l["33" + c] = min(l["31" + c], l["32" + c])
        l["35" + c] = whole(l["33" + c] * l["34" + c])
        l["36" + c] = senior
        l["37" + c] = max(ZERO, l["35" + c] - senior)
        l["38"] += l["37" + c]
    l["6"], l["7"] = l["28"], l["38"]
    l["8"] = l["6"] + l["7"]
    l["10"] = l["8"] + l["9"]
    l["13"] = l["11"] + l["12"]
    l["15"] = l["13"] - l["14"]
    l["16"] = max(ZERO, l["10"] - l["15"])
    l["18"] = l["16"] + l["17"]
    l["19"] = max(ZERO, l["15"] - l["10"])
    if l["20"] > l["19"]:
        raise refuse('State OH Sd100', '20', "Ohio SD 100 line 20 cannot be more than the line 19 overpayment.", "Ohio SD 100 line 20 cannot be more than the line 19 overpayment.")
    l["21"] = l["19"] - l["20"]
    return l
