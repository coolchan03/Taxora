"""Tax year 2020, transcribed only from the 2020 IRS PDFs.

f1040--2020.pdf, f1040s1/s2/s3--2020.pdf, f1040sb/sc/sse--2020.pdf and i1040gi--2020.pdf
(pinned in data/irs-2018-2023-pdf-sha256.json). Tax Table: table_2020.py.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


def _letters(prefix, letters):
    return [prefix + c for c in letters]


def _spec(entry, totals, signed=()):
    return {"entry": frozenset(entry), "signed": frozenset(signed), "totals": totals}


DATA = {
    # i1040gi: chart and Standard Deduction Worksheet for Dependents (born before 1/2/1956).
    "deduction": {"basic": _by_status(12400, 24800, 12400, 18650, 24800),
                  "additional": _by_status(1650, 1300, 1300, 1650, 1300),
                  "floor": D(1100), "earned_add": D(350), "earned_over": D(750)},
    # Tax Computation Worksheet: (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 24, "5920.50"),
                   (163300, 32, "18984.50"),
                   (207350, 35, "25205.00"),
                   (518400, 37, "35573.00")),
        "mfj": ((100000, 22, "8420.00"),
                   (171050, 24, "11841.00"),
                   (326600, 32, "37969.00"),
                   (414700, 35, "50410.00"),
                   (622050, 37, "62851.00")),
        "mfs": ((100000, 24, "5920.50"),
                   (163300, 32, "18984.50"),
                   (207350, 35, "25205.00"),
                   (311025, 37, "31425.50")),
        "hoh": ((100000, 24, "7362.00"),
                   (163300, 32, "20426.00"),
                   (207350, 35, "26646.50"),
                   (518400, 37, "37014.50")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet rate limits.
    "zero_top": _by_status(40000, 80000, 40000, 53600, 80000),
    "fifteen_top": _by_status(441450, 496600, 248300, 469050, 496600),
    # Schedule SE line 7, line 14 and Part II limits.
    "se": {"wage_base": D(137700), "optional_max": D(5640), "farm_gross_limit": D(8460),
           "profit_limit": D(6107)},
    "schedule_c_extra": (),  # line 27b is reserved
    # f1040 2020 line 10b and its instructions.
    "charity_limit": _by_status(300, 300, 150, 300, 300),
    "unemployment_exclusion": True,
    "schedules": {
        1: _spec(["1", "2a", "3", "4", "5", "6", "7", "8", "10", "11", "12", "13", "14", "15", "16", "17",
                  "18a", "19", "20", "21"],
                 (("9", "1 2a 3 4 5 6 7 8"), ("22", "10 11 12 13 14 15 16 17 18a 19 20 21")),
                 signed=("3", "4", "5", "6", "8")),
        2: _spec(["1", "2", "4", "5", "6", "7a", "7b", "8", "9"],
                 (("3", "1 2"), ("10", "4 5 6 7a 7b 8"))),
        3: _spec(["1", "2", "3", "4", "5", "6", "8", "9", "10", "11", "12a", "12b", "12c", "12d", "12e"],
                 (("7", "1 2 3 4 5 6"), ("12f", "12a 12b 12c 12d 12e"), ("13", "8 9 10 11 12f"))),
    },
    "carry": ((1, "9", "8"), (1, "22", "10a"), (2, "3", "17"), (3, "7", "20"), (2, "10", "23"), (3, "13", "31")),
    # Schedule A 2020 (f1040sa--2020): line 3 rate, line 5e limit, line 8d with the i1040sca--2020 Mortgage Insurance Premiums Deduction Worksheet.
    "schedule_a": {"medical_rate": D("0.075"), "salt_cap": D(10000), "salt_cap_mfs": D(5000),
                   "mortgage_insurance": True},
    # Schedule D 2020 (f1040sd--2020 line 21) and its Schedule D Tax Worksheet (i1040sd--2020) line 19.
    "schedule_d": {"loss_limit": D(3000), "loss_limit_mfs": D(1500),
                   "worksheet_bracket": _by_status(163300, 326600, 163300, 163300, 326600)},
    # Form 6251 2020 (f6251--2020 lines 7, 18, 39, Part III lines 19 and 25 = zero_top and fifteen_top;
    # i6251--2020 Exemption Worksheet lines 1 and 3 at 25%, and the line 4 married filing separately amount).
    "amt": {"exemption": _by_status(72900, 113400, 56700, 72900, 113400),
            "phase_start": _by_status(518400, 1036800, 518400, 518400, 1036800),
            "bracket": _by_status(197900, 197900, 98950, 197900, 197900),
            "subtract": _by_status(3958, 3958, 1979, 3958, 3958),
            "mfs_extra_start": D(745200), "mfs_extra_cap": D(56700),
            "line11_to": (2, "1"), "line10_add": (2, "2"), "line10_subtract": (3, "1"),
            "line10_floor": False, "child_rule": False},
    # Schedule E 2020 (f1040se--2020): line 41 (or line 26 alone) to Schedule 1 line 5.
    "schedule_e": {"to": (1, "5")},
    "roles": {"interest": "2b", "dividends": "3b", "qualified_dividends": "3a", "deduction": "12",
              "charity": "10b", "taxable": "15", "tax": "16", "capital_gain": (None, "7"),
              "business_income": (1, "3"), "se_tax": (2, "4"), "se_half": (1, "14")},
    "form1040": {
        "entry": frozenset(["1", "2a", "2b", "3a", "3b", "4a", "4b", "5a", "5b", "6a", "6b", "7", "10b", "13",
                            "19", "25a", "25b", "25c", "26", "27", "28", "29", "30", "36", "38"]),
        "signed": frozenset(["7"]),
        "before_deduction": (("9", "1 2b 3b 4b 5b 6b 7 8", False), ("10c", "10a 10b", False),
                             ("11", "9 -10c", False)),
        "before_tax": (("14", "12 13", False), ("15", "11 -14", True)),
        "after_tax": (("18", "16 17", False), ("21", "19 20", False), ("22", "18 -21", True),
                      ("24", "22 23", False), ("25d", "25a 25b 25c", False), ("32", "27 28 29 30 31", False),
                      ("33", "25d 26 32", False), ("34", "33 -24", True), ("37", "24 -33", True)),
    },
}
