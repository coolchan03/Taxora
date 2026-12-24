"""Tax year 2016, transcribed only from the 2016 IRS PDFs.

f1040--2016.pdf, f1040sc/sse--2016.pdf and i1040gi--2016.pdf (pinned in
data/irs-2010-2017-pdf-sha256.json). Tax Table: table_2016.py. 2016 has no numbered Schedules 1-6: all
of these lines are on Form 1040 itself, and the personal exemption (line 42, Deduction for Exemptions
Worksheet) still applies.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


DATA = {
    # i1040gi 2016: Standard Deduction Chart for People Who Were Born Before January 2, 1952, or Were Blind,
    # and the Standard Deduction Worksheet for Dependents (line 40); Form 1040 margin.
    "deduction": {"basic": _by_status(6300, 12600, 6300, 9300, 12600),
                  "additional": _by_status(1550, 1250, 1250, 1550, 1250),
                  "floor": D(1050), "earned_add": D(350), "earned_over": D(700)},
    # i1040gi 2016 Deduction for Exemptions Worksheet (line 42).
    "exemptions": {"amount": D(4050), "threshold": _by_status(259400, 311300, 155650, 285350, 311300),
                   "range": _by_status(122500, 122500, 61250, 122500, 122500),
                   "step": _by_status(2500, 2500, 1250, 2500, 2500), "line": "42"},
    # i1040gi 2016 Tax Computation Worksheet (line 44): (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 28, "6963.25"), (190150, 33, "16470.75"), (413350, 35, "24737.75"),
                   (415050, "39.6", "43830.05")),
        "mfj": ((100000, 25, "8457.50"), (151900, 28, "13014.50"), (231450, 33, "24587.00"),
                (413350, 35, "32854.00"), (466950, "39.6", "54333.70")),
        "mfs": ((100000, 28, "6507.25"), (115725, 33, "12293.50"), (206675, 35, "16427.00"),
                (233475, "39.6", "27166.85")),
        "hoh": ((100000, 25, "5702.50"), (130150, 28, "9607.00"), (210800, 33, "20147.00"),
                (413350, 35, "28414.00"), (441000, "39.6", "48700.00")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet lines 8 and 15.
    "zero_top": _by_status(37650, 75300, 37650, 50400, 75300),
    "fifteen_top": _by_status(415050, 466950, 233475, 441000, 466950),
    # Schedule SE 2016 lines 7 and 15 and Part II.
    "se": {"wage_base": D(118500), "optional_max": D(5040), "farm_gross_limit": D(7560),
           "profit_limit": D(5457)},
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
