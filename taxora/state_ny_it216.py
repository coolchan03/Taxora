"""New York 2025 Form IT-216 (child and dependent care credit), State and New York City parts.

Sources (pinned in data/ny-2025-sources-sha256.json): IT-216 and IT-216-I (2025). Whole dollars, 50 cents up.
  5 = smallest of the expenses, line 3b (Worksheet 1) and $3,000/$6,000/$7,500/$8,500/$9,000 for 1-5+ persons; 8 = the
  smallest of 5 and the earned incomes; 10 = .35 down to .20 by federal AGI; 13 = New York limitation table (1.100 to
  .200 by New York AGI); 14 = State credit. Part-year State residents: 15-22. City (Worksheet 2, federal AGI $30,000 or
  less and a child under 4): line 14 x share of expenses for children under 4 x City table (.750 to .015).
Refused: unreviewed input, no qualifying person, negative amounts, line 23 above line 3a, employer benefits without
line 3b, a part-year computation that is not fully given.
Entered, not computed: prior-year expenses credit on line 11, Worksheet 1 (line 3b), the resident-period amounts.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, ratio, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_ny_it201 import STATUSES
from .diagnostics import refuse

_P = "New York IT-216"
_LIMITS = (3000, 6000, 7500, 8500, 9000)
# Line 13 table in thousandths: $200 rows from $25,000 to $40,000, then from $50,000 to $65,000.
_LOW = (
    "1099 1098 1097 1095 1094 1093 1091 1090 1089 1087 1086 1085 1083 1082 1081 1079 1078 1077 1075 1074 1073 1071 "
    "1070 1069 1067 1066 1065 1063 1062 1061 1059 1058 1057 1055 1054 1053 1051 1050 1049 1047 1046 1045 1043 1042 "
    "1041 1039 1038 1037 1035 1034 1033 1031 1030 1029 1027 1026 1025 1023 1022 1021 1019 1018 1017 1015 1014 1013 "
    "1011 1010 1009 1007 1006 1005 1003 1002 1001 ").split()
_HIGH = (
    "1162 1150 1137 1125 1112 1099 1088 1075 1062 1050 1037 1025 1013 1000 0987 0975 0963 0950 0938 0925 0912 0901 "
    "0888 0875 0863 0927 0913 0900 0886 0872 0859 0845 0831 0819 0805 0791 0778 0764 0750 0737 0723 0709 0696 0682 "
    "0668 0656 0642 0628 0615 0601 1070 1047 1022 0996 0973 0947 0922 0899 0873 0848 0824 0799 0773 0750 0724 0699 "
    "0676 0650 0625 0601 0576 0550 0527 0502 0476 ").split()


def _row(amount, start):
    """Index of the $200 row "over start + 200n, but not over start + 200(n + 1)"."""
    return -(-int(amount - start) // 200) - 1


def state_decimal(ny_agi):
    require_state_package("NY")
    agi = signed(ny_agi)
    if agi <= 25000:
        return Decimal("1.100")
    if agi <= 40000:
        return Decimal(_LOW[_row(agi, 25000)]) / 1000
    if agi <= 50000:
        return Decimal("1.000")
    if agi <= 65000:
        return Decimal(_HIGH[_row(agi, 50000)]) / 1000
    return Decimal("0.600") if agi <= 150000 else Decimal("0.200")


def city_decimal(federal_agi):
    require_state_package("NY")
    agi = signed(federal_agi)
    if agi <= 25000:
        return Decimal("0.750")
    return Decimal("0.735") - Decimal("0.030") * _row(agi, 25000) if agi <= 30000 else ZERO


def compute_it216(*, filing_status, qualifying_persons, expenses, earned_income, federal_agi, ny_agi,
                  spouse_earned_income=None, employer_benefits=False, line_3b=None, prior_year_credit="0",
                  expenses_under_4="0", nyc_resident="no", nyc_part_year_tax="0", nyc_resident_period_agi=None,
                  nyc_whole_year_agi=None, state_part_year=False, it203_line_40=None, it203_att_line_29="0",
                  resident_period_agi=None, reviewed=False):
    """nyc_resident is "no", "full" or "part"."""
    require_state_package("NY")
    gate_inputs(_P, reviewed, False)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    persons = count(_P, "line 3", qualifying_persons)
    if not persons:
        raise refuse('State NY It216', 'n/a', f"{_P} needs at least one qualifying person.", f"{_P} needs at least one qualifying person.")
    if nyc_resident not in ("no", "full", "part"):
        raise refuse('State NY It216', 'n/a', f"{_P} New York City residence must be no, full or part.", f"{_P} New York City residence must be no, full or part.")
    if employer_benefits and line_3b is None:
        raise refuse('State NY It216', '3b', f"{_P} needs line 3b (Worksheet 1, line 16) when an employer paid dependent care benefits.", f"{_P} needs line 3b (Worksheet 1, line 16) when an employer paid dependent care benefits.")
    if filing_status == "mfj" and spouse_earned_income is None:
        raise refuse('State NY It216', 'n/a', f"{_P} needs the earned income of both spouses on a joint return.", f"{_P} needs the earned income of both spouses on a joint return.")
    l = {"3a": n("3a", expenses)}
    amounts = [l["3a"], Decimal(_LIMITS[min(persons, 5) - 1])]
    if line_3b is not None:
        l["3b"] = n("3b", line_3b)
        amounts.append(l["3b"])
    l["5"] = min(amounts)
    l["6"] = signed(earned_income)
    l["7"] = signed(spouse_earned_income) if filing_status == "mfj" else l["6"]
    l["8"] = max(ZERO, min(l["5"], l["6"], l["7"]))
    l["9"] = signed(federal_agi)
    step = max(0, min(15, -(-int(l["9"] - 15000) // 2000)))
    l["10"] = Decimal("0.35") - Decimal("0.01") * step
    earned = l["6"] > 0 and l["7"] > 0
    l["11"] = whole(l["8"] * l["10"]) + (n("11 prior-year expenses", prior_year_credit) if earned else ZERO)
    l["12"], l["13"] = l["11"], state_decimal(ny_agi)
    l["14"] = whole(l["12"] * l["13"])
    if state_part_year:
        if it203_line_40 is None or resident_period_agi is None:
            raise refuse('State NY It216', '40', f"{_P} part-year needs IT-203 line 40 and the resident-period federal AGI.", f"{_P} part-year needs IT-203 line 40 and the resident-period federal AGI.")
        l["15"] = n("15", it203_line_40)
        l["16"] = max(ZERO, l["14"] - l["15"])
        l["17"] = n("17", it203_att_line_29)
        l["18"] = max(ZERO, l["16"] - l["17"])
        l["19"], l["20"] = signed(resident_period_agi), l["9"]
        l["21"] = ratio(l["19"], l["20"], cap=True)
        l["22"] = whole(l["18"] * l["21"])
    if nyc_resident == "no":
        return l
    l["23"] = n("23", expenses_under_4)
    if l["23"] > l["3a"]:
        raise refuse('State NY It216', '23', f"{_P} line 23 cannot exceed line 3a.", f"{_P} line 23 cannot exceed line 3a.")
    share = ratio(l["23"], l["3a"], cap=True)
    city = whole(whole(l["14"] * share) * city_decimal(str(l["9"])))
    if nyc_resident == "full":
        l["24"] = city
        l["25"] = l["14"] + city
        return l
    if nyc_resident_period_agi is None or nyc_whole_year_agi is None:
        raise refuse('State NY It216', '18', f"{_P} a part-year City resident needs Form IT-360.1 line 18, columns A and B.", f"{_P} a part-year City resident needs Form IT-360.1 line 18, columns A and B.")
    used = min(city, n("Worksheet 2 line 8", nyc_part_year_tax))
    l["29"], l["30"] = signed(nyc_resident_period_agi), signed(nyc_whole_year_agi)
    refundable = whole((city - used) * ratio(l["29"], l["30"], cap=True))
    if state_part_year:
        l["27"], l["28"] = used, refundable
    else:
        l["24"], l["25"], l["26"] = refundable, l["14"] + refundable, used
    return l
