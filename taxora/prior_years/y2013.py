"""Tax year 2013, transcribed only from the 2013 IRS PDFs.

f1040--2013.pdf, f1040sc/sse--2013.pdf and i1040gi--2013.pdf (pinned in
data/irs-2010-2017-pdf-sha256.json). Tax Table: table_2013.py. 2013 has no numbered Schedules 1-6: all
of these lines are on Form 1040 itself (lines 7-45 as in 2014-2017; lines 46-76 its own), and the personal exemption (line 42,
Deduction for Exemptions Worksheet) applies.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


DATA = {
    # i1040gi 2013: Standard Deduction Chart for People Who Were Born Before January 2, 1949, or Were Blind,
    # and the Standard Deduction Worksheet for Dependents (line 40); Form 1040 margin.
    "deduction": {"basic": _by_status(6100, 12200, 6100, 8950, 12200),
                  "additional": _by_status(1500, 1200, 1200, 1500, 1200),
                  "floor": D(1000), "earned_add": D(350), "earned_over": D(650)},
    # i1040gi 2013 Deduction for Exemptions Worksheet (line 42).
    "exemptions": {"amount": D(3900), "threshold": _by_status(250000, 300000, 150000, 275000, 300000),
                   "range": _by_status(122500, 122500, 61250, 122500, 122500),
                   "step": _by_status(2500, 2500, 1250, 2500, 2500), "line": "42"},
    # i1040gi 2013 Tax Computation Worksheet (line 44): (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 28, "6706.75"), (183250, 33, "15869.25"), (398350, 35, "23836.25"), (400000, "39.6", "42236.25")),
        "mfj": ((100000, 25, "8142.50"), (146400, 28, "12534.50"), (223050, 33, "23687.00"), (398350, 35, "31654.00"), (450000, "39.6", "52354.00")),
        "mfs": ((100000, 28, "6267.25"), (111525, 33, "11843.50"), (199175, 35, "15827.00"), (225000, "39.6", "26177.00")),
        "hoh": ((100000, 25, "5497.50"), (125450, 28, "9261.00"), (203150, 33, "19418.50"), (398350, 35, "27385.50"), (425000, "39.6", "46935.50")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet lines 8 and 15.
    "zero_top": _by_status(36250, 72500, 36250, 48600, 72500),
    "fifteen_top": _by_status(400000, 450000, 225000, 425000, 450000),
    # Schedule SE 2013 lines 7 and 15 and Part II.
    "se": {"wage_base": D(113700), "optional_max": D(4640),
           "farm_gross_limit": D(6960), "profit_limit": D(5024)},
    "schedule_c_extra": (),  # line 27b is reserved
    "schedules": {},
    "carry": (),
    "roles": {"interest": "8a", "dividends": "9a", "qualified_dividends": "9b", "deduction": "40",
              "taxable": "43", "tax": "44", "capital_gain": (None, "13"), "business_income": (None, "12"),
              "se_tax": (None, "56"), "se_half": (None, "27")},
    # 2013 has no line 46 for the premium tax credit repayment, so lines 46-76 sit one or two numbers
    # lower than in 2014-2017 (f1040--2013.pdf page 2); line 67 is reserved.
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
