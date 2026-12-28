"""Missouri 2025 schedules that go with the MO-1040: MO-A, MO-NRI, MO-CR (with Schedule 1), MO-PTS and MO-WFTC.

Sources (pinned in data/mo-2025-sources-sha256.json): the 2025 forms and MO-1040 Instructions_2025.pdf (pages 9-20, 33-41 and the property tax
credit chart on pages 50-52). Whole dollars.
  MO-A Part 2: 12 = federal itemized deductions + social security, railroad, Medicare and self-employment tax - net state income taxes. When the
  federal state and local tax deduction was limited, line 11 comes from the worksheet: (income taxes - earnings taxes) / all state and local
  taxes x the allowed amount. The form rounds nothing on worksheet line 5; the percentage is kept to a whole percent as on the other Missouri lines.
  MO-A Part 3: public pension up to $47,633 less the social security deduction; private pension up to $6,000 each less income above $32,000
  combined, $25,000 single, head of household or widow(er), $16,000 separate; social security in full (62 or older, or disability).
  Percentages (MO-NRI line 3, MO-CR lines 8 and 3): whole percent, exact below 0.5%, at most 100.
  MO-PTS chart: with net household income to $14,300 the credit is the tax paid (at most $1,100). Above it, the chart falls by $25 for each $25 of
  tax below the top column, so only its first column is kept here (every cell of the three pages was compared with that rule).
  MO-WFTC: 20% of the federal earned income credit, limited to the tax left after lines 42 and 43.
Refused: unreviewed input, unknown status, limits exceeded, a part-year resident under MO-PTS box A, investment income above $4,400,
married filing separately or a dependent for the MO-WFTC.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import REQUIRED, sheet, span
from taxora.release_scope import require_state_package
from taxora.state_mo_1040 import STATUSES
from .diagnostics import refuse

PRIVATE_LIMIT = {"mfj": 32000, "single": 25000, "hoh": 25000, "widowed": 25000, "mfs": 16000}
# First column (tax paid 1,076 to 1,100) of the property tax credit chart; rows of $300 from 14,301.
CHART = (1078, 1069, 1059, 1049, 1039, 1028, 1016, 1005, 993, 980, 968, 954, 941, 927, 913, 898, 883, 868, 852, 836, 819, 802, 785, 767, 749, 731, 712,
         693, 673, 653, 633, 613, 591, 570, 548, 526, 504, 481, 457, 434, 410, 385, 361, 335, 310, 284, 258, 231, 204, 177, 149, 121, 95)
ENTRY_CHOICES = {"housing": ("owned all year", "rented or owned part of the year")}


def percent(top, bottom):
    """Whole percent, or the exact percentage when it is under one half percent; never above 100."""
    require_state_package("MO")
    if bottom <= 0:
        return Decimal(100) if top > 0 else ZERO
    exact = max(ZERO, top * 100 / bottom)
    if exact < Decimal("0.5"):
        return exact.quantize(Decimal("0.0001"))
    return min(Decimal(100), whole(exact))


def property_tax_credit(net_income, tax_paid):
    require_state_package("MO")
    if net_income <= 14300:
        return tax_paid
    top = CHART[(int(net_income) - 14301) // 300]
    return Decimal(max(0, top - 25 * ((1100 - int(tax_paid)) // 25)))


def _columns(text):
    out = []
    for part in text.split(";"):
        line, _sep, words = part.strip().partition(" ")
        out += [f"{line}y {words}", f"{line}s spouse {words}"]
    return "; ".join(out)


@sheet("MO", "Missouri MO-A Part 1", _columns(
    "1 other state municipal interest; 2 partnership fiduciary nol other; 3 nonqualified 529; 4 food pantry; 5 nonresident property tax; "
    "6 nonqualified able; 8 exempt federal interest; 9 state tax refund; 10 military retirement; 11 partnership railroad military other; "
    "12 contributions to 529; 13 health insurance premiums; 14 depreciation adjustment; 15 contributions to able; 16 agriculture disaster relief; "
    "17 business income deduction; 18 capital gain"))
def compute_mo_a(l):
    require_state_package("MO")
    for c in "ys":
        l["7" + c] = sum((l[f"{n}{c}"] for n in range(1, 7)), ZERO)
        l["19" + c] = sum((l[f"{n}{c}"] for n in range(8, 19)), ZERO)


@sheet("MO", "Missouri MO-A Part 2", "1 federal itemized deductions; 2 social security tax; 3 spouse social security tax; 4 railroad retirement tax; "
       "5 spouse railroad retirement tax; 6 medicare tax; 7 self employment tax; 9 state and local income taxes; 10 earnings taxes in line 9; "
       "w1 all state and local taxes line 5d; w2 state and local income taxes line 5a; w3 earnings taxes in line 5a; w6 allowed taxes line 5e",
       state_and_local_taxes_were_limited=False)
def compute_mo_a_itemized(l, state_and_local_taxes_were_limited):
    require_state_package("MO")
    l["8"] = span(l, "1", "7")
    if state_and_local_taxes_were_limited:
        if l["9"] or l["10"]:
            raise refuse('State MO Schedules', '9', "Missouri MO-A Part 2: with the worksheet, lines 9 and 10 are zero.", "Missouri MO-A Part 2: with the worksheet, lines 9 and 10 are zero.")
        if l["w3"] > l["w2"] or l["w2"] > l["w1"] or l["w6"] > l["w1"]:
            raise refuse('State MO Schedules', '2', "Missouri MO-A worksheet: line 2 is part of line 1, line 3 is part of line 2, and line 6 is not above line 1.", "Missouri MO-A worksheet: line 2 is part of line 1, line 3 is part of line 2, and line 6 is not above line 1.")
        l["w4"] = l["w2"] - l["w3"]
        l["w5"] = percent(l["w4"], l["w1"])
        l["w7"] = l["11"] = whole(l["w6"] * l["w5"] / 100)
    else:
        if l["w1"] or l["w2"] or l["w6"]:
            raise refuse('State MO Schedules', 'n/a', "Missouri MO-A worksheet is only for a limited state and local tax deduction.", "Missouri MO-A worksheet is only for a limited state and local tax deduction.")
        if l["10"] > l["9"]:
            raise refuse('State MO Schedules', '10', "Missouri MO-A Part 2 line 10 cannot be more than line 9.", "Missouri MO-A Part 2 line 10 cannot be more than line 9.")
        l["11"] = l["9"] - l["10"]
    l["12"] = max(ZERO, l["8"] - l["11"])


@sheet("MO", "Missouri MO-A Part 3", "a1y public pension; a1s spouse public pension; b1 missouri agi; b2 taxable social security; "
       "b6y private pension; b6s spouse private pension; c1y taxable social security; c1s spouse taxable social security; "
       "c2y taxable social security disability; c2s spouse taxable social security disability", filing_status=REQUIRED,
       age_62_or_older=False, spouse_age_62_or_older=False)
def compute_mo_a_pension(l, filing_status, age_62_or_older, spouse_age_62_or_older):
    require_state_package("MO")
    if filing_status not in STATUSES:
        raise refuse('State MO Schedules', 'n/a', "Missouri MO-A filing status must be one of " + ", ".join(STATUSES) + ".", "Missouri MO-A filing status must be one of " + ", ".join(STATUSES) + ".")
    for c, old in (("y", age_62_or_older), ("s", spouse_age_62_or_older)):
        if l["c1" + c] and not old:
            raise refuse('State MO Schedules', '1', "Missouri MO-A Section C line 1 needs a person 62 or older. Disability benefits go on line 2.", "Missouri MO-A Section C line 1 needs a person 62 or older. Disability benefits go on line 2.")
        if l["c1" + c] and l["c2" + c]:
            raise refuse('State MO Schedules', '1', "Missouri MO-A Section C: use line 1 or line 2 for one person, not both.", "Missouri MO-A Section C: use line 1 or line 2 for one person, not both.")
        l["c3" + c] = l["a3" + c] = l["c1" + c] + l["c2" + c]
        l["a2" + c] = min(l["a1" + c], Decimal(47633))
        l["a4" + c] = max(ZERO, l["a2" + c] - l["a3" + c])
        l["b7" + c] = min(l["b6" + c], Decimal(6000))
    l["c4"] = l["c3y"] + l["c3s"]
    l["a5"] = l["a4y"] + l["a4s"]
    l["b3"] = l["b1"] - l["b2"]
    l["b4"] = Decimal(PRIVATE_LIMIT[filing_status])
    l["b5"] = max(ZERO, l["b3"] - l["b4"])
    l["b8"] = l["b7y"] + l["b7s"]
    l["b9"] = max(ZERO, l["b8"] - l["b5"])
    l["total"] = l["a5"] + l["b9"] + l["c4"]


_NRI = ("a wages; b interest; c dividends; d state tax refunds; e alimony; f business income; g capital gain or loss; h other gains; i ira distributions; "
        "j pensions; k schedule e; l farm income; m unemployment; n social security; o other income; q federal adjustments; "
        "s missouri additions; t missouri subtractions")


@sheet("MO", "Missouri MO-NRI", "; ".join(p.strip().split(" ", 1)[0] + c + " " + w + p.strip().split(" ", 1)[1] for c, w in (("1", ""), ("2", "spouse "))
                                         for p in _NRI.split(";")) + "; 2y total missouri agi; 2s spouse total missouri agi",
       signed="f1 g1 h1 k1 l1 o1 f2 g2 h2 k2 l2 o2")
def compute_mo_nri(l):
    """Part B lines carry 1 (yourself) or 2 (spouse) after the letter. Lines 2Y and 2S are MO-1040 lines 5Y and 5S."""
    require_state_package("MO")
    for n, c in (("1", "y"), ("2", "s")):
        l["p" + n] = sum((l[x + n] for x in "abcdefghijklmno"), ZERO)
        l["r" + n] = l["p" + n] - l["q" + n]
        l["u" + n] = l["r" + n] + l["s" + n] - l["t" + n]
        l["1" + c] = max(ZERO, l["u" + n])
        if l["1" + c] and not l["2" + c]:
            raise refuse('State MO Schedules', '2', "Missouri MO-NRI Part C line 2 needs the total adjusted gross income (MO-1040 line 5).", "Missouri MO-NRI Part C line 2 needs the total adjusted gross income (MO-1040 line 5).")
        l["3" + c] = percent(l["1" + c], l["2" + c])


@sheet("MO", "Missouri MO-CR", _columns("1 missouri agi mo1040 line 5; 2 missouri tax mo1040 line 30; 3 federal agi from the other state; 4 additions; "
                                          "6 subtractions; 10 tax imposed by the other state"))
def compute_mo_cr(l):
    require_state_package("MO")
    for c in "ys":
        l["5" + c] = l["3" + c] + l["4" + c]
        l["7" + c] = max(ZERO, l["5" + c] - l["6" + c])
        l["8" + c] = percent(l["7" + c], l["1" + c])
        l["9" + c] = whole(l["2" + c] * l["8" + c] / 100)
        l["11" + c] = min(l["9" + c], l["10" + c])


@sheet("MO", "Missouri MO-CR Schedule 1", _columns("1 missouri agi mo1040 line 5; 2 s corporation income not taxed there; 4 missouri tax mo1040 line 30"))
def compute_mo_cr_1(l):
    require_state_package("MO")
    for c in "ys":
        l["3" + c] = percent(l["2" + c], l["1" + c])
        l["5" + c] = whole(l["4" + c] * l["3" + c] / 100)


@sheet("MO", "Missouri MO-PTS", "1 mo1040 line 6; 2 nontaxable social security; 3 pensions interest and rent not in line 1; 4 railroad retirement; "
       "5 veterans benefits; 6 public assistance; 7 nonbusiness losses; 11 property tax paid; 12 twenty percent of rent paid", signed="1",
       married_filing_combined=False, housing="owned all year", sixty_five_or_older_but_part_year_resident=False)
def compute_mo_pts(l, married_filing_combined, housing, sixty_five_or_older_but_part_year_resident):
    require_state_package("MO")
    if sixty_five_or_older_but_part_year_resident:
        raise refuse('State MO Schedules', 'n/a', "Missouri MO-PTS box A (65 or older) needs a full-year Missouri resident.", "Missouri MO-PTS box A (65 or older) needs a full-year Missouri resident.")
    if housing not in ENTRY_CHOICES["housing"]:
        raise refuse('State MO Schedules', 'n/a', "Missouri MO-PTS housing must be one of " + ", ".join(ENTRY_CHOICES["housing"]) + ".", "Missouri MO-PTS housing must be one of " + ", ".join(ENTRY_CHOICES["housing"]) + ".")
    owned = housing == ENTRY_CHOICES["housing"][0]
    l["8"] = span(l, "1", "7")
    l["9"] = Decimal((4000 if owned else 2000) if married_filing_combined else 0)
    l["10"] = max(ZERO, l["8"] - l["9"])
    if l["10"] > (30000 if owned else 27200):
        raise refuse('State MO Schedules', 'n/a', f"Missouri MO-PTS: net household income over ${30000 if owned else 27200:,} is not eligible for the property tax credit.", f"Missouri MO-PTS: net household income over ${30000 if owned else 27200:,} is not eligible for the property tax credit.")
    l["11"], l["12"] = min(l["11"], Decimal(1100)), min(l["12"], Decimal(750))
    l["13"] = min(l["11"] + l["12"], Decimal(1100))
    l["14"] = property_tax_credit(l["10"], l["13"])


@sheet("MO", "Missouri MO-WFTC", "5 federal earned income credit; 7 mo1040 line 36 total tax; 8 mo1040 lines 42 and 43", filing_status=REQUIRED,
       investment_income="0", claimed_as_dependent=False)
def compute_mo_wftc(l, filing_status, investment_income, claimed_as_dependent):
    require_state_package("MO")
    if filing_status not in STATUSES:
        raise refuse('State MO Schedules', 'n/a', "Missouri MO-WFTC filing status must be one of " + ", ".join(STATUSES) + ".", "Missouri MO-WFTC filing status must be one of " + ", ".join(STATUSES) + ".")
    if filing_status == "mfs" or claimed_as_dependent:
        raise refuse('State MO Schedules', 'n/a', "Missouri MO-WFTC is not allowed for married filing separately or a person claimed as a dependent.", "Missouri MO-WFTC is not allowed for married filing separately or a person claimed as a dependent.")
    if Decimal(investment_income or 0) > 4400:
        raise refuse('State MO Schedules', 'n/a', "Missouri MO-WFTC is not allowed with investment income over $4,400.", "Missouri MO-WFTC is not allowed with investment income over $4,400.")
    l["6"] = whole(l["5"] * Decimal("0.20"))
    l["9"] = max(ZERO, l["7"] - l["8"])
    l["10"] = min(l["6"], l["9"])
