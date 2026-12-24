"""Tax year 2022, transcribed only from the 2022 IRS PDFs.

f1040--2022.pdf, f1040s1/s2/s3--2022.pdf, f1040sb/sc/sse--2022.pdf and i1040gi--2022.pdf
(pinned in data/irs-2018-2023-pdf-sha256.json). Tax Table: table_2022.py.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


def _letters(prefix, letters):
    return [prefix + c for c in letters]


def _spec(entry, totals, signed=()):
    return {"entry": frozenset(entry), "signed": frozenset(signed), "totals": totals}


_S1_8 = _letters("8", "abcdefghijklmnopqrstuz")
_S1_24 = _letters("24", "abcdefghijkz")
_S2_17 = _letters("17", "abcdefghijklmnopqz")
_S3_6 = _letters("6", "abcdefghijklz")

DATA = {
    # i1040gi: chart and Standard Deduction Worksheet for Dependents (born before 1/2/1958).
    "deduction": {"basic": _by_status(12950, 25900, 12950, 19400, 25900),
                  "additional": _by_status(1750, 1400, 1400, 1750, 1400),
                  "floor": D(1150), "earned_add": D(400), "earned_over": D(750)},
    # Tax Computation Worksheet: (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 24, "6164.50"),
                   (170050, 32, "19768.50"),
                   (215950, 35, "26247.00"),
                   (539900, 37, "37045.00")),
        "mfj": ((100000, 22, "8766.00"),
                   (178150, 24, "12329.00"),
                   (340100, 32, "39537.00"),
                   (431900, 35, "52494.00"),
                   (647850, 37, "65451.00")),
        "mfs": ((100000, 24, "6164.50"),
                   (170050, 32, "19768.50"),
                   (215950, 35, "26247.00"),
                   (323925, 37, "32725.50")),
        "hoh": ((100000, 24, "7664.00"),
                   (170050, 32, "21268.00"),
                   (215950, 35, "27746.50"),
                   (539900, 37, "38544.50")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet rate limits.
    "zero_top": _by_status(41675, 83350, 41675, 55800, 83350),
    "fifteen_top": _by_status(459750, 517200, 258600, 488500, 517200),
    # Schedule SE line 7, line 14 and Part II limits.
    "se": {"wage_base": D(147000), "optional_max": D(6040), "farm_gross_limit": D(9060),
           "profit_limit": D(6540)},
    "schedule_c_extra": (),  # line 27b is reserved
    "schedules": {
        1: _spec(["1", "2a", "3", "4", "5", "6", "7", *_S1_8, "11", "12", "13", "14", "15", "16", "17", "18",
                  "19a", "20", "21", "23", *_S1_24],
                 (("9", " ".join(("-" + x if x in ("8a", "8d", "8s") else x) for x in _S1_8)),
                  ("10", "1 2a 3 4 5 6 7 9"), ("25", " ".join(_S1_24)),
                  ("26", "11 12 13 14 15 16 17 18 19a 20 21 23 25")),
                 signed=("3", "4", "5", "6", "8z")),
        2: _spec(["1", "2", "4", "5", "6", "8", "9", "10", "11", "12", "13", "14", "15", "16", *_S2_17, "20"],
                 (("3", "1 2"), ("7", "5 6"), ("18", " ".join(_S2_17)),
                  ("21", "4 7 8 9 10 11 12 13 14 15 16 18"))),
        3: _spec(["1", "2", "3", "4", "5", *_S3_6, "9", "10", "11", "12", "13a", "13b", "13d", "13f", "13h",
                  "13z"],
                 (("7", " ".join(_S3_6)), ("8", "1 2 3 4 5 7"), ("14", "13a 13b 13d 13f 13h 13z"),
                  ("15", "9 10 11 12 14"))),
    },
    "carry": ((1, "10", "8"), (1, "26", "10"), (2, "3", "17"), (3, "8", "20"), (2, "21", "23"), (3, "15", "31")),
    # Schedule A 2022 (f1040sa--2022): line 3 rate, line 5e limit (line 8d reserved).
    "schedule_a": {"medical_rate": D("0.075"), "salt_cap": D(10000), "salt_cap_mfs": D(5000),
                   "mortgage_insurance": False},
    # Schedule D 2022 (f1040sd--2022 line 21) and its Schedule D Tax Worksheet (i1040sd--2022) line 19.
    "schedule_d": {"loss_limit": D(3000), "loss_limit_mfs": D(1500),
                   "worksheet_bracket": _by_status(170050, 340100, 170050, 170050, 340100)},
    # Form 6251 2022 (f6251--2022 lines 7, 18, 39, Part III lines 19 and 25 = zero_top and fifteen_top;
    # i6251--2022 Exemption Worksheet lines 1 and 3 at 25%, and the line 4 married filing separately amount).
    "amt": {"exemption": _by_status(75900, 118100, 59050, 75900, 118100),
            "phase_start": _by_status(539900, 1079800, 539900, 539900, 1079800),
            "bracket": _by_status(206100, 206100, 103050, 206100, 206100),
            "subtract": _by_status(4122, 4122, 2061, 4122, 4122),
            "mfs_extra_start": D(776100), "mfs_extra_cap": D(59050),
            "line11_to": (2, "1"), "line10_add": (2, "2"), "line10_subtract": (3, "1"),
            "line10_floor": True, "child_rule": False},
    # Schedule E 2022 (f1040se--2022): line 41 (or line 26 alone) to Schedule 1 line 5.
    "schedule_e": {"to": (1, "5")},
    "roles": {"interest": "2b", "dividends": "3b", "qualified_dividends": "3a", "deduction": "12",
              "taxable": "15", "tax": "16", "capital_gain": (None, "7"), "business_income": (1, "3"),
              "se_tax": (2, "4"), "se_half": (1, "15")},
    "form1040": {
        "entry": frozenset(["1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1i", "2a", "2b", "3a", "3b", "4a",
                            "4b", "5a", "5b", "6a", "6b", "7", "13", "19", "25a", "25b", "25c", "26", "27", "28",
                            "29", "36", "38"]),
        "signed": frozenset(["7"]),
        "before_deduction": (("1z", "1a 1b 1c 1d 1e 1f 1g 1h", False),
                             ("9", "1z 2b 3b 4b 5b 6b 7 8", False), ("11", "9 -10", False)),
        "before_tax": (("14", "12 13", False), ("15", "11 -14", True)),
        "after_tax": (("18", "16 17", False), ("21", "19 20", False), ("22", "18 -21", True),
                      ("24", "22 23", False), ("25d", "25a 25b 25c", False), ("32", "27 28 29 31", False),
                      ("33", "25d 26 32", False), ("34", "33 -24", True), ("37", "24 -33", True)),
    },
}
