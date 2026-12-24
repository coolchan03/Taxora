"""Tax year 2017, transcribed only from the 2017 IRS PDFs.

f1040--2017.pdf, f1040sb/sc/sse--2017.pdf and i1040gi--2017.pdf (pinned in
data/irs-2010-2017-pdf-sha256.json). Tax Table: table_2017.py. 2017 has no numbered Schedules 1-6: all
of these lines are on Form 1040 itself, and the personal exemption (line 42, Deduction for Exemptions
Worksheet) still applies.
"""
from decimal import Decimal as D


def _by_status(single, mfj, mfs, hoh, qss):
    return {"single": D(single), "mfj": D(mfj), "mfs": D(mfs), "hoh": D(hoh), "qss": D(qss)}


DATA = {
    # i1040gi 2017: Standard Deduction Chart for People Who Were Born Before January 2, 1953, or Were Blind,
    # and the Standard Deduction Worksheet for Dependents (line 40); Form 1040 margin.
    "deduction": {"basic": _by_status(6350, 12700, 6350, 9350, 12700),
                  "additional": _by_status(1550, 1250, 1250, 1550, 1250),
                  "floor": D(1050), "earned_add": D(350), "earned_over": D(700)},
    # i1040gi 2017 Deduction for Exemptions Worksheet (line 42).
    "exemptions": {"amount": D(4050), "threshold": _by_status(261500, 313800, 156900, 287650, 313800),
                   "range": _by_status(122500, 122500, 61250, 122500, 122500),
                   "step": _by_status(2500, 2500, 1250, 2500, 2500), "line": "42"},
    # i1040gi 2017 Tax Computation Worksheet (line 44): (income over, rate %, subtraction).
    "computation": {
        "single": ((100000, 28, "7018.25"), (191650, 33, "16600.75"), (416700, 35, "24934.75"),
                   (418400, "39.6", "44181.15")),
        "mfj": ((100000, 25, "8522.50"), (153100, 28, "13115.50"), (233350, 33, "24783.00"),
                (416700, 35, "33117.00"), (470700, "39.6", "54769.20")),
        "mfs": ((100000, 28, "6557.75"), (116675, 33, "12391.50"), (208350, 35, "16558.50"),
                (235350, "39.6", "27384.60")),
        "hoh": ((100000, 25, "5747.50"), (131200, 28, "9683.50"), (212500, 33, "20308.50"),
                (416700, 35, "28642.50"), (444550, "39.6", "49091.80")),
    },
    # Qualified Dividends and Capital Gain Tax Worksheet lines 8 and 15.
    "zero_top": _by_status(37950, 75900, 37950, 50800, 75900),
    "fifteen_top": _by_status(418400, 470700, 235350, 444550, 470700),
    # Schedule SE 2017 lines 7 and 15 and Part II.
    "se": {"wage_base": D(127200), "optional_max": D(5200), "farm_gross_limit": D(7800),
           "profit_limit": D(5631)},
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
