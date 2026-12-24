"""Tax year 2010, transcribed only from the 2010 IRS PDFs.

f1040--2010.pdf, f1040sc/sse--2010.pdf and i1040gi--2010.pdf (pinned in data/irs-2010-2017-pdf-sha256.json).
Tax Table: table_2010.py. Lines 7-45 as in 2011-2017 (line 27 "One-half of self-employment tax"); lines
46-76 its own (line 59 holds the W-2 box 9, Schedule H and Form 5405 amounts; line 63 the making work pay
credit; line 67 the first-time homebuyer credit). No exemption phase-out (line 42 is $3,650 times line 6d), no
20% capital gain rate, the 12.4% self-employment social security rate, and Schedule C line 27 for other
expenses. The standard deduction amounts are those in the i1040gi Standard Deduction Worksheet (line 40); a
return that must use Schedule L (net disaster loss) is not covered.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


DATA = {
    # i1040gi 2010 Standard Deduction Worksheet (line 40), born before January 2, 1946.
    "deduction": {"basic": _by_status(5700, 11400, 5700, 8400, 11400),
                  "additional": _by_status(1400, 1100, 1100, 1400, 1100),
                  "floor": D(950), "earned_add": D(300), "earned_over": D(650)},
    # Form 1040 (2010) line 42: "Exemptions. Multiply $3,650 by the number on line 6d."
    "exemptions": {"amount": D(3650), "threshold": None, "line": "42"},
    # i1040gi 2010 Tax Computation Worksheet (line 44): (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 28, "6290.75"), (171850, 33, "14883.25"), (373650, 35, "22356.25")),
        "mfj": ((100000, 25, "7637.50"), (137300, 28, "11756.50"), (209250, 33, "22219.00"), (373650, 35, "29692.00")),
        "mfs": ((100000, 28, "5878.25"), (104625, 33, "11109.50"), (186825, 35, "14846.00")),
        "hoh": ((100000, 25, "5152.50"), (117650, 28, "8682.00"), (190550, 33, "18209.50"), (373650, 35, "25682.50")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet line 8; no 20% amount this year.
    "zero_top": _by_status(34000, 68000, 34000, 45550, 68000),
    "fifteen_top": None,
    # Schedule SE 2010 lines 7, 10 (12.4%) and 13 (50%) and Part II.
    "se": {"wage_base": D(106800), "optional_max": D(4480), "farm_gross_limit": D(6720), "profit_limit": D(4851)},
    "schedule_c_other_line": "27",
    "schedule_c_extra": (),
    "schedules": {},
    "carry": (),
    "roles": {"interest": "8a", "dividends": "9a", "qualified_dividends": "9b", "deduction": "40",
              "taxable": "43", "tax": "44", "capital_gain": (None, "13"), "business_income": (None, "12"),
              "se_tax": (None, "56"), "se_half": (None, "27")},
    "form1040": {
        "entry": frozenset(["7", "8a", "8b", "9a", "9b", "10", "11", "12", "13", "14", "15a", "15b", "16a", "16b",
                            "17", "18", "19", "20a", "20b", "21", "23", "24", "25", "26", "27", "28", "29", "30",
                            "31a", "32", "33", "34", "35", "45", "47", "48", "49", "50", "51", "52", "53",
                            "56", "57", "58", "59", "61", "62", "63", "64a", "64b", "65", "66", "67",
                            "68", "69", "70", "71"]),
        "signed": frozenset(["12", "13", "14", "17", "18", "21"]),
        "before_deduction": (("22", "7 8a 9a 10 11 12 13 14 15b 16b 17 18 19 20b 21", False),
                             ("36", "23 24 25 26 27 28 29 30 31a 32 33 34 35", False),
                             ("37", "22 -36", False), ("38", "37", False)),
        "before_tax": (("41", "38 -40", False), ("43", "41 -42", True)),
        "after_tax": (("46", "44 45", False), ("54", "47 48 49 50 51 52 53", False), ("55", "46 -54", True),
                      ("60", "55 56 57 58 59", False),
                      ("72", "61 62 63 64a 65 66 67 68 69 70 71", False), ("73", "72 -60", True),
                      ("76", "60 -72", True)),
    },
}
