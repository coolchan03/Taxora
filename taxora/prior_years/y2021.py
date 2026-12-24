"""Tax year 2021, transcribed only from the 2021 IRS PDFs.

f1040--2021.pdf, f1040s1/s2/s3--2021.pdf, f1040sb/sc/sse--2021.pdf and i1040gi--2021.pdf
(pinned in data/irs-2018-2023-pdf-sha256.json). Tax Table: table_2021.py.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


def _letters(prefix, letters):
    return [prefix + c for c in letters]


def _spec(entry, totals, signed=()):
    return {"entry": frozenset(entry), "signed": frozenset(signed), "totals": totals}


_S1_8 = _letters("8", "abcdefghijklmnopz")
_S1_24 = _letters("24", "abcdefghijkz")
_S2_17 = _letters("17", "abcdefghijklmnopqz")
_S3_6 = _letters("6", "abcdefghijklz")

DATA = {
    # i1040gi: chart and Standard Deduction Worksheet for Dependents (born before 1/2/1957).
    "deduction": {"basic": _by_status(12550, 25100, 12550, 18800, 25100),
                  "additional": _by_status(1700, 1350, 1350, 1700, 1350),
                  "floor": D(1100), "earned_add": D(350), "earned_over": D(750)},
    # Tax Computation Worksheet: (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 24, "5979.00"),
                   (164925, 32, "19173.00"),
                   (209425, 35, "25455.75"),
                   (523600, 37, "35927.75")),
        "mfj": ((100000, 22, "8503.00"),
                   (172750, 24, "11958.00"),
                   (329850, 32, "38346.00"),
                   (418850, 35, "50911.50"),
                   (628300, 37, "63477.50")),
        "mfs": ((100000, 24, "5979.00"),
                   (164925, 32, "19173.00"),
                   (209425, 35, "25455.75"),
                   (314150, 37, "31738.75")),
        "hoh": ((100000, 24, "7431.00"),
                   (164900, 32, "20623.00"),
                   (209400, 35, "26905.00"),
                   (523600, 37, "37377.00")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet rate limits.
    "zero_top": _by_status(40400, 80800, 40400, 54100, 80800),
    "fifteen_top": _by_status(445850, 501600, 250800, 473750, 501600),
    # Schedule SE line 7, line 14 and Part II limits.
    "se": {"wage_base": D(142800), "optional_max": D(5880), "farm_gross_limit": D(8820),
           "profit_limit": D(6367)},
    "schedule_c_extra": (),  # line 27b is reserved
    # f1040 2021 line 12b and its instructions: non-itemizer cash charity limit.
    "charity_limit": _by_status(300, 600, 300, 300, 300),
    "schedules": {
        1: _spec(["1", "2a", "3", "4", "5", "6", "7", *_S1_8, "11", "12", "13", "14", "15", "16", "17", "18",
                  "19a", "20", "21", "23", *_S1_24],
                 (("9", " ".join(("-" + x if x in ("8a", "8d") else x) for x in _S1_8)),
                  ("10", "1 2a 3 4 5 6 7 9"), ("25", " ".join(_S1_24)),
                  ("26", "11 12 13 14 15 16 17 18 19a 20 21 23 25")),
                 signed=("3", "4", "5", "6", "8z")),
        2: _spec(["1", "2", "4", "5", "6", "8", "9", "10", "11", "12", "13", "14", "15", "16", *_S2_17, "19",
                  "20"],
                 (("3", "1 2"), ("7", "5 6"), ("18", " ".join(_S2_17)),
                  ("21", "4 7 8 9 10 11 12 13 14 15 16 18 19"))),
        3: _spec(["1", "2", "3", "4", "5", *_S3_6, "9", "10", "11", "12", "13a", "13b", "13c", "13d", "13f",
                  "13g", "13h", "13z"],
                 (("7", " ".join(_S3_6)), ("8", "1 2 3 4 5 7"), ("14", "13a 13b 13c 13d 13f 13g 13h 13z"),
                  ("15", "9 10 11 12 14"))),
    },
    "carry": ((1, "10", "8"), (1, "26", "10"), (2, "3", "17"), (3, "8", "20"), (2, "21", "23"), (3, "15", "31")),
    # Schedule A 2021 (f1040sa--2021): line 3 rate, line 5e limit, line 8d with the i1040sca--2021 Mortgage Insurance Premiums Deduction Worksheet.
    "schedule_a": {"medical_rate": D("0.075"), "salt_cap": D(10000), "salt_cap_mfs": D(5000),
                   "mortgage_insurance": True},
    # Schedule D 2021 (f1040sd--2021 line 21) and its Schedule D Tax Worksheet (i1040sd--2021) line 19.
    "schedule_d": {"loss_limit": D(3000), "loss_limit_mfs": D(1500),
                   "worksheet_bracket": _by_status(164925, 329850, 164925, 164900, 329850)},
    # Form 6251 2021 (f6251--2021 lines 7, 18, 39, Part III lines 19 and 25 = zero_top and fifteen_top;
    # i6251--2021 Exemption Worksheet lines 1 and 3 at 25%, and the line 4 married filing separately amount).
    "amt": {"exemption": _by_status(73600, 114600, 57300, 73600, 114600),
            "phase_start": _by_status(523600, 1047200, 523600, 523600, 1047200),
            "bracket": _by_status(199900, 199900, 99950, 199900, 199900),
            "subtract": _by_status(3998, 3998, 1999, 3998, 3998),
            "mfs_extra_start": D(752800), "mfs_extra_cap": D(57300),
            "line11_to": (2, "1"), "line10_add": (2, "2"), "line10_subtract": (3, "1"),
            "line10_floor": True, "child_rule": False},
    # Schedule E 2021 (f1040se--2021): line 41 (or line 26 alone) to Schedule 1 line 5.
    "schedule_e": {"to": (1, "5")},
    "roles": {"interest": "2b", "dividends": "3b", "qualified_dividends": "3a", "deduction": "12a",
              "charity": "12b", "taxable": "15", "tax": "16", "capital_gain": (None, "7"),
              "business_income": (1, "3"), "se_tax": (2, "4"), "se_half": (1, "15")},
    "form1040": {
        "entry": frozenset(["1", "2a", "2b", "3a", "3b", "4a", "4b", "5a", "5b", "6a", "6b", "7", "12b", "13",
                            "19", "25a", "25b", "25c", "26", "27a", "28", "29", "30", "36", "38"]),
        "signed": frozenset(["7"]),
        "before_deduction": (("9", "1 2b 3b 4b 5b 6b 7 8", False), ("11", "9 -10", False)),
        "before_tax": (("12c", "12a 12b", False), ("14", "12c 13", False), ("15", "11 -14", True)),
        "after_tax": (("18", "16 17", False), ("21", "19 20", False), ("22", "18 -21", True),
                      ("24", "22 23", False), ("25d", "25a 25b 25c", False),
                      ("32", "27a 28 29 30 31", False), ("33", "25d 26 32", False), ("34", "33 -24", True),
                      ("37", "24 -33", True)),
    },
}
