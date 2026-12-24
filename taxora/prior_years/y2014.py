"""Tax year 2014, transcribed only from the 2014 IRS PDFs.

f1040--2014.pdf, f1040sc/sse--2014.pdf and i1040gi--2014.pdf (pinned in
data/irs-2010-2017-pdf-sha256.json). Tax Table: table_2014.py. 2014 has no numbered Schedules 1-6: all
of these lines are on Form 1040 itself (the same line layout as 2017), and the personal exemption (line 42,
Deduction for Exemptions Worksheet) applies.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


DATA = {
    # i1040gi 2014: Standard Deduction Chart for People Who Were Born Before January 2, 1950, or Were Blind,
    # and the Standard Deduction Worksheet for Dependents (line 40); Form 1040 margin.
    "deduction": {"basic": _by_status(6200, 12400, 6200, 9100, 12400),
                  "additional": _by_status(1550, 1200, 1200, 1550, 1200),
                  "floor": D(1000), "earned_add": D(350), "earned_over": D(650)},
    # i1040gi 2014 Deduction for Exemptions Worksheet (line 42).
    "exemptions": {"amount": D(3950), "threshold": _by_status(254200, 305050, 152525, 279650, 305050),
                   "range": _by_status(122500, 122500, 61250, 122500, 122500),
                   "step": _by_status(2500, 2500, 1250, 2500, 2500), "line": "42"},
    # i1040gi 2014 Tax Computation Worksheet (line 44): (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 28, "6824.25"), (186350, 33, "16141.75"), (405100, 35, "24243.75"), (406750, "39.6", "42954.25")),
        "mfj": ((100000, 25, "8287.50"), (148850, 28, "12753.00"), (226850, 33, "24095.50"), (405100, 35, "32197.50"), (457600, "39.6", "53247.10")),
        "mfs": ((100000, 28, "6376.50"), (113425, 33, "12047.75"), (202550, 35, "16098.75"), (228800, "39.6", "26623.55")),
        "hoh": ((100000, 25, "5587.50"), (127550, 28, "9414.00"), (206600, 33, "19744.00"), (405100, 35, "27846.00"), (432200, "39.6", "47727.20")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet lines 8 and 15.
    "zero_top": _by_status(36900, 73800, 36900, 49400, 73800),
    "fifteen_top": _by_status(406750, 457600, 228800, 432200, 457600),
    # Schedule SE 2014 lines 7 and 15 and Part II.
    "se": {"wage_base": D(117000), "optional_max": D(4800),
           "farm_gross_limit": D(7200), "profit_limit": D(5198)},
    "schedule_c_extra": (),  # line 27b is reserved
    "schedules": {},
    "carry": (),
    "roles": {"interest": "8a", "dividends": "9a", "qualified_dividends": "9b", "deduction": "40",
              "taxable": "43", "tax": "44", "capital_gain": (None, "13"), "business_income": (None, "12"),
              "se_tax": (None, "57"), "se_half": (None, "27")},
    "form1040": {
        "entry": frozenset(["7", "8a", "8b", "9a", "9b", "10", "11", "12", "13", "14", "15a", "15b", "16a", "16b",
                            "17", "18", "19", "20a", "20b", "21", "23", "24", "25", "26", "27", "28", "29", "30",
                            "31a", "32", "33", "34", "35", "45", "46", "48", "49", "50", "51", "52", "53", "54",
                            "57", "58", "59", "60a", "60b", "61", "62", "64", "65", "66a", "66b", "67", "68", "69",
                            "70", "71", "72", "73"]),
        "signed": frozenset(["12", "13", "14", "17", "18", "21"]),
        "before_deduction": (("22", "7 8a 9a 10 11 12 13 14 15b 16b 17 18 19 20b 21", False),
                             ("36", "23 24 25 26 27 28 29 30 31a 32 33 34 35", False),
                             ("37", "22 -36", False), ("38", "37", False)),
        "before_tax": (("41", "38 -40", False), ("43", "41 -42", True)),
        "after_tax": (("47", "44 45 46", False), ("55", "48 49 50 51 52 53 54", False), ("56", "47 -55", True),
                      ("63", "56 57 58 59 60a 60b 61 62", False),
                      ("74", "64 65 66a 67 68 69 70 71 72 73", False), ("75", "74 -63", True),
                      ("78", "63 -74", True)),
    },
}
