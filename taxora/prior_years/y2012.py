"""Tax year 2012, transcribed only from the 2012 IRS PDFs.

f1040--2012.pdf, f1040sc/sse--2012.pdf and i1040gi--2012.pdf (pinned in data/irs-2010-2017-pdf-sha256.json).
Tax Table: table_2012.py. Same Form 1040 line layout as 2013. Rules that differ from 2013:
no exemption phase-out (line 42 is $3,800 times line 6d), no 20% capital gain rate (the Qualified Dividends and
Capital Gain Tax Worksheet has only the 0% and 15% amounts), and the 10.4% self-employment social security rate
with the Schedule SE line 13 deduction of 59.6% of line 10 plus half of line 11.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


DATA = {
    # i1040gi 2012: Standard Deduction Chart for People Who Were Born Before January 2, 1948, or Were Blind,
    # and the Standard Deduction Worksheet for Dependents (line 40); Form 1040 margin.
    "deduction": {"basic": _by_status(5950, 11900, 5950, 8700, 11900),
                  "additional": _by_status(1450, 1150, 1150, 1450, 1150),
                  "floor": D(950), "earned_add": D(300), "earned_over": D(650)},
    # Form 1040 (2012) line 42: "Exemptions. Multiply $3,800 by the number on line 6d."
    "exemptions": {"amount": D(3800), "threshold": None, "line": "42"},
    # i1040gi 2012 Tax Computation Worksheet (line 44): (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 28, "6539.50"), (178650, 33, "15472.00"), (388350, 35, "23239.00")),
        "mfj": ((100000, 25, "7940.00"), (142700, 28, "12221.00"), (217450, 33, "23093.50"), (388350, 35, "30860.50")),
        "mfs": ((100000, 28, "6110.50"), (108725, 33, "11546.75"), (194175, 35, "15430.25")),
        "hoh": ((100000, 25, "5355.00"), (122300, 28, "9024.00"), (198050, 33, "18926.50"), (388350, 35, "26693.50")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet line 8; no 20% amount this year.
    "zero_top": _by_status(35350, 70700, 35350, 47350, 70700),
    "fifteen_top": None,
    # Schedule SE 2012 lines 7, 10 (10.4%) and 13 and Part II.
    "se": {"wage_base": D(110100), "optional_max": D(4520),
           "farm_gross_limit": D(6780), "profit_limit": D(4894),
           "ss_rate": "0.104", "employer_equivalent": True},
    "schedule_c_extra": (),  # line 27b is reserved
    "schedules": {},
    "carry": (),
    "roles": {"interest": "8a", "dividends": "9a", "qualified_dividends": "9b", "deduction": "40",
              "taxable": "43", "tax": "44", "capital_gain": (None, "13"), "business_income": (None, "12"),
              "se_tax": (None, "56"), "se_half": (None, "27")},
    # Like 2013, there is no line 46 for the premium tax credit repayment, so lines 46-76 sit one or two numbers
    # lower than in 2014-2017 (f1040--2012.pdf page 2); line 67 is reserved.
    "form1040": {
        "entry": frozenset(["7", "8a", "8b", "9a", "9b", "10", "11", "12", "13", "14", "15a", "15b", "16a", "16b",
                            "17", "18", "19", "20a", "20b", "21", "23", "24", "25", "26", "27", "28", "29", "30",
                            "31a", "32", "33", "34", "35", "45", "47", "48", "49", "50", "51", "52", "53",
                            "56", "57", "58", "59a", "59b", "60", "62", "63", "64a", "64b", "65", "66",
                            "68", "69", "70", "71"]),
        "signed": frozenset(["12", "13", "14", "17", "18", "21"]),
        "before_deduction": (("22", "7 8a 9a 10 11 12 13 14 15b 16b 17 18 19 20b 21", False),
                             ("36", "23 24 25 26 27 28 29 30 31a 32 33 34 35", False),
                             ("37", "22 -36", False), ("38", "37", False)),
        "before_tax": (("41", "38 -40", False), ("43", "41 -42", True)),
        "after_tax": (("46", "44 45", False), ("54", "47 48 49 50 51 52 53", False), ("55", "46 -54", True),
                      ("61", "55 56 57 58 59a 59b 60", False),
                      ("72", "62 63 64a 65 66 68 69 70 71", False), ("73", "72 -61", True),
                      ("76", "61 -72", True)),
    },
}
