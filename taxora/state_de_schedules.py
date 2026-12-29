"""Delaware 2025 PIT-NON (nonresident and part-year), PIT-RES filing status 4 (combined separate), PIT-RSA, PIT-NSA and PIT-RSS Schedules I and II.

Sources (pinned in data/de-2025-sources-sha256.json): the forms (Rev. 20260414/20260415, PIT-NSA 20251016), PIT-NON_Instructions_2025-01.pdf (pages 5-12),
PIT-RES_Instructions_2025-01.pdf and TY25_taxtable.pdf. Whole dollars.
  PIT-NON: column A federal, B Delaware source. 43 = tax on line 42 x (30a / 30b, four decimals, 0 to 1); 44a, 44b = $110 credits x the same decimal.
  PIT-RES status 4: every line in two columns, spouse (A) and you (B); each column has its own standard deduction ($3,250) and tax; 46 and 47 net the
  two columns.
  Schedule A: 5f = lesser of 5e and $40,000 ($20,000 separate). Above $500,000 ($250,000) of federal adjusted gross income the federal reduction is
  used: 30% of the excess, not below $10,000 ($5,000) (Internal Revenue Code section 164(b)(7), the worksheet the instructions refer to).
  Earned income credit (Schedule II): 4.5% refundable when it is at least the remaining tax, otherwise the lesser of 20% and the remaining tax.
  Other-state credit: lesser of the Delaware tax, Delaware tax x (that income / Delaware adjusted gross income) and the other state's tax; for a
  part-year resident that tax is first multiplied by (income there while a Delaware resident / total income there).
Refused: unreviewed input, unknown status, personal credits for a claimed dependent, additional standard deduction with itemized deductions, both
income and sales tax on Schedule A, box counts above the people on the return.
Entered, not computed: lines 16, 22-26, 45-46 of PIT-NON, credits and payments, penalties. Line 45 is refused unless part_year=True (part-year residents only). Amended-return lines are not built.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, whole
from taxora._state_sheet import REQUIRED, ratio, sheet, total
from taxora.release_scope import require_state_package
from taxora.state_de_pitres import tax
from .diagnostics import refuse

STATUSES = ("1", "2", "3", "5")

_INCOME = {"1": "wages", "2": "interest", "3": "dividends", "4": "state tax refunds", "5": "alimony received", "6": "business income", "7a": "capital gain",
           "7b": "other gains", "8": "ira distributions", "9": "pensions", "10": "rents partnerships s corps", "11": "farm income", "12": "unemployment",
           "13": "social security", "14": "other income", "16": "federal adjustments", "18": "other state bond interest", "19": "fiduciary adjustment",
           "22": "us interest", "23": "pension exclusion", "24": "delaware refund", "25": "fiduciary nol unemployment other",
           "26a": "social security and railroad", "26b": "529 and able contribution", "29": "exclusion 60 or over or disabled"}


@sheet("DE", "Delaware PIT-NON", "; ".join(f"{n}a federal {w}; {n}b delaware {w}" for n, w in _INCOME.items())
       + "; 31 itemized deductions pit nsa line 17; 32 foreign taxes paid; 33 charitable mileage; 34 labor dues; 36 pit crs adjustment; 45 other state tax credit; "
       "46 other nonrefundable credits; 49 withholding; 50 estimated and extension payments; 51 s corporation payments; 52 refundable business credits; "
       "53 real estate capital gains payments; 57 contributions; 58 applied to 2026; 59 penalties and interest",
       signed=" ".join(f"{n}{c}" for n in ("6", "7a", "7b", "10", "11", "14", "19", "25") for c in "ab"),
       filing_status=REQUIRED, itemize=False, age_65_or_blind_boxes=0, exemptions=0, age_60_boxes=0, claimed_as_dependent=False,
       part_year=False)
def compute_pit_non(l, filing_status, itemize, age_65_or_blind_boxes, exemptions, age_60_boxes, claimed_as_dependent, part_year=False):
    require_state_package("DE")
    p = "Delaware PIT-NON"
    if filing_status not in STATUSES:
        raise refuse('State DE Schedules', 'n/a', f"{p} filing status must be 1, 2, 3 or 5.", f"{p} filing status must be 1, 2, 3 or 5.")
    if l.get("45", ZERO) and not part_year:
        raise refuse('State DE Schedules', '45', f"{p} line 45 is allowed only for part-year residents.",
                     f"{p} line 45 is allowed only for part-year residents; check the part-year box.")
    people = 2 if filing_status == "2" else 1
    old = count(p, "65 or older or blind boxes", age_65_or_blind_boxes, people * 2)
    sixty = count(p, "60 or older boxes", age_60_boxes, people)
    n = count(p, "exemptions", exemptions)
    if claimed_as_dependent and (n or sixty):
        raise refuse('State DE Schedules', 'n/a', f"{p} a person claimed as a dependent gets no personal credit.", f"{p} a person claimed as a dependent gets no personal credit.")
    for c in "ab":
        l["15" + c] = total(l, *(k + c for k in ("1", "2", "3", "4", "5", "6", "7a", "7b", "8", "9", "10", "11", "12", "13", "14")))
        l["17" + c] = l["15" + c] - l["16" + c]
        l["20" + c] = l["18" + c] + l["19" + c]
        l["21" + c] = l["17" + c] + l["20" + c]
        l["27" + c] = total(l, *(k + c for k in ("22", "23", "24", "25", "26a", "26b")))
        l["28" + c] = l["21" + c] - l["27" + c]
        if l["29" + c] > (4000 if filing_status == "2" else 2000):
            raise refuse('State DE Schedules', '29', f"{p} line 29 cannot be more than $2,000 ($4,000 on a joint return).", f"{p} line 29 cannot be more than $2,000 ($4,000 on a joint return).")
    l["30a"], l["30b"] = l["28b"] - l["29b"], l["28a"] - l["29a"]
    l["35"] = total(l, "31", "32", "33", "34")
    l["37"] = max(ZERO, l["35"] - l["36"])
    l["38"] = l["30b"]
    if itemize:
        if old:
            raise refuse('State DE Schedules', '40', f"{p} line 40 is not allowed with itemized deductions.", f"{p} line 40 is not allowed with itemized deductions.")
        l["39"], l["40"] = l["37"], ZERO
    else:
        l["39"], l["40"] = Decimal(6500 if filing_status == "2" else 3250), Decimal(2500 * old)
    l["41"] = l["39"] + l["40"]
    l["42"] = max(ZERO, l["38"] - l["41"])
    l["43a"], l["43b"] = l["30a"], l["30b"]
    l["decimal"] = l["44d"] = l["44e"] = share = ratio(l["30a"], l["30b"], 4)
    l["43x"] = tax(str(l["42"]))
    l["43"] = whole(l["43x"] * share)
    l["44n"], l["44m"] = Decimal(n), Decimal(sixty)
    l["44a"], l["44b"] = whole(110 * n * share), whole(110 * sixty * share)
    l["47"] = total(l, "44a", "44b", "45", "46")
    l["48"] = max(ZERO, l["43"] - l["47"])
    l["54"] = total(l, "49", "50", "51", "52", "53")
    l["55"], l["56"] = max(ZERO, l["48"] - l["54"]), max(ZERO, l["54"] - l["48"])
    if l["58"] > l["56"]:
        raise refuse('State DE Schedules', '58', f"{p} line 58 cannot be more than the line 56 overpayment.", f"{p} line 58 cannot be more than the line 56 overpayment.")
    owed = l["55"] + l["57"] + l["58"] + l["59"] - l["56"]
    l["60"], l["61"] = max(ZERO, owed), max(ZERO, -owed)


_BOTH = {"1": "federal agi", "2": "other state bond interest", "3": "fiduciary adjustment", "5": "us interest", "6": "pension exclusion",
         "7": "delaware refund fiduciary nol", "8a": "social security and lump sums", "8b": "529 and able contribution", "11": "exclusion 60 or over",
         "13": "itemized deductions pit rsa line 17b", "14": "foreign taxes paid", "15": "charitable mileage", "16": "labor dues",
         "18": "pit crs adjustment", "25": "lump sum tax", "28": "other state tax credit", "29": "firefighter credit", "30": "other nonrefundable credits",
         "31": "half of federal child care credit", "34": "earned income credit", "35": "withholding", "36": "estimated and extension payments",
         "37": "s corporation payments", "38": "refundable business credits", "39": "real estate capital gains payments"}


@sheet("DE", "Delaware PIT-RES filing status 4", "; ".join(f"{n}s spouse {w}; {n}y your {w}" for n, w in _BOTH.items())
       + "; 43 contributions; 44 applied to 2026; 45 penalties and interest", signed="1s 1y 3s 3y 7s 7y", itemize=False,
       spouse_age_65_or_blind_boxes=0, your_age_65_or_blind_boxes=0, spouse_exemptions=1, your_exemptions=1, spouse_age_60_boxes=0, your_age_60_boxes=0)
def compute_pitres_combined(l, itemize, spouse_age_65_or_blind_boxes, your_age_65_or_blind_boxes, spouse_exemptions, your_exemptions,
                            spouse_age_60_boxes, your_age_60_boxes):
    """Two separate returns on one form: s is column A (spouse), y is column B (you). Both must itemize or both take the standard deduction."""
    require_state_package("DE")
    p = "Delaware PIT-RES filing status 4"
    for c, old, n, sixty in (("s", spouse_age_65_or_blind_boxes, spouse_exemptions, spouse_age_60_boxes),
                             ("y", your_age_65_or_blind_boxes, your_exemptions, your_age_60_boxes)):
        old, n, sixty = count(p, "65 or older or blind boxes", old, 2), count(p, "exemptions", n), count(p, "60 or older boxes", sixty, 1)
        t = lambda *lines: total(l, *(k + c for k in lines))
        l["4" + c] = t("1", "2", "3")
        l["9" + c] = t("5", "6", "7", "8a", "8b")
        l["10" + c] = l["4" + c] - l["9" + c]
        l["12" + c] = l["10" + c] - l["11" + c]
        l["17" + c] = t("13", "14", "15", "16")
        l["19" + c] = max(ZERO, l["17" + c] - l["18" + c])
        if itemize and old:
            raise refuse('State DE Schedules', '21', f"{p} line 21 is not allowed with itemized deductions.", f"{p} line 21 is not allowed with itemized deductions.")
        l["20" + c] = l["19" + c] if itemize else Decimal(3250)
        l["21" + c] = Decimal(2500 * old)
        l["22" + c] = t("20", "21")
        l["23" + c] = max(ZERO, l["12" + c] - l["22" + c])
        l["24" + c] = tax(str(l["23" + c]))
        l["26" + c] = t("24", "25")
        l["27a" + c], l["27b" + c] = Decimal(110 * n), Decimal(110 * sixty)
        l["32" + c] = t("27a", "27b", "28", "29", "30", "31")
        l["33" + c] = max(ZERO, l["26" + c] - l["32" + c])
        l["40" + c] = t("35", "36", "37", "38", "39")
        paid = l["34" + c] + l["40" + c]
        l["41" + c], l["42" + c] = max(ZERO, l["33" + c] - paid), max(ZERO, paid - l["33" + c])
    net = l["41s"] + l["41y"] - l["42s"] - l["42y"]
    if l["44"] and l["44"] > -net:
        raise refuse('State DE Schedules', '44', f"{p} line 44 cannot be more than the net overpayment of both columns.", f"{p} line 44 cannot be more than the net overpayment of both columns.")
    owed = net + l["43"] + l["44"] + l["45"]
    l["46"], l["47"] = max(ZERO, owed), max(ZERO, -owed)


_A = ("1 medical and dental; 2 federal agi; 5a state and local income taxes; 5b general sales taxes; 5c real estate taxes; 5d personal property taxes; "
      "6 other taxes; 8a mortgage interest form 1098; 8b mortgage interest not on 1098; 8c points not on 1098; 9 investment interest; 11 gifts by cash; "
      "12 gifts not cash; 13 gift carryover; 15 casualty and theft; 16 other")


def _schedule_a(l, prefix, separate):
    if l["5a"] and l["5b"]:
        raise refuse('State DE Schedules', 'n/a', f"{prefix}: use income taxes (5a) or general sales taxes (5b), not both.", f"{prefix}: use income taxes (5a) or general sales taxes (5b), not both.")
    l["3"] = whole(max(ZERO, l["2"]) * Decimal("0.075"))
    l["4"] = max(ZERO, l["1"] - l["3"])
    l["5e"] = total(l, "5a", "5b", "5c", "5d")
    half = 2 if separate else 1
    limit = Decimal(40000 // half)
    if l["2"] > 500000 // half:
        limit = max(Decimal(10000 // half), limit - whole((l["2"] - 500000 // half) * Decimal("0.30")))
    l["5f"] = min(l["5e"], limit)
    l["7"] = l["5f"] + l["6"]
    l["8e"] = total(l, "8a", "8b", "8c")
    l["10"] = l["8e"] + l["9"]
    l["14"] = total(l, "11", "12", "13")
    return total(l, "4", "7", "10", "14", "15", "16")


@sheet("DE", "Delaware PIT-RSA", _A + "; 17bs spouse share for filing status 4", signed="2", married_filing_separately=False, filing_status_4=False)
def compute_pit_rsa(l, married_filing_separately, filing_status_4):
    require_state_package("DE")
    share = l.pop("17bs")
    l["17a"] = _schedule_a(l, "Delaware PIT-RSA", married_filing_separately)
    if filing_status_4:
        if share > l["17a"]:
            raise refuse('State DE Schedules', '17b', "Delaware PIT-RSA line 17b spouse share cannot be more than the total itemized deductions.", "Delaware PIT-RSA line 17b spouse share cannot be more than the total itemized deductions.")
        l["17bs"], l["17by"] = share, l["17a"] - share
    elif share:
        raise refuse('State DE Schedules', '17b', "Delaware PIT-RSA line 17b is only for filing status 4.", "Delaware PIT-RSA line 17b is only for filing status 4.")


@sheet("DE", "Delaware PIT-NSA", _A, signed="2", married_filing_separately=False)
def compute_pit_nsa(l, married_filing_separately):
    require_state_package("DE")
    l["17"] = _schedule_a(l, "Delaware PIT-NSA", married_filing_separately)


@sheet("DE", "Delaware PIT-RSS", "; ".join(f"{n}s spouse state {n} credit; {n}y your state {n} credit" for n in range(1, 6))
       + "; 12 pit res line 33 higher column; 13 federal earned income credit")
def compute_pit_rss(l):
    require_state_package("DE")
    for c in "sy":
        l["6" + c] = total(l, *(f"{n}{c}" for n in range(1, 6)))
    l["14"], l["15"] = whole(l["13"] * Decimal("0.045")), whole(l["13"] * Decimal("0.20"))
    if l["14"] >= l["12"]:
        l["16"] = l["14"]
    else:
        l["17"] = min(l["12"], l["15"])


@sheet("DE", "Delaware other-state credit worksheet", "1 agi from the other state; 2 delaware agi; 3 income there while a delaware resident; "
       "4 total income from the other state; 5 delaware tax; 6 other state tax net of credits", part_year_resident=False)
def compute_other_state_credit(l, part_year_resident):
    """PIT-RES line 28 (one state) or, for a part-year resident, PIT-NON line 45."""
    require_state_package("DE")
    l["7"] = ratio(l["1"], l["2"], 4)
    l["8"] = whole(l["5"] * l["7"])
    if part_year_resident:
        l["9"] = ratio(l["3"], l["4"], 4)
        l["10"] = whole(l["6"] * l["9"])
    else:
        if l["3"] or l["4"]:
            raise refuse('State DE Schedules', '3', "Delaware other-state credit lines 3 and 4 are only for a part-year resident.", "Delaware other-state credit lines 3 and 4 are only for a part-year resident.")
        l["10"] = l["6"]
    l["11"] = min(l["5"], l["8"], l["10"])
