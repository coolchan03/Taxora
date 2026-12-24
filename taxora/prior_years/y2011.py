"""Tax year 2011, transcribed only from the 2011 IRS PDFs.

f1040--2011.pdf, f1040sc/sse--2011.pdf and i1040gi--2011.pdf (pinned in data/irs-2010-2017-pdf-sha256.json).
Tax Table: table_2011.py. Same Form 1040 line layout as 2013 (line 67 is the first-time homebuyer credit). Rules that differ from 2013:
no exemption phase-out (line 42 is $3,700 times line 6d), no 20% capital gain rate (the Qualified Dividends and
Capital Gain Tax Worksheet has only the 0% and 15% amounts), and the 10.4% self-employment social security rate
with the Schedule SE line 13 deduction of 59.6% of line 10 plus half of line 11.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


DATA = {
    # i1040gi 2011: Standard Deduction Chart for People Who Were Born Before January 2, 1947, or Were Blind,
    # and the Standard Deduction Worksheet for Dependents (line 40); Form 1040 margin.
    "deduction": {"basic": _by_status(5800, 11600, 5800, 8500, 11600),
                  "additional": _by_status(1450, 1150, 1150, 1450, 1150),
                  "floor": D(950), "earned_add": D(300), "earned_over": D(650)},
    # Form 1040 (2011) line 42: "Exemptions. Multiply $3,700 by the number on line 6d."
    "exemptions": {"amount": D(3700), "threshold": None, "line": "42"},
    # i1040gi 2011 Tax Computation Worksheet (line 44): (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 28, "6383.00"), (174400, 33, "15103.00"), (379150, 35, "22686.00")),
        "mfj": ((100000, 25, "7750.00"), (139350, 28, "11930.50"), (212300, 33, "22545.50"), (379150, 35, "30128.50")),
        "mfs": ((100000, 28, "5965.25"), (106150, 33, "11272.75"), (189575, 35, "15064.25")),
        "hoh": ((100000, 25, "5232.50"), (119400, 28, "8814.50"), (193350, 33, "18482.00"), (379150, 35, "26065.00")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet line 8; no 20% amount this year.
    "zero_top": _by_status(34500, 69000, 34500, 46250, 69000),
    "fifteen_top": None,
    # Schedule SE 2011 lines 7, 10 (10.4%) and 13 and Part II.
    "se": {"wage_base": D(106800), "optional_max": D(4480),
           "farm_gross_limit": D(6720), "profit_limit": D(4851),
           "ss_rate": "0.104", "employer_equivalent": True},
    # Schedule C (2011) Part I: lines 1a (merchant card payments, "For 2011, enter -0-"), 1b and 1c add up to 1d.
    "schedule_c_receipts": ("1a", "1b", "1c", "1d"),
    "schedule_c_extra": (),  # line 27b is reserved
    "schedules": {},
    "carry": (),
    "roles": {"interest": "8a", "dividends": "9a", "qualified_dividends": "9b", "deduction": "40",
              "taxable": "43", "tax": "44", "capital_gain": (None, "13"), "business_income": (None, "12"),
              "se_tax": (None, "56"), "se_half": (None, "27")},
    # Like 2013, there is no line 46 for the premium tax credit repayment, so lines 46-76 sit one or two numbers
    # lower than in 2014-2017 (f1040--2011.pdf page 2); line 67 is the first-time homebuyer credit.
    "form1040": {
        "entry": frozenset(["7", "8a", "8b", "9a", "9b", "10", "11", "12", "13", "14", "15a", "15b", "16a", "16b",
                            "17", "18", "19", "20a", "20b", "21", "23", "24", "25", "26", "27", "28", "29", "30",
                            "31a", "32", "33", "34", "35", "45", "47", "48", "49", "50", "51", "52", "53",
                            "56", "57", "58", "59a", "59b", "60", "62", "63", "64a", "64b", "65", "66", "67",
                            "68", "69", "70", "71"]),
        "signed": frozenset(["12", "13", "14", "17", "18", "21"]),
        "before_deduction": (("22", "7 8a 9a 10 11 12 13 14 15b 16b 17 18 19 20b 21", False),
                             ("36", "23 24 25 26 27 28 29 30 31a 32 33 34 35", False),
                             ("37", "22 -36", False), ("38", "37", False)),
        "before_tax": (("41", "38 -40", False), ("43", "41 -42", True)),
        "after_tax": (("46", "44 45", False), ("54", "47 48 49 50 51 52 53", False), ("55", "46 -54", True),
                      ("61", "55 56 57 58 59a 59b 60", False),
                      ("72", "62 63 64a 65 66 67 68 69 70 71", False), ("73", "72 -61", True),
                      ("76", "61 -72", True)),
    },
}
