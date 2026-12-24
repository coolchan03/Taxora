"""Tax year 2018, transcribed only from the 2018 IRS PDFs.

f1040--2018.pdf, f1040s1/s2/s3/s4/s5--2018.pdf, f1040sb/sc/sse--2018.pdf and i1040gi--2018.pdf
(pinned in data/irs-2018-2023-pdf-sha256.json). Tax Table: table_2018.py.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


def _letters(prefix, letters):
    return [prefix + c for c in letters]


def _spec(entry, totals, signed=()):
    return {"entry": frozenset(entry), "signed": frozenset(signed), "totals": totals}


DATA = {
    # i1040gi: chart and Standard Deduction Worksheet for Dependents (born before 1/2/1954).
    "deduction": {"basic": _by_status(12000, 24000, 12000, 18000, 24000),
                  "additional": _by_status(1600, 1300, 1300, 1600, 1300),
                  "floor": D(1050), "earned_add": D(350), "earned_over": D(700)},
    # Tax Computation Worksheet: (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 24, "5710.50"),
                   (157500, 32, "18310.50"),
                   (200000, 35, "24310.50"),
                   (500000, 37, "34310.50")),
        "mfj": ((100000, 22, "8121.00"),
                   (165000, 24, "11421.00"),
                   (315000, 32, "36621.00"),
                   (400000, 35, "48621.00"),
                   (600000, 37, "60621.00")),
        "mfs": ((100000, 24, "5710.50"),
                   (157500, 32, "18310.50"),
                   (200000, 35, "24310.50"),
                   (300000, 37, "30310.50")),
        "hoh": ((100000, 24, "7102.00"),
                   (157500, 32, "19702.00"),
                   (200000, 35, "25702.00"),
                   (500000, 37, "35702.00")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet rate limits.
    "zero_top": _by_status(38600, 77200, 38600, 51700, 77200),
    "fifteen_top": _by_status(425800, 479000, 239500, 452400, 479000),
    # Schedule SE line 7, line 14 and Part II limits.
    "se": {"wage_base": D(128400), "optional_max": D(5280), "farm_gross_limit": D(7920),
           "profit_limit": D(5717)},
    "schedule_c_extra": (),  # line 27b is reserved
    "schedules": {
        1: _spec(["10", "11", "12", "13", "14", "17", "18", "19", "21", "23", "24", "25", "26", "27", "28",
                  "29", "30", "31a", "32", "33", "34"],
                 (("22", "10 11 12 13 14 17 18 19 21"), ("36", "23 24 25 26 27 28 29 30 31a 32 33 34")),
                 signed=("12", "13", "14", "17", "18", "21")),
        2: _spec(["45", "46"], (("47", "45 46"),)),
        3: _spec(["48", "49", "50", "51", "53", "54"], (("55", "48 49 50 51 53 54"),)),
        # Line 63 (section 965) is not in the column that line 64 adds.
        4: _spec(["57", "58", "59", "60a", "60b", "61", "62", "63"], (("64", "57 58 59 60a 60b 61 62"),)),
        5: _spec(["66", "70", "71", "72", "73", "74"], (("75", "66 70 71 72 73 74"),)),
    },
    # s1_22, s1_36, s2_47, s3_55 and s5_75 are those schedule lines, added inside 1040 lines.
    "carry": ((1, "22", "s1_22"), (1, "36", "s1_36"), (2, "47", "s2_47"), (3, "55", "s3_55"), (4, "64", "14"),
              (5, "75", "s5_75")),
    # Schedule A 2018 (f1040sa--2018): line 3 rate, line 5e limit, line 8d with the i1040sca--2018 Mortgage Insurance Premiums Deduction Worksheet.
    "schedule_a": {"medical_rate": D("0.075"), "salt_cap": D(10000), "salt_cap_mfs": D(5000),
                   "mortgage_insurance": True},
    # Schedule D 2018 (f1040sd--2018 line 21) and its Schedule D Tax Worksheet (i1040sd--2018) line 18b.
    "schedule_d": {"loss_limit": D(3000), "loss_limit_mfs": D(1500),
                   "worksheet_bracket": _by_status(157500, 315000, 157500, 157500, 315000)},
    # Form 6251 2018 (f6251--2018 lines 7, 18, 39, Part III lines 19 and 25 = zero_top and fifteen_top;
    # i6251--2018 Exemption Worksheet lines 1 and 3 at 25%, and the line 4 married filing separately amount).
    "amt": {"exemption": _by_status(70300, 109400, 54700, 70300, 109400),
            "phase_start": _by_status(500000, 1000000, 500000, 500000, 1000000),
            "bracket": _by_status(191100, 191100, 95550, 191100, 191100),
            "subtract": _by_status(3822, 3822, 1911, 3822, 3822),
            "mfs_extra_start": D(718800), "mfs_extra_cap": D(54700),
            "line11_to": (2, "45"), "line10_add": (2, "46"), "line10_subtract": (3, "48"),
            "line10_floor": False, "child_rule": True},
    # Schedule E 2018 (f1040se--2018): line 41 (or line 26 alone) to Schedule 1 line 17.
    "schedule_e": {"to": (1, "17")},
    "roles": {"interest": "2b", "dividends": "3b", "qualified_dividends": "3a", "deduction": "8",
              "taxable": "10", "tax": "11a", "capital_gain": (1, "13"), "business_income": (1, "12"),
              "se_tax": (4, "57"), "se_half": (1, "27")},
    "form1040": {
        "entry": frozenset(["1", "2a", "2b", "3a", "3b", "4a", "4b", "5a", "5b", "9", "12a", "16", "17a",
                            "17b", "17c", "21", "23"]),
        "signed": frozenset(),
        "before_deduction": (("6", "1 2b 3b 4b 5b s1_22", False), ("7", "6 -s1_36", False)),
        "before_tax": (("10", "7 -8 -9", True),),
        "after_tax": (("11", "11a s2_47", False), ("12", "12a s3_55", False), ("13", "11 -12", True),
                      ("15", "13 14", False), ("17", "17a 17b 17c s5_75", False), ("18", "16 17", False),
                      ("19", "18 -15", True), ("22", "15 -18", True)),
    },
}
