"""North Dakota 2025 Schedule ND-1FA, tax under the 3-year averaging method for elected farm income, lines 1-23.

Source (pinned in data/nd-2025-sources-sha256.json): 28727-schedule-nd-1fa-2025.pdf (SFN 28727, 12-2025, sha256
1e9efa37...), read 2026-12-24:
  1 = Form ND-1 line 18; 2 = elected farm income from federal Schedule J line 2a (less any ND-1 line 6 exclusion for a
  net long-term capital gain in it; entered), not more than line 1; 3 = 1 - 2; 4 = 2025 tax on line 3 (ND-1 tax
  table); 5, 9, 13 = the 2022, 2023, 2024 base-year taxable income (may be negative; entered); 6 = 10 = 14 = 2 / 3.0;
  7 = 5 + 6 (not below zero), 11 = 9 + 10, 15 = 13 + 14 (may be negative); 8, 12, 16 = tax on 7, 11, 15 from the
  2022, 2023, 2024 rate schedules on page 4 (no tax below zero); 17 = 4 + 8 + 12 + 16; 19-21 = the base-year taxes
  (entered); 22 = 19 + 20 + 21; 23 = 18 - 22, to Form ND-1 line 20 (or Schedule ND-1NR line 22).
Whole dollars, 50 cents up. Line 6 is rounded to the dollar. Each base year uses that year's filing status.
Refused: an unreviewed input, an unknown filing status.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "North Dakota Schedule ND-1FA"
ZERO = Decimal("0")
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
# Page 4 rate schedules: (over, base tax, rate) for each base year and status ("mfj" also covers a surviving spouse).
_2022 = {"single": ((0, "0", "0.011"), (41775, "459.53", "0.0204"), (101050, "1668.74", "0.0227"), (210825, "4160.63", "0.0264"), (458350, "10695.29", "0.029")),
         "mfj": ((0, "0", "0.011"), (69700, "766.70", "0.0204"), (168450, "2781.20", "0.0227"), (256650, "4783.34", "0.0264"), (458350, "10108.22", "0.029")),
         "mfs": ((0, "0", "0.011"), (34850, "383.35", "0.0204"), (84225, "1390.60", "0.0227"), (128325, "2391.67", "0.0264"), (229175, "5054.11", "0.029")),
         "hoh": ((0, "0", "0.011"), (55900, "614.90", "0.0204"), (144400, "2420.30", "0.0227"), (233750, "4448.55", "0.0264"), (458350, "10377.99", "0.029"))}
_2023 = {"single": ((0, "0", "0"), (44725, "0", "0.0195"), (225975, "3534.38", "0.025")),
         "mfj": ((0, "0", "0"), (74750, "0", "0.0195"), (275100, "3906.93", "0.025")),
         "mfs": ((0, "0", "0"), (37375, "0", "0.0195"), (137550, "1953.41", "0.025")),
         "hoh": ((0, "0", "0"), (59950, "0", "0.0195"), (250550, "3716.70", "0.025"))}
_2024 = {"single": ((0, "0", "0"), (47150, "0", "0.0195"), (238200, "3725.48", "0.025")),
         "mfj": ((0, "0", "0"), (78775, "0", "0.0195"), (289975, "4118.40", "0.025")),
         "mfs": ((0, "0", "0"), (39375, "0", "0.0195"), (144975, "2059.20", "0.025")),
         "hoh": ((0, "0", "0"), (63175, "0", "0.0195"), (264100, "3918.04", "0.025"))}
SCHEDULES = {2022: _2022, 2023: _2023, 2024: _2024}


def _whole(x):
    return Decimal(x).quantize(Decimal("1"), ROUND_HALF_UP)


def base_year_tax(year, filing_status, taxable_income):
    """Tax on a revised base-year taxable income from the page 4 rate schedule (none on zero or less)."""
    require_state_package("ND")
    if filing_status not in STATUSES:
        raise ValueError(f"{_P}: unknown filing status {filing_status}.")
    rows = SCHEDULES[year]["mfj" if filing_status == "widowed" else filing_status]
    t = Decimal(str(taxable_income))
    if t <= 0:
        return ZERO
    over, base, rate = [r for r in rows if t > r[0]][-1]
    return _whole(Decimal(base) + (t - over) * Decimal(rate))


def _money(label, v, negative=False):
    try:
        x = _whole(Decimal(str(v if v not in (None, "") else "0").replace(",", "")))
    except Exception:
        raise ValueError(f"{_P} {label}: enter an amount.") from None
    if x < 0 and not negative:
        raise ValueError(f"{_P} {label}: enter an amount of zero or more.")
    return x


def compute_nd1fa(*, filing_status, nd1_line18, elected_farm_income, base_taxable_income, base_tax,
                  base_filing_status=None, reviewed=False):
    """base_taxable_income and base_tax: {2022: ..., 2023: ..., 2024: ...} (lines 5, 9, 13 and 19, 20, 21);
    base_filing_status: the filing status of each base year (default: this year's)."""
    require_state_package("ND")
    if reviewed is not True:
        raise ValueError(f"{_P} requires a reviewed input set.")
    if filing_status not in STATUSES:
        raise ValueError(f"{_P}: unknown filing status {filing_status}.")
    years = (2022, 2023, 2024)
    year = lambda k: int(str(k).lstrip("y"))          # the entry screen names them y2022, y2023, y2024
    for name, given in (("base_taxable_income", base_taxable_income), ("base_tax", base_tax)):
        if not isinstance(given, dict) or {year(k) for k in given} != set(years):
            raise ValueError(f"{_P} {name} takes the amounts for 2022, 2023 and 2024.")
    statuses = {y: filing_status for y in years}
    statuses.update({year(k): v for k, v in (base_filing_status or {}).items()})
    income = {year(k): v for k, v in base_taxable_income.items()}
    taxes = {year(k): v for k, v in base_tax.items()}
    from taxora.state_nd_nd1 import tax_on_taxable_income
    l = {"1": _money("line 1", nd1_line18)}
    l["2"] = min(_money("line 2", elected_farm_income), l["1"])
    l["3"] = l["1"] - l["2"]
    l["4"] = tax_on_taxable_income(filing_status=filing_status, taxable_income=str(l["3"]))
    l["6"] = l["10"] = l["14"] = _whole(l["2"] / Decimal("3.0"))
    for year, base, total, tax_line in ((2022, "5", "7", "8"), (2023, "9", "11", "12"), (2024, "13", "15", "16")):
        l[base] = _money(f"line {base}", income[year], negative=True)
        l[total] = l[base] + l["6"]
        if year == 2022:
            l[total] = max(ZERO, l[total])
        l[tax_line] = base_year_tax(year, statuses[year], l[total])
    l["17"] = l["18"] = l["4"] + l["8"] + l["12"] + l["16"]
    for year, line in ((2022, "19"), (2023, "20"), (2024, "21")):
        l[line] = _money(f"line {line}", taxes[year])
    l["22"] = l["19"] + l["20"] + l["21"]
    l["23"] = l["18"] - l["22"]
    return l
