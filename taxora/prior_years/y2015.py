"""Tax year 2015, transcribed only from the 2015 IRS PDFs.

f1040--2015.pdf, f1040sc/sse--2015.pdf and i1040gi--2015.pdf (pinned in
data/irs-2010-2017-pdf-sha256.json). Tax Table: table_2015.py. 2015 has no numbered Schedules 1-6: all
of these lines are on Form 1040 itself (the same line layout as 2017), and the personal exemption (line 42,
Deduction for Exemptions Worksheet) applies.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


DATA = {
    # i1040gi 2015: Standard Deduction Chart for People Who Were Born Before January 2, 1951, or Were Blind,
    # and the Standard Deduction Worksheet for Dependents (line 40); Form 1040 margin.
    "deduction": {"basic": _by_status(6300, 12600, 6300, 9250, 12600),
                  "additional": _by_status(1550, 1250, 1250, 1550, 1250),
                  "floor": D(1050), "earned_add": D(350), "earned_over": D(700)},
    # i1040gi 2015 Deduction for Exemptions Worksheet (line 42).
    "exemptions": {"amount": D(4000), "threshold": _by_status(258250, 309900, 154950, 284050, 309900),
                   "range": _by_status(122500, 122500, 61250, 122500, 122500),
                   "step": _by_status(2500, 2500, 1250, 2500, 2500), "line": "42"},
    # i1040gi 2015 Tax Computation Worksheet (line 44): (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 28, "6928.75"), (189300, 33, "16393.75"), (411500, 35, "24623.75"), (413200, "39.6", "43630.95")),
        "mfj": ((100000, 25, "8412.50"), (151200, 28, "12948.50"), (230450, 33, "24471.00"), (411500, 35, "32701.00"), (464850, "39.6", "54084.10")),
        "mfs": ((100000, 28, "6474.25"), (115225, 33, "12235.50"), (205750, 35, "16350.50"), (232425, "39.6", "27042.05")),
        "hoh": ((100000, 25, "5677.50"), (129600, 28, "9565.50"), (209850, 33, "20058.00"), (411500, 35, "28288.00"), (439000, "39.6", "48482.00")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet lines 8 and 15.
    "zero_top": _by_status(37450, 74900, 37450, 50200, 74900),
    "fifteen_top": _by_status(413200, 464850, 232425, 439000, 464850),
    # Schedule SE 2015 lines 7 and 15 and Part II.
    "se": {"wage_base": D(118500), "optional_max": D(4880),
           "farm_gross_limit": D(7320), "profit_limit": D(5284)},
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
