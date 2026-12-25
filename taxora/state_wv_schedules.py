"""West Virginia 2025 IT-140 Schedules M, A (nonresident and part-year), E, HEPTC-1, UT and the Tax Credit Recap.

Source (pinned in data/wv-2025-sources-sha256.json): the 2025 Personal Income Tax booklet, form pages 3-16 and instruction pages 26-34, 43-44. Whole dollars.
  Schedule M: 33 = the two pensions, at most $2,000; 34 = taxable social security, or 65% of it when federal adjusted gross income is over $50,000
  ($100,000 joint); 47 = income of a person 65 or older or disabled, at most $8,000, less lines 29-34; 48 fills the same $8,000 for a surviving spouse.
  Schedule A Part I: tax from the rate schedule on IT-140 line 7 x (West Virginia income / federal adjusted gross income, four decimals) -> IT-140 line 8.
  Schedule E: least of the other state's tax, West Virginia tax, its share by income, the tax saved without that income, and the tax left after other credits.
  HEPTC-1: property tax above 4% of gross income, at most $1,000, for household income up to $46,950 + $16,500 for each further person.
Refused: unreviewed input, unknown status, wrong residency, income over the HEPTC-1 limit, alternative minimum tax payers and disabled-veteran credit
claimants on HEPTC-1, more than $8,000 on lines 29-34, 47 and 48 with a surviving-spouse deduction.
Entered, not computed: every income and credit figure, municipal use tax rates. Schedule SCTC-A is not built: the state accepts only the original form
it mails to the person, so its line 2 credit is entered on IT-140 line 18.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, whole
from taxora._state_sheet import REQUIRED, ratio, sheet, total
from taxora.release_scope import require_state_package
from taxora.state_wv_it140 import rate_schedule_tax
from .diagnostics import refuse

ENTRY_CHOICES = {"residency": ("nonresident", "part_year")}
_M = {"29": "us and west virginia interest", "30": "federal law enforcement pension", "31": "west virginia police and fire pension", "32": "military retirement",
      "33a": "teachers and public employees pension", "33b": "federal pension", "34a": "total social security", "34b": "social security not taxed federally",
      "35": "s corporation bank assets", "36": "active duty military pay", "37": "military separation pay", "38": "state tax refunds", "39": "529 contributions",
      "40": "railroad retirement", "41": "long term care insurance", "42": "irc 1341 repayments", "43": "able contributions", "44": "jumpstart deposits",
      "45a": "pension promised by employer", "45b": "pension paid by pbgc", "46": "gambling losses", "47c": "other income if 65 or disabled",
      "48": "surviving spouse deduction"}


def _status(p, filing_status):
    if filing_status not in (1, 2, 3, 4, 5):
        raise refuse('State WV Schedules', 'n/a', f"{p} filing status must be 1 (single), 2 (head of household), 3 (joint), 4 (separate) or 5 (widow[er]).", f"{p} filing status must be 1 (single), 2 (head of household), 3 (joint), 4 (separate) or 5 (widow[er]).")


@sheet("WV", "West Virginia Schedule M", "; ".join(f"{n}y your {w}; {n}s spouse {w}" for n, w in _M.items())
       + "; 51 exempt federal obligation interest; 52 other state bond interest; 53 interest to buy exempt bonds; 54 lump sum income; 55 other income added; "
       "56 529 withdrawals not qualified; 57 able withdrawals not qualified; 58 jumpstart withdrawals not qualified",
       filing_status=REQUIRED, federal_agi="0", you_are_65_or_disabled=False, spouse_is_65_or_disabled=False)
def compute_schedule_m(l, filing_status, federal_agi, you_are_65_or_disabled, spouse_is_65_or_disabled):
    """y is column A (you), s is column B (spouse). 50 goes to IT-140 line 3, 59 to line 2."""
    require_state_package("WV")
    p = "West Virginia Schedule M"
    _status(p, filing_status)
    over = Decimal(str(federal_agi or 0)) > (100000 if filing_status == 3 else 50000)
    if filing_status != 3 and any(l[n + "s"] for n in _M):
        raise refuse('State WV Schedules', 'n/a', f"{p} the spouse column is only for a joint return.", f"{p} the spouse column is only for a joint return.")
    for c, old in (("y", you_are_65_or_disabled), ("s", spouse_is_65_or_disabled)):
        l["33" + c] = min(Decimal(2000), l["33a" + c] + l["33b" + c])
        l["34c" + c] = l["34a" + c] - l["34b" + c]
        l["45" + c] = max(ZERO, l["45a" + c] - l["45b" + c])
        if l["34c" + c] < 0:
            raise refuse('State WV Schedules', '34(b)', f"{p} line 34(b) cannot be more than 34(a).", f"{p} line 34(b) cannot be more than 34(a).")
        if l["44" + c] > 25000:
            raise refuse('State WV Schedules', '44', f"{p} line 44 cannot be more than $25,000.", f"{p} line 44 cannot be more than $25,000.")
        l["34" + c] = whole(l["34c" + c] * Decimal("0.65")) if over else l["34c" + c]
        l["47d" + c] = total(l, *(f"{n}{c}" for n in range(29, 35)))
        if l["47c" + c] and not old:
            raise refuse('State WV Schedules', '47', f"{p} line 47 is only for a person 65 or older or certified disabled.", f"{p} line 47 is only for a person 65 or older or certified disabled.")
        l["47c" + c] = min(Decimal(8000), l["47c" + c])
        l["47" + c] = max(ZERO, l["47c" + c] - l["47d" + c])
        if l["48" + c] and l["48" + c] + l["47" + c] + l["47d" + c] > 8000:
            raise refuse('State WV Schedules', '48', f"{p} line 48 with lines 29-34 and 47 cannot be more than $8,000.", f"{p} line 48 with lines 29-34 and 47 cannot be more than $8,000.")
        l["49" + c] = total(l, *(f"{n}{c}" for n in range(29, 49)))
    l["50"] = l["49y"] + l["49s"]
    l["59"] = total(l, *(str(n) for n in range(51, 59)))


_RECAP = ("credit for tax paid to another state schedule e", "family tax credit ftc 1", "economic opportunity eotc pit", "high technology eotc htm",
          "agricultural equipment ag 1", "military incentive j", "neighborhood investment nipa 2", "historic buildings rbic", "residential rehabilitation rbic a",
          "apprenticeship attc 1", "concealed carry permit ccgp 1", "farm to food bank", "natural gas manufacturing dng 2", "post coal mine pcm 2",
          "natural gas liquids ngl 2", "vehicle donation dsv 1", "small arms saam 1", "child and dependent care", "jumpstart employer jsp 1",
          "child care property cip", "child care facility ocf", "industrial advancement", "film industry", "volunteer firefighter vftc 1", "build wv pva 2",
          "elective income credit ek 1")


@sheet("WV", "West Virginia Tax Credit Recap", "; ".join(f"{n} {w}" for n, w in enumerate(_RECAP, 1) if n != 18) + "; 18f federal child care credit form 2441")
def compute_recap(l):
    """Line 18 is half of the federal credit. 27 goes to IT-140 line 9."""
    require_state_package("WV")
    l["18"] = whole(l["18f"] / 2)
    l["27"] = total(l, *(str(n) for n in range(1, 27)))


_A = {"1": "wages", "2": "interest", "3": "dividends", "4": "iras and pensions", "5": "social security and railroad", "6": "state tax refunds", "7": "alimony received",
      "8": "business income", "9": "capital gains", "10": "supplemental gains", "11": "farm income", "12": "unemployment", "13": "other income",
      "15": "educator expenses", "16": "ira deduction", "17": "self employment tax deduction", "18": "sep simple plans", "19": "self employed health insurance",
      "20": "early withdrawal penalty", "21": "other adjustments"}
_COLUMNS = (("a", "federal"), ("b", "while a resident"), ("c", "west virginia source while nonresident"))


@sheet("WV", "West Virginia Schedule A", "; ".join(f"{n}{c} {words} {w}" for n, w in _A.items() for c, words in _COLUMNS if not (c == "c" and n in ("5", "6", "7")))
       + "; 25 income taxed by west virginia only; t7 it 140 line 7 taxable income; t3 it 140 line 1 federal agi",
       signed="t3 " + " ".join(f"{n}{c}" for n in (8, 9, 10, 11, 13) for c in "abc"), filing_status=REQUIRED, residency="nonresident")
def compute_schedule_a(l, filing_status, residency):
    """Lines 1-26 and Part I (p1-p4). p4 goes to IT-140 line 8."""
    require_state_package("WV")
    p = "West Virginia Schedule A"
    _status(p, filing_status)
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse('State WV Schedules', 'n/a', f"{p} is only for a nonresident or part_year resident.", f"{p} is only for a nonresident or part_year resident.")
    if residency == "nonresident" and any(v for k, v in l.items() if k[0].isdigit() and k.endswith("b")):
        raise refuse('State WV Schedules', 'n/a', f"{p} column B is only for a part-year resident.", f"{p} column B is only for a part-year resident.")
    for c in "abc":
        l["14" + c] = total(l, *(f"{n}{c}" for n in range(1, 14) if f"{n}{c}" in l))
        l["22" + c] = total(l, *(f"{n}{c}" for n in range(15, 22)))
        l["23" + c] = l["14" + c] - l["22" + c]
    l["24"] = l["23b"] + l["23c"]
    l["26"] = l["24"] + l["25"]
    l["p1"] = rate_schedule_tax(l["t7"], mfs=filing_status == 4)
    l["p2"], l["p3"] = l["26"], l["t3"]
    l["p4"] = whole(l["p1"] * max(ZERO, ratio(l["p2"], l["p3"], 4, cap=False)))


@sheet("WV", "West Virginia Schedule A Part II", "5y your west virginia wages; 5s spouse west virginia wages; 6y your west virginia withholding; "
       "6s spouse west virginia withholding", only_wages_and_reciprocal_state_or_military=False)
def compute_schedule_a_part_2(l, only_wages_and_reciprocal_state_or_military):
    """7 goes to IT-140 line 15."""
    require_state_package("WV")
    if not only_wages_and_reciprocal_state_or_military:
        raise refuse('State WV Schedules', 'n/a', "West Virginia Schedule A Part II is only for residents of KY, MD, OH, PA or VA, or military with a home elsewhere, whose only "
                         "West Virginia income is wages with tax withheld. Confirm that, or use Schedule A Part I.", "West Virginia Schedule A Part II is only for residents of KY, MD, OH, PA or VA, or military with a home elsewhere, whose only "
                         "West Virginia income is wages with tax withheld. Confirm that, or use Schedule A Part I.")
    l["7"] = l["6y"] + l["6s"]


@sheet("WV", "West Virginia Schedule E", "1 tax computed on the other state return; 2 it 140 line 8 tax; 3 income from that state in west virginia income; "
       "4 west virginia adjusted gross income; t7 it 140 line 7 taxable income; 9r recap lines 2 to 26", filing_status=REQUIRED, part_year_resident=False)
def compute_schedule_e(l, filing_status, part_year_resident):
    """One copy for each state. Residents: line 4 is IT-140 line 4; part-year residents: Schedule A line 26."""
    require_state_package("WV")
    _status("West Virginia Schedule E", filing_status)
    l["5"] = whole(l["2"] * min(Decimal(1), l["3"] / l["4"])) if l["4"] else ZERO
    l["6"] = max(ZERO, (l["4"] if part_year_resident else l["t7"]) - l["3"])
    l["7"] = rate_schedule_tax(l["6"], mfs=filing_status == 4)
    l["8"] = max(ZERO, l["2"] - l["7"])
    l["9"] = max(ZERO, l["2"] - l["9r"])
    l["10"] = min(l["1"], l["2"], l["5"], l["8"], l["9"])


@sheet("WV", "West Virginia Schedule HEPTC-1", "1 property tax paid on your home; 2 senior citizen credit sctc a line 2; 4 federal agi; 4a additions schedule m line 59; "
       "4b tax exempt interest; 4c workers compensation; 4d social security not in agi; 4e income of others in the home", signed="4",
       people_in_home_count=1, pays_federal_alternative_minimum_tax=False, claims_disabled_veteran_credit=False)
def compute_heptc1(l, people_in_home_count, pays_federal_alternative_minimum_tax, claims_disabled_veteran_credit):
    """9 goes to IT-140 line 19."""
    require_state_package("WV")
    p = "West Virginia Schedule HEPTC-1"
    people = count(p, "people in home", people_in_home_count)
    if people < 1:
        raise refuse('State WV Schedules', 'n/a', f"{p} needs at least 1 person in the home.", f"{p} needs at least 1 person in the home.")
    if pays_federal_alternative_minimum_tax or claims_disabled_veteran_credit:
        raise refuse('State WV Schedules', 'n/a', f"{p} is not available with the federal alternative minimum tax or the disabled veteran property credit.", f"{p} is not available with the federal alternative minimum tax or the disabled veteran property credit.")
    limit = 46950 + 16500 * (people - 1)
    if l["4"] > limit:
        raise refuse('State WV Schedules', 'n/a', f"{p} is not available: income is over ${limit:,} for {people} in the home.", f"{p} is not available: income is over ${limit:,} for {people} in the home.")
    l["3"] = max(ZERO, l["1"] - l["2"])
    l["5"] = total(l, "4a", "4b", "4c", "4d", "4e")
    l["6"] = l["4"] + l["5"]
    l["7"] = whole(max(ZERO, l["6"]) * Decimal("0.04"))
    l["9"] = min(Decimal(1000), max(ZERO, l["3"] - l["7"]))


@sheet("WV", "West Virginia Schedule UT", "1 purchases subject to state use tax; " + "; ".join(f"{n}b purchases municipality {n - 3}; {n}c rate percent municipality {n - 3}"
                                                                                            for n in range(4, 8)), cents=True)
def compute_schedule_ut(l):
    """11 goes to IT-140 line 13. Rates are entered as a percent (1 for 1%)."""
    require_state_package("WV")
    l["3"] = whole(l["1"] * Decimal("0.06"))
    for n in range(4, 8):
        if l[f"{n}c"] > 2:
            raise refuse('State WV Schedules', 'n/a', "West Virginia Schedule UT municipal rate is a percent such as 1, and cannot be more than 2.", "West Virginia Schedule UT municipal rate is a percent such as 1, and cannot be more than 2.")
        l[f"{n}d"] = whole(l[f"{n}b"] * l[f"{n}c"] / 100)
    l["8"] = total(l, "4d", "5d", "6d", "7d")
    l["9"], l["10"], l["11"] = l["3"], l["8"], l["3"] + l["8"]
