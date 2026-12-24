"""Tax year 2019, transcribed only from the 2019 IRS PDFs.

f1040--2019.pdf, f1040s1/s2/s3--2019.pdf, f1040sb/sc/sse--2019.pdf and i1040gi--2019.pdf
(pinned in data/irs-2018-2023-pdf-sha256.json). Tax Table: table_2019.py.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


def _letters(prefix, letters):
    return [prefix + c for c in letters]


def _spec(entry, totals, signed=()):
    return {"entry": frozenset(entry), "signed": frozenset(signed), "totals": totals}


DATA = {
    # i1040gi: chart and Standard Deduction Worksheet for Dependents (born before 1/2/1955).
    "deduction": {"basic": _by_status(12200, 24400, 12200, 18350, 24400),
                  "additional": _by_status(1650, 1300, 1300, 1650, 1300),
                  "floor": D(1100), "earned_add": D(350), "earned_over": D(750)},
    # Tax Computation Worksheet: (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 24, "5825.50"),
                   (160725, 32, "18683.50"),
                   (204100, 35, "24806.50"),
                   (510300, 37, "35012.50")),
        "mfj": ((100000, 22, "8283.00"),
                   (168400, 24, "11651.00"),
                   (321450, 32, "37367.00"),
                   (408200, 35, "49613.00"),
                   (612350, 37, "61860.00")),
        "mfs": ((100000, 24, "5825.50"),
                   (160725, 32, "18683.50"),
                   (204100, 35, "24806.50"),
                   (306175, 37, "30930.00")),
        "hoh": ((100000, 24, "7246.00"),
                   (160700, 32, "20102.00"),
                   (204100, 35, "26225.00"),
                   (510300, 37, "36431.00")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet rate limits.
    "zero_top": _by_status(39375, 78750, 39375, 52750, 78750),
    "fifteen_top": _by_status(434550, 488850, 244425, 461700, 488850),
    # Schedule SE line 7, line 14 and Part II limits.
    "se": {"wage_base": D(132900), "optional_max": D(5440), "farm_gross_limit": D(8160),
           "profit_limit": D(5891)},
    "schedule_c_extra": (),  # line 27b is reserved
    "schedules": {
        1: _spec(["1", "2a", "3", "4", "5", "6", "7", "8", "10", "11", "12", "13", "14", "15", "16", "17",
                  "18a", "19", "20", "21"],
                 (("9", "1 2a 3 4 5 6 7 8"), ("22", "10 11 12 13 14 15 16 17 18a 19 20 21")),
                 signed=("3", "4", "5", "6", "8")),
        2: _spec(["1", "2", "4", "5", "6", "7a", "7b", "8", "9"],
                 (("3", "1 2"), ("10", "4 5 6 7a 7b 8"))),
        3: _spec(["1", "2", "3", "4", "5", "6", "8", "9", "10", "11", "12", "13"],
                 (("7", "1 2 3 4 5 6"), ("14", "8 9 10 11 12 13"))),
    },
    # s2_3 and s3_7 are Schedule 2 line 3 and Schedule 3 line 7, added inside lines 12b and 13b.
    "carry": ((1, "9", "7a"), (1, "22", "8a"), (2, "3", "s2_3"), (3, "7", "s3_7"), (2, "10", "15"),
              (3, "14", "18d")),
    # Schedule A 2019 (f1040sa--2019): line 3 rate, line 5e limit, line 8d with the i1040sca--2019 Mortgage Insurance Premiums Deduction Worksheet.
    "schedule_a": {"medical_rate": D("0.075"), "salt_cap": D(10000), "salt_cap_mfs": D(5000),
                   "mortgage_insurance": True},
    # Schedule D 2019 (f1040sd--2019 line 21) and its Schedule D Tax Worksheet (i1040sd--2019) line 19.
    "schedule_d": {"loss_limit": D(3000), "loss_limit_mfs": D(1500),
                   "worksheet_bracket": _by_status(160725, 321450, 160725, 160700, 321450)},
    # Form 6251 2019 (f6251--2019 lines 7, 18, 39, Part III lines 19 and 25 = zero_top and fifteen_top;
    # i6251--2019 Exemption Worksheet lines 1 and 3 at 25%, and the line 4 married filing separately amount).
    "amt": {"exemption": _by_status(71700, 111700, 55850, 71700, 111700),
            "phase_start": _by_status(510300, 1020600, 510300, 510300, 1020600),
            "bracket": _by_status(194800, 194800, 97400, 194800, 194800),
            "subtract": _by_status(3896, 3896, 1948, 3896, 3896),
            "mfs_extra_start": D(733700), "mfs_extra_cap": D(55850),
            "line11_to": (2, "1"), "line10_add": (2, "2"), "line10_subtract": (3, "1"),
            "line10_floor": False, "child_rule": True},
    # Schedule E 2019 (f1040se--2019): line 41 (or line 26 alone) to Schedule 1 line 5.
    "schedule_e": {"to": (1, "5")},
    "roles": {"interest": "2b", "dividends": "3b", "qualified_dividends": "3a", "deduction": "9",
              "taxable": "11b", "tax": "12a", "capital_gain": (None, "6"), "business_income": (1, "3"),
              "se_tax": (2, "4"), "se_half": (1, "14")},
    "form1040": {
        "entry": frozenset(["1", "2a", "2b", "3a", "3b", "4a", "4b", "4c", "4d", "5a", "5b", "6", "10", "13a",
                            "17", "18a", "18b", "18c", "22"]),
        "signed": frozenset(["6"]),
        "before_deduction": (("7b", "1 2b 3b 4b 4d 5b 6 7a", False), ("8b", "7b -8a", False)),
        "before_tax": (("11a", "9 10", False), ("11b", "8b -11a", True)),
        "after_tax": (("12b", "12a s2_3", False), ("13b", "13a s3_7", False), ("14", "12b -13b", True),
                      ("16", "14 15", False), ("18e", "18a 18b 18c 18d", False), ("19", "17 18e", False),
                      ("20", "19 -16", True), ("23", "16 -19", True)),
    },
}
