"""2025 Schedule D Tax Worksheet (Form 1040 line 16), lines 1-47.

Source: 2025 Instructions for Schedule D (Form 1040), pages 15-16,
https://www.irs.gov/pub/irs-prior/i1040sd--2025.pdf (sha256 650643a6...). Thresholds printed on the
worksheet: line 15 $48,350 single/MFS, $96,700 MFJ/QSS, $64,750 HOH; line 19 $197,300 single/MFS/HOH,
$394,600 MFJ/QSS; line 26 $533,400 single, $300,000 MFS, $600,050 MFJ/QSS, $566,700 HOH.
Lines 44 and 46 use the 2025 Tax Table under $100,000 and the Tax Computation Worksheet above it
(taxora/individual_regular_tax.ordinary_tax).

tax_year=2024 (i1040sd--2024.pdf, pinned): the same 47 lines with line 15 $47,025 single/MFS,
$94,050 MFJ/QSS, $63,000 HOH; line 19 $191,950 single/MFS/HOH, $383,900 MFJ/QSS; line 26 $518,900
single, $291,850 MFS, $583,750 MFJ/QSS, $551,350 HOH; lines 44 and 46 use the 2024 table.

Use it when Schedule D line 18 (28% rate gain) or line 19 (unrecaptured section 1250 gain) is more
than zero and lines 15 and 16 are gains, or when Form 4952 line 4g has an amount. Otherwise the
Qualified Dividends and Capital Gain Tax Worksheet applies (individual_regular_tax.preferential_tax).
Amounts are integer cents; each rate line rounds half up to the cent, as the QDCGT worksheet does.
Form 2555 filers (2025): pass feitw_form1040_line15 (Form 1040 line 15) with `taxable` = the Foreign
Earned Income Tax Worksheet line 3. A capital gain excess (line 10 over Form 1040 line 15) reduces line
9, then line 6, and Schedule D line 18 (i1040 2025 footnote modifications 1-3); with unrecaptured
section 1250 gain (modification 4 goes through that worksheet's lines 14-17) it is refused.
Calculation only.
"""
from __future__ import annotations

from .individual_payroll import WorkpaperError, rate, usd, guided
from .individual_regular_tax import ordinary_tax, status_check

LINE15 = {"single": 4835000, "mfs": 4835000, "mfj": 9670000, "qss": 9670000, "hoh": 6475000}
LINE19 = {"single": 19730000, "mfs": 19730000, "mfj": 39460000, "qss": 39460000, "hoh": 19730000}
LINE26 = {"single": 53340000, "mfs": 30000000, "mfj": 60005000, "qss": 60005000, "hoh": 56670000}
THRESHOLDS = {
    2025: (LINE15, LINE19, LINE26),
    2024: ({"single": 4702500, "mfs": 4702500, "mfj": 9405000, "qss": 9405000, "hoh": 6300000},
           {"single": 19195000, "mfs": 19195000, "mfj": 38390000, "qss": 38390000, "hoh": 19195000},
           {"single": 51890000, "mfs": 29185000, "mfj": 58375000, "qss": 58375000, "hoh": 55135000}),
}


def need(ok, msg):
    if not ok:
        raise guided("Schedule D (Form 1040)", "Tax Worksheet",
            msg,
            "Correct the worksheet input this message names, then recompute.")


def schedule_d_tax(taxable, qualified_dividends, sd15, sd16, sd18, sd19, status,
                   f4952_4g=0, f4952_4e=0, form_2555=False, tax_year=2025, feitw_form1040_line15=None):
    """Return (Form 1040 line 16 tax in cents, worksheet trace)."""
    status_check(status)
    need(tax_year in THRESHOLDS, "The Schedule D Tax Worksheet is built for 2024 and 2025.")
    line15_top, line19_top, line26_top = THRESHOLDS[tax_year]
    need(not form_2555 or feitw_form1040_line15 is not None,
         "Form 2555 filers: give feitw_form1040_line15 and the Foreign Earned Income Tax Worksheet line 3.")
    need(feitw_form1040_line15 is None or (tax_year == 2025 and type(feitw_form1040_line15) is int),
         "The Form 2555 route is built for 2025, with Form 1040 line 15 in integer cents.")
    for v in (taxable, qualified_dividends, sd15, sd16, sd18, sd19, f4952_4g, f4952_4e):
        need(type(v) is int, "Exact integer cents required.")
    need(all(v >= 0 for v in (qualified_dividends, sd18, sd19, f4952_4g, f4952_4e)),
         "Qualified dividends, lines 18-19 and Form 4952 lines 4e/4g can't be negative.")
    need(taxable > 0, "Form 1040 line 15 is zero or less; figure line 16 without this worksheet.")
    need(not ((sd15 <= 0 or sd16 <= 0) and not qualified_dividends),
         "Schedule D line 15 or 16 is zero or less with no qualified dividends; use the tax table.")
    gains = sd15 > 0 and sd16 > 0
    need((gains and (sd18 > 0 or sd19 > 0)) or f4952_4g > 0,
         "Schedule D Tax Worksheet not required; use the Qualified Dividends and Capital Gain Tax Worksheet.")
    need(sd18 + sd19 <= max(0, sd16) or not gains,
         "Schedule D lines 18 and 19 can't be more than the net gain on line 16.")
    l = {1: taxable, 2: qualified_dividends, 3: f4952_4g, 4: f4952_4e}
    l[5] = max(0, l[3] - l[4])
    l[6] = max(0, l[2] - l[5])
    l[7] = max(0, min(sd15, sd16))  # lines 15 and 16 are gains here, or 4952 only
    l[8] = min(l[3], l[4])
    l[9] = max(0, l[7] - l[8])
    excess = 0
    if feitw_form1040_line15 is not None:
        excess = max(0, l[6] + l[9] - max(0, feitw_form1040_line15))
        if excess:
            need(not sd19, "A capital gain excess with unrecaptured section 1250 gain needs the Unrecaptured "
                 "Section 1250 Gain Worksheet line 16 modification; refused.")
            cut = min(l[9], excess)
            l[9] -= cut
            l[6] = max(0, l[6] - (excess - cut))
            sd18 = max(0, sd18 - excess)
    l[11] = sd18 + sd19
    return _from_line10(l, sd18, sd19, status, tax_year, excess, line15_top, line19_top, line26_top)


def _from_line10(l, has28, line35_sd19, status, tax_year, excess, line15_top, line19_top, line26_top):
    """Lines 10-47 from lines 1, 6, 9 and 11 already in `l`. Lines 35-40 run when line35_sd19 (the Schedule D line 19
    amount line 35 compares with line 9) is more than zero, lines 41-43 when has28 is."""
    sd18, sd19 = has28, line35_sd19
    l[10] = l[6] + l[9]
    l[12] = min(l[9], l[11])
    l[13] = l[10] - l[12]
    l[14] = max(0, l[1] - l[13])
    l[15] = line15_top[status]
    l[16] = min(l[1], l[15])
    l[17] = min(l[14], l[16])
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
    l[44], trace44 = ordinary_tax(l[21], status, tax_year)
    l[45] = l[31] + l[34] + l[40] + l[43] + l[44]
    l[46], trace46 = ordinary_tax(l[1], status, tax_year)
    l[47] = min(l[45], l[46])
    lines = {str(k): usd(v) for k, v in l.items() if k not in skipped}
    return l[47], {"method": "schedule_d_tax_worksheet", "line_candidates": lines,
                   "skipped_lines": [str(k) for k in skipped],
                   "rate_buckets": {"zero": usd(l[22]), "fifteen": usd(l[30]), "twenty": usd(l[33]),
                                    "twenty_five": usd(l[39]), "twenty_eight": usd(l[42])},
                   "line44_trace": trace44, "line46_trace": trace46, "ordinary_tax_ceiling_used": l[46] < l[45],
                   "capital_gain_excess": usd(excess),
                   "source": f"https://www.irs.gov/pub/irs-prior/i1040sd--{tax_year}.pdf"}


def schedule_d_tax_lines(*, line1, line2, line3=0, line4=0, line7, line11, line35_schedule_d_19, has_28_rate_gain,
                         status, tax_year=2025):
    """The Schedule D Tax Worksheet filled from given line 1, 2, 3, 4, 7 and 11 amounts, as Form 8615's instructions do
    for its line 9 and line 15 tax (i8615 2025, Using the Schedule D Tax Worksheet for line 9 tax / line 15 tax):
    line 35 is the smaller of line 9 and `line35_schedule_d_19` (the Schedule D line 19 amounts the instructions name),
    and lines 41-43 apply when `has_28_rate_gain`. Integer cents. Returns (line 47, trace)."""
    status_check(status)
    need(tax_year in THRESHOLDS, "The Schedule D Tax Worksheet is built for 2024 and 2025.")
    for v in (line1, line2, line3, line4, line7, line11, line35_schedule_d_19):
        need(type(v) is int and v >= 0, "Exact integer cents, zero or more, required.")
    need(type(has_28_rate_gain) is bool, "has_28_rate_gain must be True or False.")
    need(line1 > 0, "Line 1 is zero or less; no Schedule D Tax Worksheet.")
    line15_top, line19_top, line26_top = THRESHOLDS[tax_year]
    l = {1: line1, 2: line2, 3: line3, 4: line4}
    l[5] = max(0, l[3] - l[4])
    l[6] = max(0, l[2] - l[5])
    l[7] = line7
    l[8] = min(l[3], l[4])
    l[9] = max(0, l[7] - l[8])
    l[11] = line11
    out = _from_line10(l, 1 if has_28_rate_gain else 0, line35_schedule_d_19, status, tax_year, 0,
                       line15_top, line19_top, line26_top)
    c = {k: int(round(float(v) * 100)) for k, v in out[1]["line_candidates"].items()}
    taxed = sum(c.get(k, 0) for k in ("21", "22", "30", "33", "39", "42"))
    need(taxed <= line1, "The Schedule D Tax Worksheet's rate amounts (lines 21, 22, 30, 33, 39 and 42) add up to more "
         "than line 1: the line 35 amount the instructions name (all Schedule D line 19 amounts) is more than the "
         "unrecaptured section 1250 gain included on line 1. Figure this tax by hand.")
    return out

