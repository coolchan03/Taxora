"""2025 individual NOL deduction (Schedule 1 line 8a) into the Form 1040 chain.

Source: Instructions for Form 172 (Rev. December 2024), "NOL deduction limitation": the deduction
is pre-2018 NOLs plus the lesser of post-2017 NOLs or 80% of (taxable income without the NOL, QBI
and section 250 deductions, less the pre-2018 NOLs). 2025 Form 1040: taxable income is line 11
less lines 12e and 13b (line 13a QBI left out); Schedule 1 line 8a is entered as a negative amount
in line 9, so line 10 and Form 1040 line 8 fall by the deduction.
"""
import unittest

from taxora.form1040_chain import ChainError, chain
from taxora.individual_nol_2025 import deduction
from taxora.schedule1_1040 import schedule1


def lines(**kw):
    d = {k: "0.00" for k in ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "12e", "13a", "13b", "16",
                             "17", "19", "20", "23", "25d", "26", "27a", "28", "29", "30", "31")}
    d.update(kw)
    return d


class IndividualNolTests(unittest.TestCase):
    def setUp(self):
        # Wages 30,000 and Schedule 1 line 5 rental income 50,000: line 11 before the NOL is 80,000.
        self.s1 = schedule1("single", {"5": "50000"}, {})
        self.lines = lines(**{"1z": "30000", "12e": "15750"})

    def run_nol(self, pre, post):
        return chain(self.lines, schedule1=self.s1,
                     nol={"pre2018_carryover": pre, "post2017_carryover": post,
                          "deductions_fixed": True})

    def test_post2017_nol_limited_to_80_percent(self):
        r = self.run_nol("0", "60000")
        # Base 80,000 - 15,750 = 64,250; 80% = 51,400 < 60,000, so line 8a = 51,400 and
        # 8,600 carries to 2026. Line 8 = 50,000 - 51,400 = -1,400; line 11 = 28,600;
        # line 15 = 28,600 - 15,750 = 12,850 (= 64,250 - 51,400).
        self.assertEqual((r["nol"]["base"], r["nol"]["limit_80pct"], r["nol"]["deduction"]),
                         ("64250.00", "51400.00", "51400.00"))
        self.assertEqual(r["nol"]["post2017_carryover_out"], "8600.00")
        self.assertEqual((r["9"], r["11a"], r["15"]), ("28600.00", "28600.00", "12850.00"))

    def test_pre2018_nol_used_in_full_before_the_80_percent_limit(self):
        r = self.run_nol("10000", "60000")
        # 80% x (64,250 - 10,000) = 43,400; deduction 53,400; post-2017 carryover out 16,600;
        # line 15 = 64,250 - 53,400 = 10,850.
        self.assertEqual((r["nol"]["deduction"], r["nol"]["post2017_carryover_out"], r["15"]),
                         ("53400.00", "16600.00", "10850.00"))

    def test_small_nol_used_in_full(self):
        r = self.run_nol("0", "5000")
        self.assertEqual((r["nol"]["deduction"], r["nol"]["post2017_carryover_out"], r["15"]),
                         ("5000.00", "0.00", "59250.00"))

    def test_refusals(self):
        with self.assertRaises(ChainError):  # pre-2018 NOL above the base needs Form 172 Part II
            self.run_nol("70000", "0")
        with self.assertRaises(ChainError):
            chain(self.lines, schedule1=self.s1, nol={"pre2018_carryover": "0",
                                                      "post2017_carryover": "1",
                                                      "deductions_fixed": False})
        with self.assertRaises(ChainError):
            chain(self.lines, nol={"pre2018_carryover": "0", "post2017_carryover": "1",
                                   "deductions_fixed": True})
        with self.assertRaises(ChainError):  # QBI is limited by taxable income after the NOL
            chain(dict(self.lines, **{"13a": "1000"}), schedule1=self.s1,
                  nol={"pre2018_carryover": "0", "post2017_carryover": "1", "deductions_fixed": True})
        with self.assertRaises(ValueError):
            deduction(agi_before_nol="1", line12e="0", line13b="0", pre2018_carryover="-1",
                      post2017_carryover="0", deductions_fixed=True)


if __name__ == "__main__":
    unittest.main()
