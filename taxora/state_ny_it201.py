"""New York 2025 Form IT-201 (full-year resident), with New York City resident tax: lines 19-80.

Sources (pinned in data/ny-2025-sources-sha256.json): 2025 IT-201 (fill-in) and instructions IT-201-I; the 2025 New
York State and City tax table page (tax.ny.gov) is the check for the under-$65,000 computation.
  24, 32, 33 = federal AGI + additions - subtractions; 34 = larger of itemized and the standard deduction
  ($8,000 single/MFS, $3,100 claimed, $16,050 joint/surviving spouse, $11,200 HOH); 36 = $1,000 per dependent;
  39 = tax table (taxable under $65,000: tax on the middle of each $50 row), rate schedule, or, with AGI over
  $107,650, the tax computation worksheets (10.9% of all taxable income over $25,000,000);
  40 = household credit tables 1-3; 47a = NYC table or rate schedule; 48 = NYC household tables 4-6; 69 = $63/$125
  up to $250,000; 69a = rate reduction up to $500,000 taxable income; 43-46, 49-54, 58, 61, 62, 76-80.
The table page rows of $50 are reproduced by the code (tax on the middle of the row with the printed bracket
bases, except the joint State column, which follows unrounded bases); every row of both tables was checked. Whole dollars, 50 cents up.
Refused: unreviewed input, part-year/nonresident (IT-203), unknown status, negative amounts, a claimed filer on a
joint return, NYC residents on a joint return where only one spouse lived in NYC (line 51), line 79 above 77.
Entered, not computed: federal AGI (line 19), 20-23, 25-31, itemized deduction, 41 (unless Form IT-112-R is given
as it112r, state_ny_it112r), 42, 45, 50, 51, 53, 54e,
55-57, 59, 60, 63-68, 70-75, 81-82. A range (20-23, 25-31, 55-57, 63-68, 70-71, 81-82) takes one total or each line
("63=500, 65=200"). Computed elsewhere: 34 state_ny_it196; 50, 54a-57 state_ny_city_taxes; 63, 65, 70 state_ny_credits;
64 state_ny_it216; 67 from Form IT-214 when given as it214 (state_ny_it214); 68 from Form IT-272 when
given as it272 (state_ny_it272); 65 or 66 from Form IT-209 when given as it209 (state_ny_it209); 81 from Form IT-2105.9 when
given as it2105_9 (state_ny_it2105_9); IT-201-ATT is entered as lines 42, 45, 51, 53, 71.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import form_lines, ZERO, count, detail, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "New York IT-201"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_STANDARD = {"single": 8000, "mfs": 8000, "mfj": 16050, "widowed": 16050, "hoh": 11200}
# (over, printed base, rate) rate schedules for the State (page 34) and City (page 40)
_SINGLE = ((0, 0, "0.04"), (8500, 340, "0.045"), (11700, 484, "0.0525"), (13900, 600, "0.055"),
           (80650, 4271, "0.06"), (215400, 12356, "0.0685"), (1077550, 71413, "0.0965"),
           (5000000, 449929, "0.103"), (25000000, 2509929, "0.109"))
_JOINT = ((0, 0, "0.04"), (17150, 686, "0.045"), (23600, 976, "0.0525"), (27900, 1202, "0.055"),
          (161550, 8553, "0.06"), (323200, 18252, "0.0685"), (2155350, 143754, "0.0965"),
          (5000000, 418263, "0.103"), (25000000, 2478263, "0.109"))
_HOH = ((0, 0, "0.04"), (12800, 512, "0.045"), (17650, 730, "0.0525"), (20900, 901, "0.055"),
        (107650, 5672, "0.06"), (269300, 15371, "0.0685"), (1616450, 107651, "0.0965"),
        (5000000, 434163, "0.103"), (25000000, 2494163, "0.109"))
_CITY = {
    "s": ((0, 0, "0.03078"), (12000, 369, "0.03762"), (25000, 858, "0.03819"), (50000, 1813, "0.03876")),
    "j": ((0, 0, "0.03078"), (21600, 665, "0.03762"), (45000, 1545, "0.03819"), (90000, 3264, "0.03876")),
    "h": ((0, 0, "0.03078"), (14400, 443, "0.03762"), (30000, 1030, "0.03819"), (60000, 2176, "0.03876"))}
# recapture bands: (taxable over, recapture base, incremental benefit)
_BANDS = {"j": ((161550, 333, 807), (323200, 1140, 2747), (2155350, 3887, 60350), (5000000, 64237, 32500)),
          "s": ((215400, 568, 1831), (1077550, 2399, 30172), (5000000, 32571, 32500)),
          "h": ((269300, 787, 2289), (1616450, 3076, 45261), (5000000, 48337, 32500))}


def _group(filing_status):
    return "j" if filing_status in ("mfj", "widowed") else "h" if filing_status == "hoh" else "s"


def _schedule(t, table, first_row):
    if t >= 65000:
        return whole(_exact(t, table))
    if t < first_row:
        return ZERO
    low, high = next((pair for pair in ((first_row, 25), (25, 50), (50, 100)) if t < pair[1]),
                     (int(t) // 50 * 50, int(t) // 50 * 50 + 50))
    row = Decimal(low + high) / 2
    if table is _JOINT:  # the joint table column follows the unrounded bracket bases
        total = ZERO
        for i, (over, _, rate) in enumerate(table):
            top = table[i + 1][0] if i + 1 < len(table) else row
            total += max(ZERO, min(row, Decimal(top)) - over) * Decimal(rate)
        return whole(total)
    return whole(_exact(row, table))


def _state_table(filing_status):
    return {"j": _JOINT, "h": _HOH, "s": _SINGLE}[_group(filing_status)]


def state_tax(*, filing_status, ny_agi, taxable_income):
    require_state_package("NY")
    status(_P, filing_status, STATUSES)
    agi, t = nonneg(_P, "line 33", ny_agi), nonneg(_P, "line 38", taxable_income)
    if agi <= 107650:
        return _schedule(t, _state_table(filing_status), 13)
    if agi > 25000000:
        return whole(t * Decimal("0.109"))
    group = _group(filing_status)
    base_tax = whole(_exact(t, _state_table(filing_status)))
    bands = [b for b in _BANDS[group] if t > b[0]]
    share = lambda amount: (amount / Decimal(50000)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if not bands:
        flat = whole(t * Decimal("0.055" if group == "j" else "0.06"))
        if agi >= 157650:
            return flat
        return base_tax + whole((flat - base_tax) * share(agi - 107650))
    threshold, recapture, benefit = bands[-1]
    return base_tax + recapture + whole(benefit * share(max(ZERO, min(agi - threshold, Decimal(50000)))))


def _exact(t, table):
    over, base, rate = ([band for band in table if t > band[0]] or [table[0]])[-1]
    return base + (t - over) * Decimal(rate)


def city_tax(*, filing_status, taxable_income):
    require_state_package("NY")
    status(_P, filing_status, STATUSES)
    return _schedule(nonneg(_P, "line 47", taxable_income), _CITY[_group(filing_status)], 18)


def household_credit(*, filing_status, federal_agi, dependents=0):
    require_state_package("NY")
    status(_P, filing_status, STATUSES)
    agi = signed(federal_agi)
    deps = count(_P, "dependents", dependents)
    if filing_status == "single":
        return Decimal(next((c for top, c in ((5000, 75), (6000, 60), (7000, 50), (20000, 45), (25000, 40),
                                              (28000, 20)) if agi <= top), 0))
    tops = (5000, 6000, 7000, 20000, 22000, 25000, 28000, 32000)
    if filing_status == "mfs":
        rows = ((45, 53, 60, 68, 75, 83, 90, 8), (38, 45, 53, 60, 68, 75, 83, 8), (33, 40, 48, 55, 63, 70, 78, 8),
                (30, 38, 45, 53, 60, 68, 75, 8), (30, 35, 40, 45, 50, 55, 60, 5), (25, 30, 35, 40, 45, 50, 55, 5),
                (20, 23, 25, 28, 30, 33, 35, 3), (10, 13, 15, 18, 20, 23, 25, 3))
    else:
        rows = tuple(tuple(first + step * i for i in range(7)) + (step,) for first, step in
                     ((90, 15), (75, 15), (65, 15), (60, 15), (60, 10), (50, 10), (40, 5), (20, 5)))
    people = deps + (2 if filing_status in ("mfj", "mfs") else 1)
    return _row(agi, people, tops, rows)


def city_household_credit(*, filing_status, federal_agi, dependents=0):
    require_state_package("NY")
    status(_P, filing_status, STATUSES)
    agi = signed(federal_agi)
    deps = count(_P, "dependents", dependents)
    if filing_status == "single":
        return Decimal(15 if agi <= 10000 else 10 if agi <= 12500 else 0)
    if filing_status == "mfs":
        rows = ((15, 30, 45, 60, 75, 90, 105, 15), (13, 25, 38, 50, 63, 75, 88, 13),
                (8, 15, 23, 30, 38, 45, 53, 8), (5, 10, 15, 20, 25, 30, 35, 5))
    else:
        rows = tuple(tuple(step * (i + 1) for i in range(7)) + (step,) for step in (30, 25, 15, 10))
    people = deps + (2 if filing_status in ("mfj", "mfs") else 1)
    return _row(agi, people, (15000, 17500, 20000, 22500), rows)


def _row(agi, people, tops, rows):
    for top, row in zip(tops, rows):
        if agi <= top:
            return Decimal(row[min(people, 7) - 1] + row[7] * max(0, people - 7))
    return ZERO


INCOME_BOXES = form_lines("1 Wages, salaries, tips; 2 Taxable interest; 3 Ordinary dividends; 4 State refunds; 5 Alimony received; "
                          "6 Business income (loss); 7 Capital gain (loss); 8 Other gains (losses); 9 Taxable IRA distributions; 10 Taxable pensions and annuities; "
                          "11 Rents, royalties, partnerships, S corporations, trusts; 12 Rental real estate included in line 11; 13 Farm income (loss); "
                          "14 Unemployment compensation; 15 Taxable social security; 16 Other income; 18 Federal adjustments to income")
ENTRY_TABLES = {
    "federal_income": INCOME_BOXES,
    "additions": form_lines("20 Interest on other states' bonds; 21 Public employee 414(h) contributions; "
                            "22 529 plan distributions; 23 Other (IT-225)"),
    "subtractions": form_lines("25 Taxable state refunds; 26 Government pensions; 27 Taxable social security; "
                               "28 U.S. government bond interest; 29 Pension and annuity exclusion; "
                               "30 529 plan deduction; 31 Other (IT-225)"),
    "mctmt": form_lines("54c Zone 1 tax; 54d Zone 2 tax"),
    "yonkers": form_lines("55 Resident surcharge; 56 Nonresident earnings tax (Y-203); 57 Part-year surcharge (IT-360.1)"),
    "refundable_credits": form_lines("63 Empire State child credit; 64 Child and dependent care credit; "
                                     "65 Earned income credit; 66 Noncustodial parent EIC; 67 Real property tax credit; "
                                     "68 College tuition credit"),
    "nyc_credits_refundable": form_lines("70 City earned income credit; 70a Other City credit; 71 Other refundable credits"),
    "penalties": form_lines("81 Estimated tax penalty; 82 Other penalties and interest"),
}
ENTRY_CAPTIONS = {"federal_agi": "Line 19: federal AGI, when lines 1-18 are not entered", "federal_income": "Lines 1-18",
                  "additions": "Lines 20-23: additions", "subtractions": "Lines 25-31: subtractions",
                  "refundable_credits": "Lines 63-68: refundable credits", "penalties": "Lines 81-82"}


def _federal(l, income, agi):
    """Line 19: the typed federal AGI, or the total of lines 1-11 and 13-16 less line 18."""
    if income is None:
        if agi is None:
            raise ValueError(f"{_P} needs federal AGI (line 19) or the federal income lines.")
        return signed(agi)
    lines = [str(i) for i in range(1, 17)] + ["18"]
    detail(_P, "federal income", income, lines, l, negative=lines[:-1])
    l["17"] = sum((l.get(k, ZERO) for k in lines if k not in ("12", "18")), ZERO)
    out = l["17"] - l.get("18", ZERO)
    if agi is not None and signed(agi) != out:
        raise ValueError(f"{_P} line 19 is {out} from the income lines but {signed(agi)} was entered.")
    return out


def _resident_credit(l, forms, entered, filing_status):
    """Form IT-112-R for each other authority (state_ny_it112r), onto line 41 (IT-112-R-I 2025, lines 25, 29,
    31, 32 and 34). Line 25 is line 39 (plus any IT-230 tax given as it230_tax) less the household credit on
    line 40; line 31 is line 39 plus IT-201-ATT line 21 (att_line21); line 32 is the household credit plus
    credits_before. The line 28 floor (the tax with the other authority's income left out) is, in my reading,
    line 39 refigured on New York AGI and taxable income each less line 22 column B, less the same household
    credit; give tax_if_excluded on a form to use another figure."""
    from taxora.state_ny_it112r import column_b_line22, compute_forms
    if entered not in (None, "", "0", 0):
        raise ValueError(f"{_P} line 41 comes from Form IT-112-R; don't enter resident_credit too.")

    def floor(entry):
        b22 = column_b_line22(entry)
        excl = state_tax(filing_status=filing_status, ny_agi=str(max(ZERO, l["33"] - b22)),
                         taxable_income=str(max(ZERO, l["38"] - b22)))
        return excl - l["40"]
    l["it112r"] = compute_forms(forms, line25=max(ZERO, l["39"] - l["40"]), line31=l["39"], line32=l["40"],
                                label=_P, floor=floor)
    return l["it112r"][0]["34"]


def compute_it201(*, filing_status, federal_agi=None, federal_income=None, additions="0", subtractions="0", itemized="0",
                  claimed_dependent=False, dependents=0, resident_credit="0", other_credits="0",
                  other_taxes="0", gifts_trust="0", nyc_resident=False, nyc_one_spouse_only=False, nyc_other_taxes="0", nyc_part_year_tax="0",
                  nyc_credits="0", mctmt="0", yonkers="0", use_tax="0", contributions="0",
                  refundable_credits="0", nyc_credits_refundable="0", state_withholding="0", nyc_withholding="0",
                  yonkers_withholding="0", estimated_payments="0", apply_to_estimates="0", penalties="0",
                  part_year_or_nonresident=False, it209=None, it2105_9=None, it112r=None, it214=None, it272=None, reviewed=False):
    require_state_package("NY")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    if claimed_dependent and filing_status in ("mfj", "widowed"):
        raise ValueError(f"{_P} a claimed filer on a joint return is not supported.")
    if nyc_one_spouse_only:
        raise ValueError(f"{_P} only one spouse living in New York City (line 51) is not supported.")
    n = lambda label, v: nonneg(_P, "line " + label, v)
    deps = count(_P, "dependents", dependents)
    l = {}
    d = lambda label, v, allowed: detail(_P, label, v, allowed.split(), l)
    l["19"] = _federal(l, federal_income, federal_agi)
    l["20-23"] = d("20-23", additions, "20 21 22 23")
    l["24"] = l["19"] + l["20-23"]
    l["25-31"] = l["32"] = d("25-31", subtractions, "25 26 27 28 29 30 31")
    l["33"] = l["19"] + l["20-23"] - l["25-31"]
    if l["33"] < 0:
        raise ValueError(f"{_P} negative New York adjusted gross income is not supported.")
    standard = Decimal(3100 if claimed_dependent else _STANDARD[filing_status])
    l["34"] = max(n("34 itemized", itemized), standard)
    l["35"] = max(ZERO, l["33"] - l["34"])
    l["36"] = Decimal(1000 * deps)
    l["37"] = l["38"] = max(ZERO, l["35"] - l["36"])
    l["39"] = state_tax(filing_status=filing_status, ny_agi=str(l["33"]), taxable_income=str(l["38"]))
    l["40"] = ZERO if claimed_dependent else household_credit(filing_status=filing_status,
                                                              federal_agi=str(l["19"]), dependents=deps)
    l["41"], l["42"] = n("41", resident_credit), n("42", other_credits)
    if it112r is not None:
        l["41"] = _resident_credit(l, it112r, resident_credit, filing_status)
    l["43"] = l["40"] + l["41"] + l["42"]
    l["44"] = max(ZERO, l["39"] - l["43"])
    l["45"] = n("45", other_taxes)
    l["46"] = l["44"] + l["45"]
    gifts = n("47 worksheet line 2", gifts_trust)
    if gifts and l["34"] == standard:
        raise ValueError(f"{_P} the line 47 gifts worksheet applies only when the gift was itemized.")
    l["47"] = max(ZERO, l["33"] + gifts - l["34"] - l["36"]) if nyc_resident else ZERO
    l["47a"] = city_tax(filing_status=filing_status, taxable_income=str(l["47"]))
    l["48"] = ZERO
    if nyc_resident and not claimed_dependent:
        l["48"] = city_household_credit(filing_status=filing_status, federal_agi=str(l["19"]), dependents=deps)
    l["49"] = max(ZERO, l["47a"] - l["48"])
    l["50"], l["51"] = n("50", nyc_part_year_tax), n("51", nyc_other_taxes)
    l["52"] = l["49"] + l["50"] + l["51"]
    l["53"] = n("53", nyc_credits)
    l["54"] = max(ZERO, l["52"] - l["53"])
    l["54e"] = d("54e", mctmt, "54c 54d")
    l["55-57"] = d("55-57", yonkers, "55 56 57")
    l["58"] = l["54"] + l["54e"] + l["55-57"]
    l["59"], l["60"] = n("59", use_tax), n("60", contributions)
    l["61"] = l["46"] + l["58"] + l["59"] + l["60"]
    l["62"] = l["61"]
    l["63-68"] = d("63-68", refundable_credits, "63 64 65 66 67 68")
    if it209 is not None:
        from taxora.state_ny_it209 import compute_it209
        given = dict(it209)
        if "38a" in dict(given.get("line38") or {}) or {"filing_status", "federal_agi", "household_credit", "reviewed"} & set(given):
            raise ValueError(f"{_P}: Form IT-209 takes the filing status, federal AGI and lines 38a and 40 from Form IT-201.")
        if any(k in l for k in ("65", "66")) or (l["63-68"] and not isinstance(refundable_credits, dict)):
            raise ValueError(f"{_P} lines 65 and 66 come from Form IT-209; give the other refundable credits line by line.")
        nyc_mfs_amount = given.pop("nyc_mfs_amount", None)
        given["line38"] = dict(given.get("line38") or {}, **{"38a": str(l["39"])})
        l["it209"] = compute_it209(filing_status=filing_status, federal_agi=str(l["19"]), household_credit=str(l["40"]),
                                   reviewed=True, **given)
        for line in ("65", "66"):
            if f"IT-201 line {line}" in l["it209"]:
                l[line] = l["it209"][f"IT-201 line {line}"]
                l["63-68"] += l[line]
    if it214 is not None:
        # Form IT-214 line 20 goes to line 67 (IT-214, 2025). Lines 1, 4 and 8 come from this return.
        from taxora.state_ny_it214 import compute_it214
        given = dict(it214)
        if {"federal_agi", "full_year_resident", "claimed_as_dependent", "reviewed"} & set(given):
            raise ValueError(f"{_P}: Form IT-214 takes federal AGI, residency and the dependent answer from Form IT-201.")
        if "67" in l or (refundable_credits not in (None, "", "0", 0) and not isinstance(refundable_credits, dict)):
            raise ValueError(f"{_P} line 67 comes from Form IT-214; give the other refundable credits line by line.")
        l["it214"] = compute_it214(federal_agi=str(l["19"]), full_year_resident=True,
                                   claimed_as_dependent=bool(claimed_dependent), reviewed=True, **given)
        l["67"] = l["it214"]["20"]
        l["63-68"] += l["67"]
    if it272 is not None:
        # Form IT-272 line 5 or 7 goes to line 68 unless the itemized deduction is elected (IT-272, 2025).
        from taxora.state_ny_it272 import compute_it272
        given = dict(it272)
        if {"claimed_as_dependent", "full_year_resident", "filing_status", "ny_agi", "reviewed"} & set(given):
            raise ValueError(f"{_P}: Form IT-272 takes the filing status, line 33 and the dependent answer from Form IT-201.")
        if "68" in l or (refundable_credits not in (None, "", "0", 0) and not isinstance(refundable_credits, dict)):
            raise ValueError(f"{_P} line 68 comes from Form IT-272; give the other refundable credits line by line.")
        l["it272"] = compute_it272(claimed_as_dependent=bool(claimed_dependent), full_year_resident=True,
                                   filing_status=filing_status, ny_agi=str(l["33"]), reviewed=True, **given)
        l["68"] = l["it272"]["credit"]
        l["63-68"] += l["68"]
    l["69"] = l["69a"] = ZERO
    if nyc_resident and not claimed_dependent:
        if l["19"] <= 250000:
            l["69"] = Decimal(125 if filing_status in ("mfj", "widowed") else 63)
        if l["47"] <= 500000:
            limit, base = {"j": (21600, 37), "s": (12000, 21), "h": (14400, 25)}[_group(filing_status)]
            l["69a"] = whole(l["47"] * Decimal("0.00171")) if l["47"] <= limit else whole(
                base + (l["47"] - limit) * Decimal("0.00228"))
    l["70-71"] = d("70-71", nyc_credits_refundable, "70 70a 71")
    if it209 is not None and nyc_resident and dict(it209).get("federal_eic") not in (None, ""):
        # IT-209 Schedule C (NYC EIC, Worksheet C): line 45 goes to line 70 (IT-209-I 2025).
        from taxora.state_ny_it209 import compute_schedule_c
        if "70" in l or (nyc_credits_refundable not in (None, "", "0", 0) and not isinstance(nyc_credits_refundable, dict)):
            raise ValueError(f"{_P} line 70 comes from Form IT-209 Schedule C; give lines 70a and 71 line by line.")
        l["it209"]["schedule_c"] = sc = compute_schedule_c(federal_eic=str(dict(it209)["federal_eic"]), ny_agi=str(l["33"]),
                                                           mfs_amount=nyc_mfs_amount, reviewed=True)
        l["70"] = sc["45"]
        l["70-71"] += l["70"]
    l["72"], l["73"] = n("72", state_withholding), n("73", nyc_withholding)
    l["74"], l["75"] = n("74", yonkers_withholding), n("75", estimated_payments)
    l["76"] = sum((l[k] for k in ("63-68", "69", "69a", "70-71", "72", "73", "74", "75")), ZERO)
    l["81-82"] = d("81-82", penalties, "81 82")
    if it2105_9 is not None:
        from taxora.state_ny_it2105_9 import compute_it2105_9
        given = dict(it2105_9)
        if "81" in l or (l["81-82"] and not isinstance(penalties, dict)):
            raise ValueError(f"{_P} line 81 comes from Form IT-2105.9; give line 82 on its own.")
        if {"line1", "refundable_credits", "withholding", "taxes_subject_to"} & set(given):
            raise ValueError(f"{_P}: Form IT-2105.9 takes lines 1-14 from Form IT-201.")
        subject = 1 + bool(nyc_resident) + bool(l.get("55-57"))
        l["it2105_9"] = compute_it2105_9(
            line1=str(l["61"] - l["59"] - l["60"]), withholding=str(l["72"] + l["73"] + l["74"]),
            refundable_credits=str(l["63-68"] + l["69"] + l["69a"] + l["70-71"]), taxes_subject_to=subject, **given)
        l["81"] = l["it2105_9"]["penalty"]
        l["81-82"] += l["81"]
    net = l["76"] - l["61"] - l["81-82"]
    l["77"], l["80"] = max(ZERO, net), max(ZERO, -net)
    l["79"] = n("79", apply_to_estimates)
    if l["79"] > l["77"]:
        raise ValueError(f"{_P} line 79 cannot exceed the line 77 overpayment.")
    l["78"] = l["77"] - l["79"]
    return l


from taxora.entry_state_tables import record as _record, rows as _rows, tuples as _tuples  # noqa: E402
from taxora.state_ny_it209 import ELIGIBILITY as _ELIGIBLE  # noqa: E402

_COLS4 = _record(("a", "Column A"), ("b", "Column B"), ("c", "Column C"), ("d", "Column D"))
from taxora.state_ny_it112r import ENTRY_TABLE as _IT112R  # noqa: E402
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "it112r": _IT112R,
    "it214": _record(("same_residence_six_months", "IT-214 line 2: same residence six months or more", "bool"),
                     ("property_over_85000", "Line 3: real property worth more than $85,000", "bool"),
                     ("exempt_residence", "Line 5: residence completely exempt from property tax", "bool"),
                     ("nursing_home", "Line 6: lived in a nursing home", "bool"),
                     ("age_65_or_older", "Line 7: you, your spouse or a dependent 65 or older", "bool"),
                     ("rent_paid", "Line 11: rent paid"), ("rent_includes", "Line 12: what the rent includes"),
                     ("months_rented", "Line 13: months rent was paid", "count"),
                     ("property_taxes", "Line 15: real property taxes paid"), ("special_assessments", "Line 16: special assessments")),
    "it272": _record(("students", "IT-272 Part 1: eligible students", _rows(
                         ("expenses", "H: qualified tuition, net of scholarships and aid"),
                         ("undergraduate", "G: undergraduate tuition", "bool"),
                         ("filer_or_spouse", "The student is you or your spouse", "bool"),
                         ("dependent_on_this_return", "D: claimed as a dependent on this return", "bool"))),
                     ("elect_itemized", "Line 8: elect the itemized deduction instead", "bool"),
                     ("it196_line45", "IT-196 line 45 (Worksheet 1 line 3)"),
                     ("it196_line47", "IT-196 line 47 (Worksheet 1 line 2)")),
    "it209": _record(("earned_income", "IT-209 line 16: earned income"), ("investment_income", "Investment income"),
                     ("eligibility", "IT-209 Part 1 (each must be yes)", _record(*((k, k.replace("_", " ").capitalize(), "bool") for k in _ELIGIBLE))),
                     ("form_2555", "Filing federal Form 2555", "bool"), ("mfs_separated", "Married filing separately: lived apart", "bool"),
                     ("federal_eic", "Federal EIC (Schedule B)"), ("nyc_mfs_amount", "Worksheet C line 4: NYC EIC you claim (separate return)"), ("line38", "IT-209 lines 38b and 38c", _record(("38b", "Line 38b"), ("38c", "Line 38c")))),
    "it2105_9": _record(("star_credit", "IT-2105.9 line 7a: STAR credit received"),
                        ("prior_year_tax", "Line 16: 2024 tax less credits (blank with no full-year 2024 return)"),
                        ("prior_agi_over_limit", "2024 New York AGI over $150,000 ($75,000 separate)", "bool"),
                        ("short_method", "Part 2, short method", _record(("estimated_payments", "Estimated tax paid"), ("days_paid_early", "Days the underpayment was paid before April 15, 2026", "count"))),
                        ("regular_method", "Part 3, regular method", _record(("payments", "Estimated tax payments with their dates", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
                                                                             ("withheld", "Withholding actually withheld in each period", _COLS4),
                                                                             ("annualized_line25", "Line 25 from the annualized worksheets", _COLS4))))}
