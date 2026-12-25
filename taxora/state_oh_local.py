"""Ohio 2025 city income tax returns: Columbus IR-25, Cincinnati, Toledo (resident and nonresident), Dayton R-I, Akron IR, RITA Form 37, CCA 120-16-IR.

Sources: the 2025 forms and instructions pinned in data/oh-2025-sources-sha256.json (columbus-ir25, cincinnati, toledo-r, toledo-nr, dayton, akron-ir, rita37,
cca-ir with their instructions). RITA rates: data/local-oh-rita-2025-rates.json, from the 2025 tab of ritaohio.com/TaxRatesTable. Dollars and cents.
One engine for the resident credit: credit = credit factor x the lesser of the other city's tax or wages x credit limit, job by job.
  Columbus, Toledo, Dayton and Akron 2.5% with 100% credit up to 2.5%; Cincinnati 1.8% with credit up to 1.8%; RITA and CCA by city of residence.
  Losses never reduce wages. Balances and refunds of $10 or less are dropped. Nonresidents get no credit for another city's tax.
  CCA Schedule R: residence rate - credit factor x the lesser of the work city rate or the cap, rounded to a hundredth of a percent as printed.
Refused: unreviewed input, unknown cities, a RITA city whose tax began during 2025 (part-year rate), pass-through income taxed by a nonresident city
(RITA Schedule P), CCA cities when the form's own rules send losses to another worksheet, refund splits that do not add up.
Entered, not computed: penalties and interest, business apportionment percentages, loss carryforwards.
"""
import json
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path

from taxora._state_lines import ZERO
from taxora._state_sheet import sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_DATA = Path(__file__).resolve().parent.parent / "data" / "local-oh-rita-2025-rates.json"
# CCA instruction booklet page 9 and Schedule R: rate %, credit factor, cap on the work city rate that earns credit.
CCA = {name: tuple(Decimal(x) for x in row.split()) for name, row in {
    "Burton": "1 .5 1", "Clayton": "1.5 .5 1.5", "Cleveland": "2.5 1 2.5", "Dalton": "1.5 1 1.5", "Edon": "1.75 1 1.75", "Elida": ".75 0 0",
    "Geneva-on-the-Lake": "1.5 1 1", "Grand Rapids": "1 .5 1", "Grand River": "2 1 2", "Highland Hills": "2.5 1 2.5", "Linndale": "2 1 2",
    "Marble Cliff": "2 1 2", "Mentor-on-the-Lake": "2 1 2", "Montpelier": "1.6 1 1.6", "Munroe Falls": "2.25 1 2.25", "New Carlisle": "1.5 0 0",
    "New Madison": "1 1 1", "New Miami": "1.75 1 1.75", "New Paris": "1 1 .5", "North Baltimore": "1 0 0", "North Randall": "2.75 1 2.75",
    "Oakwood (Paulding County)": "1 1 1", "Obetz": "2.5 1 2.5", "Orwell": "1.5 1 1.5", "Paulding": "1.05 0 0", "Phillipsburg": "1.5 1 1",
    "Pitsburg": "1 0 0", "Riverside": "2.5 1 2.5", "Rock Creek": "1 1 1", "Russells Point": "1 0 0", "Seville": "1 0 0", "Shreve": "1 1 .5",
    "Somerset": "1 0 0", "South Russell": "1.25 .75 1.25", "Union": "1.5 1 1.5", "West Milton": "1.5 0 0"}.items()}
_CITIES = ("",) + tuple(CCA)
ENTRY_CHOICES = {"residence_city": _CITIES}


def _c(amount):
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _credit(wages, other_tax, limit, factor=Decimal(1)):
    """The shared credit: factor x the lesser of the other city's tax or wages x limit (a fraction)."""
    return min(other_tax, _c(wages * limit)) * factor


def _over_ten(amount):
    return amount if amount > 10 else ZERO


def _refund(l, prefix, overpaid, credit, refund):
    """`credit` is entered (applied to 2026); the rest of the overpayment is refunded."""
    if l[credit] > l[overpaid]:
        raise refuse('State OH Local', 'see message', f"{prefix} line {credit} cannot be more than the overpayment on line {overpaid}.", f"{prefix} line {credit} cannot be more than the overpayment on line {overpaid}.")
    l[refund] = _over_ten(l[overpaid] - l[credit])


def _loss_floor(l, prefix, loss, against):
    if l[loss] > max(ZERO, l[against]):
        raise refuse('State OH Local', 'see message', f"{prefix} line {loss} loss carryforward cannot be more than the income on line {against}.", f"{prefix} line {loss} loss carryforward cannot be more than the income on line {against}.")


@sheet("OH", "Columbus IR-25 page 2", "b2 w2 box 1; b3 w2 box 5; b4 w2 box 18; b6 columbus tax withheld; o tax withheld or paid to other cities; "
       "c1 wages under age 18; c2 income taxed in error; c3 wages of a full year at home; c4 disability payments; c5a interstate transportation wages; "
       "c6 vacation holiday sick days; c9 days worked outside columbus", cents=True, columbus_resident=True, intrastate_transportation_employee=False)
def compute_columbus_page_2(l, columbus_resident, intrastate_transportation_employee):
    """One copy for each employer. Page 1: b5 or c12 goes to line 1, b6 to line 5, b7 to line 6."""
    require_state_package("OH")
    p = "Columbus IR-25 page 2"
    if columbus_resident and (l["c5a"] or intrastate_transportation_employee or l["c9"]):
        raise refuse('State OH Local', '5a', f"{p}: Part C lines 5a to 11 are only for nonresidents.", f"{p}: Part C lines 5a to 11 are only for nonresidents.")
    l["b5"] = max(l["b2"], l["b3"], l["b4"])
    l["b7"] = _credit(l["b5"], l["o"], Decimal("0.025")) if columbus_resident else ZERO
    l["c5b"] = _c(l["b5"] * Decimal("0.90")) if intrastate_transportation_employee else ZERO
    l["c7"] = max(ZERO, 260 - l["c6"])
    if l["c9"] > l["c7"]:
        raise refuse('State OH Local', '9', f"{p} line 9 days outside Columbus cannot be more than the {l['c7']} workdays on line 7.", f"{p} line 9 days outside Columbus cannot be more than the {l['c7']} workdays on line 7.")
    l["c8"] = _c(l["b5"] / l["c7"]) if l["c7"] else ZERO
    l["c10"] = l["c7"] - l["c9"]
    l["c11"] = _c(l["b5"] * l["c9"] / l["c7"]) if l["c7"] else ZERO
    l["c12"] = max(ZERO, l["b5"] - total(l, "c1", "c2", "c3", "c4", "c5a", "c5b", "c11"))


@sheet("OH", "Columbus IR-25", "1 w2 income; 5 columbus tax withheld; 6 tax withheld by other cities; 9 estimated payments and prior overpayment; "
       "11a credit to 2026; d1 self employment income; d2 rental income; d3 partnership or trust income; d4 farm and other income; d6 loss carryforward; "
       "d8 other city tax on self employment; d9 other city tax on rentals; d10 city tax paid by partnerships; d11 other city tax on farm and other income; "
       "d12 campaign contributions", signed="d1 d2 d3 d4", cents=True, columbus_resident=True, joint_return=False)
def compute_columbus_ir25(l, columbus_resident, joint_return):
    require_state_package("OH")
    p = "Columbus IR-25"
    if not columbus_resident and any(l[n] for n in ("6", "d3", "d8", "d9", "d10", "d11")):
        raise refuse('State OH Local', '6', f"{p}: line 6 and Part D lines 3 and 8 to 11 are only for Columbus residents.", f"{p}: line 6 and Part D lines 3 and 8 to 11 are only for Columbus residents.")
    l["d5"] = total(l, "d1", "d2", "d3", "d4")
    _loss_floor(l, p, "d6", "d5")
    l["d7"] = l["d5"] - l["d6"]
    for tax, income in (("d8", "d1"), ("d9", "d2"), ("d10", "d3"), ("d11", "d4")):
        l[tax] = _credit(max(ZERO, l[income]), l[tax], Decimal("0.025"))
    l["d12"] = min(l["d12"], Decimal(100 if joint_return else 50))
    l["d13"] = total(l, "d8", "d9", "d10", "d11", "d12")
    l["2"] = max(ZERO, l["d7"])
    l["3"] = l["1"] + l["2"]
    l["4"] = _c(l["3"] * Decimal("0.025"))
    if l["6"] > _c(l["1"] * Decimal("0.025")):
        raise refuse('State OH Local', '6', f"{p} line 6 cannot be more than 2.5 percent of the wages. Use the page 2 line 7 credit of each employer.", f"{p} line 6 cannot be more than 2.5 percent of the wages. Use the page 2 line 7 credit of each employer.")
    l["d13"] = l["7"] = min(l["d13"], max(ZERO, l["4"] - l["5"] - l["6"]))
    l["8"] = l["4"] - l["5"] - l["6"] - l["7"]
    balance = l["8"] - l["9"]
    l["10"] = balance if abs(balance) > 10 else ZERO
    l["11"] = max(ZERO, -l["10"])
    _refund(l, p, "11", "11a", "11b")


_JOBS = "; ".join(f"w{n} job {n} wages box 5; h{n} job {n} home city tax withheld; o{n} job {n} other city tax withheld" for n in range(1, 5))


def _jobs(l, rate, resident):
    """Return wages, home-city tax and the allowed credit over the four job rows."""
    l["w5"], l["h5"] = (total(l, *(c + str(n) for n in range(1, 5))) for c in "wh")
    l["o5"] = sum((_credit(l[f"w{n}"], l[f"o{n}"], rate) for n in range(1, 5)), ZERO) if resident else ZERO
    return l["w5"], l["h5"], l["o5"]


@sheet("OH", "Cincinnati return", _JOBS + "; 4 wages earned outside while not a resident; b1a schedule c income; b2a rental income; b3a partnership income; "
       "b4a other income; b1p schedule c cincinnati percent; b5 loss carryforward; 9b estimated payments; p other city tax on business income; 14 credit to 2026",
       signed="b1a b2a b3a b4a", cents=True, cincinnati_resident=True)
def compute_cincinnati(l, cincinnati_resident):
    """Residents leave the Schedule C percent blank (100%). Nonresidents enter rentals only of Cincinnati property."""
    require_state_package("OH")
    p, rate = "Cincinnati return", Decimal("0.018")
    if not cincinnati_resident and (l["b3a"] or l["p"]):
        raise refuse('State OH Local', 'n/a', f"{p}: partnership income and other-city credits are only for Cincinnati residents.", f"{p}: partnership income and other-city credits are only for Cincinnati residents.")
    if l["b1p"] > 100 or (not cincinnati_resident and l["b1a"] and not l["b1p"]):
        raise refuse('State OH Local', 'n/a', f"{p}: nonresidents enter the Schedule Y percent of Schedule C income, from 0 to 100.", f"{p}: nonresidents enter the Schedule Y percent of Schedule C income, from 0 to 100.")
    l["1"], l["9a"], other = _jobs(l, rate, cincinnati_resident)
    if l["4"] > l["1"]:
        raise refuse('State OH Local', '4', f"{p} line 4 cannot be more than the wages on line 1.", f"{p} line 4 cannot be more than the wages on line 1.")
    l["b1p"] = l["b1p"] or Decimal(100)
    l["b1c"] = _c(l["b1a"] * l["b1p"] / 100)
    for n in "234":
        l[f"b{n}c"] = l[f"b{n}a"]
    before = total(l, "b1c", "b2c", "b3c", "b4c")
    if l["b5"] > max(ZERO, before):
        raise refuse('State OH Local', '5', f"{p} Worksheet B line 5 loss carryforward cannot be more than the income.", f"{p} Worksheet B line 5 loss carryforward cannot be more than the income.")
    l["b6"] = l["6"] = before - l["b5"]
    l["5"] = l["1"] - l["4"]
    l["7"] = l["5"] + max(ZERO, l["6"])
    l["8"] = _c(l["7"] * rate)
    l["9c"] = other + _credit(max(ZERO, l["6"]), l["p"], rate)
    l["10"] = l["9a"] + l["9b"] + l["9c"]
    l["11"] = max(ZERO, l["8"] - l["10"]) if l["8"] - l["10"] >= 10 else ZERO
    l["12"] = max(ZERO, l["10"] - l["8"])
    _refund(l, p, "12", "14", "13")


def _toledo(l, p, credits, first):
    l["6"] = _c(l["5"] * Decimal("0.025"))
    names = [str(first + n) for n in range(7)]
    l[names[0]] = credits
    difference = l["6"] - credits
    l[names[1]] = _over_ten(max(ZERO, difference))
    l[names[4]] = l[names[1]] + l[names[2]] + l[names[3]]
    l[names[5]] = _over_ten(max(ZERO, -difference))


@sheet("OH", "Toledo resident return", _JOBS + "; b1 schedule c income; b2 rental income; b3 partnership income outside toledo; b4 other income; "
       "b5 w2g withholding; 3 loss carryforward; 9 tax paid to other cities; 10a estimated payments; 10b credit from 2024; "
       "13 underpayment assessment; 14 penalty and interest; 17 credit to 2026", signed="b1 b2 b3 b4", cents=True)
def compute_toledo_resident(l):
    require_state_package("OH")
    p, rate = "Toledo resident return", Decimal("0.025")
    l["1"], home, l["8"] = _jobs(l, rate, True)
    l["b6"] = total(l, "b1", "b2", "b3", "b4")
    l["2"] = max(ZERO, l["b6"])
    _loss_floor(l, p, "3", "2")
    l["4"] = l["2"] - l["3"]
    l["5"] = l["1"] + l["4"]
    l["7"] = home + min(l["b5"], _c(max(ZERO, l["b4"]) * rate))
    l["9"] = min(l["9"], _c(l["5"] * rate) - min(l["8"], _c(l["5"] * rate)))
    l["10c"] = l["10a"] + l["10b"]
    _toledo(l, p, l["7"] + l["8"] + l["9"] + l["10c"], 11)
    _refund(l, p, "16", "17", "18")


@sheet("OH", "Toledo nonresident return", "1 toledo wages; 7 toledo tax withheld; 8 other city tax while a toledo resident; b1 schedule c income; "
       "b1p schedule c toledo percent; b2 toledo rental income; b3 other toledo income; 3 loss carryforward; 9a estimated payments; 9b credit from 2024; "
       "12 underpayment assessment; 13 penalty and interest; 16 credit to 2026; v1 vacation days; v2 holidays; v3 sick days; v6 wages of the employer; "
       "v8 days worked outside toledo", signed="b1 b2 b3", cents=True, part_year_resident=False)
def compute_toledo_nonresident(l, part_year_resident):
    """v lines are the refund worksheet (page 3): Toledo wages = wages / workdays x days in Toledo, added to line 1."""
    require_state_package("OH")
    p = "Toledo nonresident return"
    if l["8"] and not part_year_resident:
        raise refuse('State OH Local', '8', f"{p} line 8 is only for a part-year Toledo resident.", f"{p} line 8 is only for a part-year Toledo resident.")
    if l["b1p"] > 100:
        raise refuse('State OH Local', 'n/a', f"{p}: the Toledo percent of Schedule C income is from 0 to 100.", f"{p}: the Toledo percent of Schedule C income is from 0 to 100.")
    if l["v6"]:
        l["v4"] = l["v1"] + l["v2"] + l["v3"]
        l["v5"] = max(ZERO, 260 - l["v4"])
        l["v9"] = l["v5"] - l["v8"]
        if l["v9"] < 0 or not l["v5"]:
            raise refuse('State OH Local', 'n/a', f"{p}: the days outside Toledo cannot be more than the {l['v5']} workdays.", f"{p}: the days outside Toledo cannot be more than the {l['v5']} workdays.")
        l["v7"] = _c(l["v6"] / l["v5"])
        l["v10"] = _c(l["v6"] * l["v9"] / l["v5"])
        l["1"] += l["v10"]
    l["b1d"] = _c(l["b1"] * l["b1p"] / 100)
    l["2"] = max(ZERO, l["b1d"] + l["b2"] + l["b3"])
    _loss_floor(l, p, "3", "2")
    l["4"] = l["2"] - l["3"]
    l["5"] = l["1"] + l["4"]
    l["8"] = min(l["8"], _c(l["1"] * Decimal("0.025")))
    l["9c"] = l["9a"] + l["9b"]
    _toledo(l, p, l["7"] + l["8"] + l["9c"], 10)
    _refund(l, p, "15", "16", "17")


@sheet("OH", "Dayton R-I", _JOBS + "; e1 schedule c; e2 schedule e; e3 form 4797; e4 form 1099 misc; e5 schedule k1; e6 other income; e7 loss carryforward; "
       "5c estimated and prior year credit; p other city tax on business income; 8 penalty and interest; 10a credit to 2026",
       signed="e1 e2 e3 e4 e5 e6", cents=True, dayton_resident=True)
def compute_dayton(l, dayton_resident):
    """Nonresidents enter only Dayton wages and Dayton (Schedule Y) business income."""
    require_state_package("OH")
    p, rate = "Dayton R-I", Decimal("0.025")
    if l["p"] and not dayton_resident:
        raise refuse('State OH Local', 'n/a', f"{p}: other-city credits are only for Dayton residents.", f"{p}: other-city credits are only for Dayton residents.")
    l["1"], l["5a"], l["5b"] = _jobs(l, rate, dayton_resident)
    l["e8"] = total(l, "e1", "e2", "e3", "e4", "e5", "e6")
    _loss_floor(l, p, "e7", "e8")
    l["2"] = max(ZERO, l["e8"] - l["e7"])
    l["3"] = l["1"] + l["2"]
    l["4"] = _c(l["3"] * rate)
    l["5d"] = _credit(l["2"], l["p"], rate)
    l["6"] = total(l, "5a", "5b", "5c", "5d")
    l["7"] = _over_ten(max(ZERO, l["4"] - l["6"]))
    l["9"] = l["7"] + l["8"]
    l["10"] = max(ZERO, l["6"] - l["4"])
    _refund(l, p, "10", "10a", "10b")


_AKRON = "bcdef"


@sheet("OH", "Akron IR", _JOBS + "; 3 wages outside akron while not a resident or under 18; 6c estimated payments; 6d prior year credit; 8 credit to 2026; "
       + "; ".join(f"r{n}{c} column {c} {w}" for c in "abcdef" for n, w in ((2, "city tax rate percent"), (3, "schedule c income"), (4, "schedule e income"),
                                                                       (5, "partnership income"), (6, "other income"), (10, "loss carryforward"), (16, "tax paid"))
                   if not (c == "a" and n in (2, 16))),
       signed=" ".join(f"r{n}{c}" for n in (3, 4, 5, 6) for c in "abcdef"), cents=True, akron_resident=True)
def compute_akron(l, akron_resident):
    """Page 2 column A is Akron, B to F are other cities; r16 is row A, tax paid or withheld (row letters A to D print there)."""
    require_state_package("OH")
    p, rate = "Akron IR", Decimal("0.025")
    if not akron_resident and any(l[f"r{n}{c}"] for n in (3, 4, 5, 6) for c in _AKRON):
        raise refuse('State OH Local', 'n/a', f"{p}: nonresidents report only Akron income in column A of page 2.", f"{p}: nonresidents report only Akron income in column A of page 2.")
    l["1"], l["6a"], jobs = _jobs(l, rate, akron_resident)
    l["r2a"] = Decimal("2.5")
    for c in "abcdef":
        l["r7" + c] = total(l, *(f"r{n}{c}" for n in (3, 4, 5, 6)))
        l["r8" + c], l["r9" + c] = max(ZERO, l["r7" + c]), max(ZERO, -l["r7" + c])
    for n in (7, 8, 9, 10):
        l[f"r{n}g"] = total(l, *(f"r{n}{c}" for c in "abcdef"))
    gain = l["r8g"]
    for c in "abcdef":
        share = l["r8" + c] / gain if gain else ZERO
        l["r11" + c] = (share * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        l["r12" + c], l["r13" + c] = _c(l["r9g"] * share), _c(l["r10g"] * share)
        l["r14" + c] = l["r12" + c] + l["r13" + c]
        l["r15" + c] = max(ZERO, l["r8" + c] - l["r14" + c])
        if c != "a":
            l["r17" + c], l["r18" + c] = _c(l["r15" + c] * rate), _c(l["r15" + c] * l["r2" + c] / 100)
            l["r19" + c] = min(l["r16" + c], l["r17" + c], l["r18" + c])
    l["r15g"] = l["2"] = total(l, *("r15" + c for c in "abcdef"))
    l["r19g"] = total(l, *("r19" + c for c in _AKRON))
    if l["3"] > l["1"]:
        raise refuse('State OH Local', '3', f"{p} line 3 cannot be more than the wages on line 1.", f"{p} line 3 cannot be more than the wages on line 1.")
    l["4"] = l["1"] + l["2"] - l["3"]
    l["5"] = _c(l["4"] * rate)
    l["6b"] = jobs + l["r19g"]
    l["6e"] = total(l, "6a", "6b", "6c", "6d")
    l["7"] = max(ZERO, l["6e"] - l["5"])
    l["10"] = _over_ten(max(ZERO, l["5"] - l["6e"]))
    _refund(l, p, "7", "8", "9")


@lru_cache(maxsize=1)
def _rita():
    return {name.lower(): (name, row) for name, row in json.loads(_DATA.read_text(encoding="utf-8"))["rates"].items()}


def _rita_row(city):
    """(rate, credit factor, credit limit) as fractions for a RITA member."""
    found = _rita().get(" ".join(str(city).split()).lower())
    if not found:
        raise refuse('State OH Local', 'n/a', f"RITA Form 37: {city!r} is not a RITA municipality in the 2025 table. Check the spelling at ritaohio.com/TaxRatesTable.", f"RITA Form 37: {city!r} is not a RITA municipality in the 2025 table. Check the spelling at ritaohio.com/TaxRatesTable.")
    name, row = found
    if len(row) > 3:
        raise refuse('State OH Local', 'n/a', f"RITA Form 37: {name} started its tax on {row[3]}, so a part-year rate is needed. File through RITA.", f"RITA Form 37: {name} started its tax on {row[3]}, so a part-year rate is needed. File through RITA.")
    return tuple(Decimal(x) / 100 for x in row)


@sheet("OH", "RITA Form 37", "; ".join(f"a{n} w2 {n} wages; b{n} w2 {n} work city tax withheld; c{n} w2 {n} home city tax withheld" for n in range(1, 5))
       + "; j23a schedule c home city; j23b schedule c no tax location; j24a rentals home city; j24b rentals no tax location; j25a other income home city; "
       "j25b other income no tax location; j26a partnership income home city; j26b partnership income no tax location; "
       + "; ".join(f"j27{c} location {n} income; j30{c} location {n} workplace loss carryforward; j32{c} location {n} tax rate percent if not in rita"
                   for c, n in zip("cdef", (3, 4, 5, 6))) + "; j28 home city loss carryforward; "
       "k1 wages in a rita work city without withholding; k3 wages in a work city outside rita without withholding; k4 that city tax rate percent; "
       "7b tax paid by partnership to home city; 13 estimated payments; 14 credit from 2024; 18 credit to 2026; 20a estimated tax for 2026",
       signed="j23a j23b j24a j24b j25a j25b j26a j26b j27c j27d j27e j27f", cents=True, residence_municipality="", work_city_1="", work_city_2="",
       work_city_3="", work_city_4="", location_3="", location_4="", location_5="", location_6="", rita_work_city_without_withholding="",
       pass_through_income_taxed_by_another_city=False)
def compute_rita37(l, residence_municipality, work_city_1, work_city_2, work_city_3, work_city_4, location_3, location_4, location_5, location_6,
                   rita_work_city_without_withholding, pass_through_income_taxed_by_another_city):
    """Leave the residence blank for a nonresident. Leave a work city blank when the work place had no city tax or was the home city."""
    require_state_package("OH")
    p = "RITA Form 37"
    if pass_through_income_taxed_by_another_city:
        raise refuse('State OH Local', 'n/a', f"{p}: Schedule P and Worksheet R (partnership income taxed by another city) are not supported.", f"{p}: Schedule P and Worksheet R (partnership income taxed by another city) are not supported.")
    resident = bool(str(residence_municipality).strip())
    rate, factor, limit = _rita_row(residence_municipality) if resident else (ZERO, ZERO, ZERO)
    if not resident and any(l[n] for n in ("j23a", "j23b", "j24a", "j24b", "j25a", "j25b", "j26a", "j26b", "j28", "7b")):
        raise refuse('State OH Local', 'n/a', f"{p}: enter the RITA municipality of residence for home-city income.", f"{p}: enter the RITA municipality of residence for home-city income.")
    places = dict(zip("cdef", (location_3, location_4, location_5, location_6)))
    home = str(residence_municipality).strip().lower()
    l["a5"], l["b5"], l["c5"] = (total(l, *(c + str(n) for n in range(1, 5))) for c in "abc")
    # Schedule J. Columns c to f are locations 3 to 6.
    for c in "ab":
        l["j27" + c] = total(l, "j23" + c, "j24" + c, "j25" + c, "j26" + c)
    rates = {}
    for c, place in places.items():
        l["j31" + c], l["j33" + c] = ZERO, ZERO
        if not l["j27" + c]:
            continue
        if not str(place).strip() or str(place).strip().lower() == home:
            raise refuse('State OH Local', 'n/a', f"{p} Schedule J: name each work location in columns 3 to 6, not the home city.", f"{p} Schedule J: name each work location in columns 3 to 6, not the home city.")
        if l["j30" + c] > max(ZERO, l["j27" + c]):
            raise refuse('State OH Local', '30', f"{p} line 30 carryforward cannot be more than the location's income.", f"{p} line 30 carryforward cannot be more than the location's income.")
        member = " ".join(str(place).split()).lower() in _rita()
        rates[c] = _rita_row(place)[0] if member else l["j32" + c] / 100
        l["j31" + c] = max(ZERO, l["j27" + c] - l["j30" + c])
        if member:
            l["j33" + c] = _over_ten(_c(l["j31" + c] * rates[c]))
    l["j27g"] = total(l, *("j27" + c for c in "abcdef"))
    l["j33g"] = l["11"] = total(l, *("j33" + c for c in "cdef"))
    l["j29"] = l["j27g"] - l["j28"]
    # Schedule K and Worksheet L.
    l["k2"] = ZERO
    if l["k1"]:
        l["k2"] = _c(l["k1"] * _rita_row(rita_work_city_without_withholding)[0])
    l["k34"] = l["10"] = l["k2"]
    l["k35"] = _c(l["k3"] * l["k4"] / 100)
    gains = {c: max(ZERO, l["j27" + c]) for c in "abcdef"}
    losses = sum((max(ZERO, -l["j27" + c]) for c in "abcdef"), ZERO) + l["j28"]
    l["k36"], potential = ZERO, ZERO
    for c, work_rate in rates.items() if resident else ():
        row7 = max(ZERO, gains[c] - (losses * gains[c] / sum(gains.values()) if any(gains.values()) else ZERO))
        row10 = min(row7, l["j31" + c])
        row12 = ZERO if l["j31" + c] * work_rate <= 10 else row10
        row14 = _c(row12 * work_rate)
        l["k36"] += row14
        potential += min(row14, _c((row12 if row14 else ZERO) * limit))
    l["37"] = l["k37"] = l["k34"] + l["k35"] + l["k36"]
    # Section B.
    l["1a"] = l["a5"] if resident else ZERO
    l["1b"] = max(ZERO, l["j29"]) if resident else ZERO
    l["2"] = l["1a"] + l["1b"]
    l["3"] = _c(l["2"] * rate)
    l["4a"], l["4b"] = (l["b5"], l["37"]) if resident else (ZERO, ZERO)
    l["5a"] = l["4a"] + l["4b"]
    cities = (work_city_1, work_city_2, work_city_3, work_city_4)
    for n, city in enumerate(cities, 1):
        if l[f"b{n}"] and not str(city).strip():
            raise refuse('State OH Local', 'n/a', f"{p}: name the work city of W-2 {n}, because it withheld work city tax.", f"{p}: name the work city of W-2 {n}, because it withheld work city tax.")
    l["5b"] = (sum((_credit(l[f"a{n}"], l[f"b{n}"], limit) for n in range(1, 5)), ZERO) + _credit(l["k1"], l["k34"], limit)
               + _credit(l["k3"], l["k35"], limit) + potential)
    l["5c"] = min(l["5a"], l["5b"])
    l["6"] = _c(l["5c"] * factor)
    l["7a"] = l["c5"]
    l["8"] = l["6"] + l["7a"] + l["7b"]
    l["9"] = l["3"] - l["8"]
    l["12"] = max(ZERO, l["9"] + l["10"] + l["11"])
    l["15"] = l["13"] + l["14"]
    l["16"] = _over_ten(max(ZERO, l["12"] - l["15"]))
    l["17"] = max(ZERO, l["15"] - l["12"])
    _refund(l, p, "17", "18", "19")
    l["20b"] = _c(l["20a"] / 4)
    l["21"] = max(ZERO, l["20b"] - l["18"])
    l["22"] = l["16"] + l["21"]


def _cca_rate(city):
    if city not in CCA:
        raise refuse('State OH Local', 'n/a', f"CCA return: {city!r} is not a CCA municipality. Members are {', '.join(CCA)}.", f"CCA return: {city!r} is not a CCA municipality. Members are {', '.join(CCA)}.")
    return CCA[city]


def _adjusted(city, work_percent):
    """Schedule R: the residence rate left after the credit, in percent."""
    rate, factor, cap = _cca_rate(city)
    return (rate - factor * min(work_percent, cap)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@sheet("OH", "CCA return", "; ".join(f"{n}a work city {n} taxable income; {n}b work city {n} rate percent if not in cca; {n}c work city {n} tax withheld or paid; "
                                     f"{n}d work city {n} prior year credit; {n}e work city {n} estimates paid" for n in range(1, 5))
       + "; 14a income where no city taxes; 14c residence tax withheld; 14d residence prior year credit; 14e residence estimates paid; "
       "11a employment credit to 2026; 16a residence credit to 2026; 13 employment estimate due; 17 residence estimate due",
       cents=True, residence_city="", work_city_1="", work_city_2="", work_city_3="", work_city_4="", business_losses_in_several_cities=False)
def compute_cca(l, residence_city, work_city_1, work_city_2, work_city_3, work_city_4, business_losses_in_several_cities):
    """Combine wages and profits by city, each city once. The column numbers of Section A are 2 to 8; Section B is line 14."""
    require_state_package("OH")
    p = "CCA return"
    if business_losses_in_several_cities:
        raise refuse('State OH Local', 'n/a', f"{p}: use the CCA Resident Business/Rental Income Worksheet, which is not supported.", f"{p}: use the CCA Resident Business/Rental Income Worksheet, which is not supported.")
    names = [str(n).strip() for n in (work_city_1, work_city_2, work_city_3, work_city_4)]
    if len({n for n in names if n}) != len([n for n in names if n]):
        raise refuse('State OH Local', 'n/a', f"{p}: list each work city only once.", f"{p}: list each work city only once.")
    if residence_city:
        _cca_rate(residence_city)
    elif any(l[n] for n in ("14a", "14c", "14d", "14e")):
        raise refuse('State OH Local', '14', f"{p}: choose the CCA city of residence for line 14.", f"{p}: choose the CCA city of residence for line 14.")
    credit = l["10h"] = l["15b"] = ZERO
    l["15a"] = l["14a"] if residence_city else ZERO
    residence_tax = _c(l["14a"] * _adjusted(residence_city, ZERO) / 100) if residence_city else ZERO
    for n, city in enumerate(names, 1):
        income = l[f"{n}a"]
        if income and not city:
            raise refuse('State OH Local', 'n/a', f"{p}: name work city {n}.", f"{p}: name work city {n}.")
        member = city in CCA
        percent = CCA[city][0] if member else l[f"{n}b"]
        l[f"{n}b"] = percent if income else ZERO
        l[f"{n}f"] = _c(income * percent / 100)
        due = l[f"{n}f"] - l[f"{n}c"] - l[f"{n}d"] - l[f"{n}e"]
        due = due if member and abs(due) > 10 else ZERO
        l[f"{n}h"] = due
        l["10h"] += max(ZERO, due)
        credit += max(ZERO, -due)
        if residence_city and income and city != residence_city:
            l["15a"] += income
            residence_tax += _c(income * _adjusted(residence_city, percent) / 100)
    for column in "acdef":
        l["10" + column] = total(l, *(f"{n}{column}" for n in range(1, 5)))
    l["11"] = credit
    l["15b"] = residence_tax
    due = residence_tax - l["14c"] - l["14d"] - l["14e"]
    l["15h"] = due if due > 10 else ZERO
    l["16"] = -due if due < -10 else ZERO
    _refund(l, p, "11", "11a", "11b")
    _refund(l, p, "16", "16a", "16b")
    l["18"] = l["10h"] + l["13"] + l["15h"] + l["17"]
