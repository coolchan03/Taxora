"""Schedule D Tax Worksheet (Form 1040 line 16), tax years 2018-2025.

Sources (pinned): 2025 Instructions for Schedule D (Form 1040), pages 15-16,
https://www.irs.gov/pub/irs-prior/i1040sd--2025.pdf (sha256 650643a6...); 2024 instructions
(i1040sd--2024.pdf, pinned); 2022 and 2023 Instructions for Schedule D
(https://www.irs.gov/pub/irs-prior/i1040sd--2022.pdf, sha256
b2a22372524dd9b16721a2e1c92416235393c1972b321d89691b968da1d825c5; and
i1040sd--2023.pdf, sha256 c7f1e7207e2a2c04fcc15f1555ab156c4c7dbda60d1332b87ceecace8e7cd68b),
pinned in data/irs-2018-2023-pdf-sha256.json. The 2018-2021 instructions were added for this
build: i1040sd--2018.pdf (sha256 81a6c60a..., PDF pages 19-20), i1040sd--2019.pdf (sha256
9813ea59..., pages 16-17), i1040sd--2020.pdf (sha256 6dc26fbf..., pages 16-17) and
i1040sd--2021.pdf (sha256 a5c20b71..., pages 16-17), all pinned in the same manifest. Each
year's thresholds are printed on that year's worksheet; they are never carried from one year to
another:
- 2025: line 15 $48,350 single/MFS, $96,700 MFJ/QSS, $64,750 HOH; line 19 $197,300 single/MFS/HOH,
  $394,600 MFJ/QSS; line 26 $533,400 single, $300,000 MFS, $600,050 MFJ/QSS, $566,700 HOH.
- 2024: line 15 $47,025 single/MFS, $94,050 MFJ/QSS, $63,000 HOH; line 19 $191,950
  single/MFS/HOH, $383,900 MFJ/QSS; line 26 $518,900 single, $291,850 MFS, $583,750 MFJ/QSS,
  $551,350 HOH.
- 2023: line 15 $44,625 single/MFS, $89,250 MFJ/QSS, $59,750 HOH; line 19 $182,100
  single/MFS/HOH, $364,200 MFJ/QSS; line 26 $492,300 single, $276,900 MFS, $553,850 MFJ/QSS,
  $523,050 HOH.
- 2022: line 15 $41,675 single/MFS, $83,350 MFJ/QSS, $55,800 HOH; line 19 $170,050
  single/MFS/HOH, $340,100 MFJ/QSS; line 26 $459,750 single, $258,600 MFS, $517,200 MFJ/QSS,
  $488,500 HOH.
- 2021: line 15 $40,400 single/MFS, $80,800 MFJ/QSS, $54,100 HOH; line 19 $164,925 single/MFS,
  $329,850 MFJ/QSS, $164,900 HOH; line 26 $445,850 single, $250,800 MFS, $501,600 MFJ/QSS,
  $473,750 HOH.
- 2020: line 15 $40,000 single/MFS, $80,000 MFJ/QSS, $53,600 HOH; line 19 $163,300 single/MFS/HOH,
  $326,600 MFJ/QSS; line 26 $441,450 single, $248,300 MFS, $496,600 MFJ/QSS, $469,050 HOH.
- 2019: line 15 $39,375 single/MFS, $78,750 MFJ/QSS, $52,750 HOH; line 19 $160,725 single/MFS,
  $321,450 MFJ/QSS, $160,700 HOH; line 26 $434,550 single, $244,425 MFS, $488,850 MFJ/QSS,
  $461,700 HOH.
- 2018 (different printed layout): line 15 $38,600 single/MFS, $77,200 MFJ/QSS, $51,700 HOH;
  line 18b $157,500 single/MFS/HOH, $315,000 MFJ/QSS; line 24 $425,800 single, $239,500 MFS,
  $479,000 MFJ/QSS, $452,400 HOH. The 2018 worksheet uses lines 18a, 18b and 18c instead of
  lines 18-20 and ends at line 45: line 42 is the tax on line 19, line 43 adds lines 29, 32, 38,
  41 and 42, line 44 is the tax on line 1 and line 45 is the smaller of lines 43 and 44. Lines
  21-41 are skipped when lines 1 and 16 are the same (line 42 still uses line 19).

Default behavior (ordinary Form 1040 line 16): lines 44 and 46 (2018: lines 42 and 44) use the
year's Tax Table under $100,000 and the Tax Computation Worksheet above it. For 2018-2023 that is
taxora.prior_years.engine.tax (its pinned Tax Table and computation worksheet); 2024/2025 use
individual_regular_tax.ordinary_tax. Schedule J uses the printed prior-year Tax Rate Schedules
instead, so pass rate_schedules=True when the caller is Schedule J: the 2022/2023
Schedule J instructions say to use the Tax Rate Schedules on SDTW lines 34/36 and 42/44, and
the 2024 instructions say the same for lines 44/46. rate_schedules is refused for 2018-2021
(no Schedule J rate-schedule path). A forced worksheet (force=True) is for the Schedule J rule
that requires this worksheet when elected farm income includes net capital gain, even when
Schedule D lines 18 and 19 are zero.

Use it on Form 1040 when Schedule D line 18 (28% rate gain) or line 19 (unrecaptured section 1250
gain) is more than zero and lines 15 and 16 are gains, or when Form 4952 line 4g has an amount.
Otherwise the Qualified Dividends and Capital Gain Tax Worksheet applies
(individual_regular_tax.preferential_tax). Amounts are integer cents; each rate line rounds half
up to the cent, as the QDCGT worksheet does. Form 2555 filers (Foreign Earned Income Tax
Worksheet) are refused. Calculation only.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from .individual_payroll import WorkpaperError, rate, usd, guided
from .individual_regular_tax import ordinary_tax, status_check

PRIOR_TAX_YEARS = (2018, 2019, 2020, 2021)
RATE_SCHEDULE_YEARS = (2022, 2023, 2024, 2025)
LINE15 = {"single": 4835000, "mfs": 4835000, "mfj": 9670000, "qss": 9670000, "hoh": 6475000}
LINE19 = {"single": 19730000, "mfs": 19730000, "mfj": 39460000, "qss": 39460000, "hoh": 19730000}
LINE26 = {"single": 53340000, "mfs": 30000000, "mfj": 60005000, "qss": 60005000, "hoh": 56670000}
THRESHOLDS = {
    2025: (LINE15, LINE19, LINE26),
    2024: ({"single": 4702500, "mfs": 4702500, "mfj": 9405000, "qss": 9405000, "hoh": 6300000},
           {"single": 19195000, "mfs": 19195000, "mfj": 38390000, "qss": 38390000, "hoh": 19195000},
           {"single": 51890000, "mfs": 29185000, "mfj": 58375000, "qss": 58375000, "hoh": 55135000}),
    2023: ({"single": 4462500, "mfs": 4462500, "mfj": 8925000, "qss": 8925000, "hoh": 5975000},
           {"single": 18210000, "mfs": 18210000, "mfj": 36420000, "qss": 36420000, "hoh": 18210000},
           {"single": 49230000, "mfs": 27690000, "mfj": 55385000, "qss": 55385000, "hoh": 52305000}),
    2022: ({"single": 4167500, "mfs": 4167500, "mfj": 8335000, "qss": 8335000, "hoh": 5580000},
           {"single": 17005000, "mfs": 17005000, "mfj": 34010000, "qss": 34010000, "hoh": 17005000},
           {"single": 45975000, "mfs": 25860000, "mfj": 51720000, "qss": 51720000, "hoh": 48850000}),
    2021: ({"single": 4040000, "mfs": 4040000, "mfj": 8080000, "qss": 8080000, "hoh": 5410000},
           {"single": 16492500, "mfs": 16492500, "mfj": 32985000, "qss": 32985000, "hoh": 16490000},
           {"single": 44585000, "mfs": 25080000, "mfj": 50160000, "qss": 50160000, "hoh": 47375000}),
    2020: ({"single": 4000000, "mfs": 4000000, "mfj": 8000000, "qss": 8000000, "hoh": 5360000},
           {"single": 16330000, "mfs": 16330000, "mfj": 32660000, "qss": 32660000, "hoh": 16330000},
           {"single": 44145000, "mfs": 24830000, "mfj": 49660000, "qss": 49660000, "hoh": 46905000}),
    2019: ({"single": 3937500, "mfs": 3937500, "mfj": 7875000, "qss": 7875000, "hoh": 5275000},
           {"single": 16072500, "mfs": 16072500, "mfj": 32145000, "qss": 32145000, "hoh": 16070000},
           {"single": 43455000, "mfs": 24442500, "mfj": 48885000, "qss": 48885000, "hoh": 46170000}),
    # 2018: (line 15, line 18b, line 24). Lines 18a/18b/18c replace lines 18-20.
    2018: ({"single": 3860000, "mfs": 3860000, "mfj": 7720000, "qss": 7720000, "hoh": 5170000},
           {"single": 15750000, "mfs": 15750000, "mfj": 31500000, "qss": 31500000, "hoh": 15750000},
           {"single": 42580000, "mfs": 23950000, "mfj": 47900000, "qss": 47900000, "hoh": 45240000}),
}
SD_SOURCE_SHA256 = {
    2018: "81a6c60af453218d751e17978ed937b3480eb582a4e5eaaef6e3e3dca4c0463c",
    2019: "9813ea5989f86431d8337214de3495e24542e7b42af5807479d03618611db99c",
    2020: "6dc26fbfab554df0d00cc53b288e05cf87992c88db769e1391dde907da5b7e4c",
    2021: "a5c20b717f0543a480c9e661b467004f2e36f8f5d64c9373302125c0439da609",
    2022: "b2a22372524dd9b16721a2e1c92416235393c1972b321d89691b968da1d825c5",
    2023: "c7f1e7207e2a2c04fcc15f1555ab156c4c7dbda60d1332b87ceecace8e7cd68b",
}


def need(ok, msg):
    if not ok:
        raise guided("Schedule D (Form 1040)", "Tax Worksheet",
            msg,
            "Correct the worksheet input this message names, then recompute.")


def _prior_ordinary(taxable_cents, status, tax_year):
    """Tax Table / Tax Computation Worksheet for 2018-2021 from taxora.prior_years.engine."""
    from decimal import Decimal as _D, ROUND_HALF_UP as _R
    from .prior_years.engine import PriorYearError, tax as prior_tax
    try:
        due = prior_tax(tax_year, status, _D(taxable_cents) / _D(100))
    except PriorYearError as exc:
        need(False, f"{tax_year} tax could not be figured: {exc}")
    cents_due = int((due * 100).to_integral_value(rounding=_R))
    return cents_due, {"method": "prior_year_tax_table_or_computation_worksheet",
                       "tax_year": tax_year, "taxable_income": usd(taxable_cents)}


def _rate_schedule_tax(taxable_cents, status, tax_year):
    """Schedule J's printed prior-year Tax Rate Schedules for SDTW lines 44/46."""
    from .schedule_j_1040 import _tax
    due = _tax(tax_year, status, Decimal(taxable_cents) / Decimal(100))
    cents_value = int((due * 100).to_integral_value(rounding=ROUND_HALF_UP))
    return cents_value, {"method": "tax_rate_schedule", "taxable_income": usd(taxable_cents)}


def schedule_d_tax(taxable, qualified_dividends, sd15, sd16, sd18, sd19, status,
                   f4952_4g=0, f4952_4e=0, form_2555=False, tax_year=2025,
                   force=False, rate_schedules=False):
    """Return (tax in cents, worksheet trace).

    force=True runs the worksheet without the normal Form 1040 trigger check; Schedule J
    uses it when elected farm income includes net capital gain (line 2b > 0).
    rate_schedules=True uses the printed Schedule J Tax Rate Schedules for lines 44/46
    instead of the Form 1040 Tax Table/Tax Computation Worksheet.
    """
    status_check(status)
    need(tax_year in THRESHOLDS, "The Schedule D Tax Worksheet is built for 2018 through 2025.")
    need(type(force) is bool and type(rate_schedules) is bool, "force and rate_schedules must be true or false.")
    if rate_schedules:
        need(tax_year in RATE_SCHEDULE_YEARS,
             "rate_schedules is available only for the 2022-2025 Schedule J tax rate schedules.")
    line15_top, line19_top, line26_top = THRESHOLDS[tax_year]
    need(not form_2555, "Form 2555 filers need the Foreign Earned Income Tax Worksheet, not built.")
    for v in (taxable, qualified_dividends, sd15, sd16, sd18, sd19, f4952_4g, f4952_4e):
        need(type(v) is int, "Exact integer cents required.")
    need(all(v >= 0 for v in (qualified_dividends, sd18, sd19, f4952_4g, f4952_4e)),
         "Qualified dividends, lines 18-19 and Form 4952 lines 4e/4g can't be negative.")
    need(taxable > 0, "Form 1040 line 15 is zero or less; figure line 16 without this worksheet.")
    if not force:
        need(not ((sd15 <= 0 or sd16 <= 0) and not qualified_dividends),
             "Schedule D line 15 or 16 is zero or less with no qualified dividends; use the tax table.")
        gains = sd15 > 0 and sd16 > 0
        need((gains and (sd18 > 0 or sd19 > 0)) or f4952_4g > 0,
             "Schedule D Tax Worksheet not required; use the Qualified Dividends and Capital Gain Tax Worksheet.")
    else:
        gains = sd15 > 0 and sd16 > 0
    need(sd18 + sd19 <= max(0, sd16) or not gains,
         "Schedule D lines 18 and 19 can't be more than the net gain on line 16.")
    l = {1: taxable, 2: qualified_dividends, 3: f4952_4g, 4: f4952_4e}
    l[5] = max(0, l[3] - l[4])
    l[6] = max(0, l[2] - l[5])
    l[7] = max(0, min(sd15, sd16))  # lines 15 and 16 are gains here, or 4952 only
    l[8] = min(l[3], l[4])
    l[9] = max(0, l[7] - l[8])
    l[10] = l[6] + l[9]
    l[11] = sd18 + sd19
    l[12] = min(l[9], l[11])
    l[13] = l[10] - l[12]
    l[14] = max(0, l[1] - l[13])
    l[15] = line15_top[status]
    l[16] = min(l[1], l[15])
    l[17] = min(l[14], l[16])
    if tax_year == 2018:
        # The 2018 worksheet uses lines 18a, 18b and 18c (not lines 18-20) and ends at
        # line 45.  Lines 19 and 20 are the amounts the later layout carries on lines 21
        # and 22; lines 21-41 shift down by two and line 42 is the tax on line 19.
        c = dict(l)
        c["18a"] = max(0, c[1] - c[10])
        c["18b"] = min(c[1], line19_top[status])
        c["18c"] = min(c[14], c["18b"])
        c["19"] = max(c["18a"], c["18c"])
        c["20"] = c[16] - c[17]
        skipped = []
        for k in range(21, 42):
            c[k] = 0
        if c[1] == c[16]:
            skipped = list(range(21, 42))
        else:
            c[21] = min(c[1], c[13])
            c[22] = c["20"]
            c[23] = max(0, c[21] - c[22])
            c[24] = line26_top[status]
            c[25] = min(c[1], c[24])
            c[26] = c["19"] + c["20"]
            c[27] = max(0, c[25] - c[26])
            c[28] = min(c[23], c[27])
            c[29] = rate(c[28], 15, 100)
            c[30] = c[22] + c[28]
            if c[1] == c[30]:
                skipped = list(range(31, 42))
            else:
                c[31] = c[21] - c[30]
                c[32] = rate(c[31], 20, 100)
                if not sd19:
                    skipped += list(range(33, 39))
                else:
                    c[33] = min(c[9], sd19)
                    c[34] = c[10] + c["19"]
                    c[35] = c[1]
                    c[36] = max(0, c[34] - c[35])
                    c[37] = max(0, c[33] - c[36])
                    c[38] = rate(c[37], 25, 100)
                if not sd18:
                    skipped += [39, 40, 41]
                else:
                    c[39] = c["19"] + c["20"] + c[28] + c[31] + c[37]
                    c[40] = c[1] - c[39]
                    need(c[40] >= 0, "Schedule D Tax Worksheet line 40 is negative; check lines 18 and 19.")
                    c[41] = rate(c[40], 28, 100)
        ordinary = _prior_ordinary
        c[42], trace42 = ordinary(c["19"], status, tax_year)
        c[43] = c[29] + c[32] + c[38] + c[41] + c[42]
        c[44], trace44 = ordinary(c[1], status, tax_year)
        c[45] = min(c[43], c[44])
        lines = {str(k): usd(v) for k, v in c.items()
                 if not (isinstance(k, int) and k in skipped)}
        return c[45], {"method": "schedule_d_tax_worksheet", "layout": "2018 (lines 18a-18c, 45-line worksheet)",
                       "line_candidates": lines, "skipped_lines": [str(k) for k in skipped],
                       "rate_buckets": {"zero": usd(c["20"]), "fifteen": usd(c[28]), "twenty": usd(c[31]),
                                        "twenty_five": usd(c[37]), "twenty_eight": usd(c[41])},
                       "line42_trace": trace42, "line44_trace": trace44,
                       "ordinary_tax_ceiling_used": c[44] < c[43],
                       "forced": force, "rate_schedules": rate_schedules,
                       "source": f"https://www.irs.gov/pub/irs-prior/i1040sd--{tax_year}.pdf"}
    l[18] = max(0, l[1] - l[10])
    l[19] = min(l[1], line19_top[status])
    l[20] = min(l[14], l[19])
    l[21] = max(l[18], l[20])
    l[22] = l[16] - l[17]
    skipped = []
    for k in range(23, 44):
        l[k] = 0
    if l[1] == l[16]:
        skipped = list(range(23, 44))
    else:
        l[23] = min(l[1], l[13])
        l[24] = l[22]
        l[25] = max(0, l[23] - l[24])
        l[26] = line26_top[status]
        l[27] = min(l[1], l[26])
        l[28] = l[21] + l[22]
        l[29] = max(0, l[27] - l[28])
        l[30] = min(l[25], l[29])
        l[31] = rate(l[30], 15, 100)
        l[32] = l[24] + l[30]
        if l[1] == l[32]:
            skipped = list(range(33, 44))
        else:
            l[33] = l[23] - l[32]
            l[34] = rate(l[33], 20, 100)
            if not sd19:
                skipped += list(range(35, 41))
            else:
                l[35] = min(l[9], sd19)
                l[36] = l[10] + l[21]
                l[37] = l[1]
                l[38] = max(0, l[36] - l[37])
                l[39] = max(0, l[35] - l[38])
                l[40] = rate(l[39], 25, 100)
            if not sd18:
                skipped += [41, 42, 43]
            else:
                l[41] = l[21] + l[22] + l[30] + l[33] + l[39]
                l[42] = l[1] - l[41]
                need(l[42] >= 0, "Schedule D Tax Worksheet line 42 is negative; check lines 18 and 19.")
                l[43] = rate(l[42], 28, 100)
    if rate_schedules:
        ordinary = _rate_schedule_tax
    elif tax_year in PRIOR_TAX_YEARS:
        ordinary = _prior_ordinary
    else:
        ordinary = ordinary_tax
    l[44], trace44 = ordinary(l[21], status, tax_year)
    l[45] = l[31] + l[34] + l[40] + l[43] + l[44]
    l[46], trace46 = ordinary(l[1], status, tax_year)
    l[47] = min(l[45], l[46])
    lines = {str(k): usd(v) for k, v in l.items() if k not in skipped}
    return l[47], {"method": "schedule_d_tax_worksheet", "line_candidates": lines,
                   "skipped_lines": [str(k) for k in skipped],
                   "rate_buckets": {"zero": usd(l[22]), "fifteen": usd(l[30]), "twenty": usd(l[33]),
                                    "twenty_five": usd(l[39]), "twenty_eight": usd(l[42])},
                   "line44_trace": trace44, "line46_trace": trace46, "ordinary_tax_ceiling_used": l[46] < l[45],
                   "forced": force, "rate_schedules": rate_schedules,
                   "source": f"https://www.irs.gov/pub/irs-prior/i1040sd--{tax_year}.pdf"}
