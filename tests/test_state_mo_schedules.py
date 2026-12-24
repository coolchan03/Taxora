"""Missouri 2025 MO-A, MO-NRI, MO-CR, MO-PTS and MO-WFTC. Every expected figure was worked by hand from the form lines."""
import unittest

from taxora.state_mo_1040 import compute_mo1040
from taxora.state_mo_schedules import (compute_mo_a, compute_mo_a_itemized, compute_mo_a_pension, compute_mo_cr, compute_mo_cr_1, compute_mo_nri,
                                       compute_mo_pts, compute_mo_wftc)


def keys(function, **lines):
    """Short names (line_1y) for the long keyword names on the screen."""
    import inspect
    names = list(inspect.signature(function).parameters)
    out = {}
    for k, v in lines.items():
        found = [n for n in names if n == k or n.startswith(k + "_")]
        out[found[0] if found else k] = v
    return function(reviewed=True, **out)


class MissouriSchedules(unittest.TestCase):
    def test_mo_a_part_1(self):
        r = keys(compute_mo_a, line_1y="100", line_6y="50", line_8s="20", line_18y="1000")
        self.assertEqual((r["7y"], r["7s"], r["19y"], r["19s"]), (150, 0, 1000, 20))

    def test_mo_a_part_2(self):
        r = keys(compute_mo_a_itemized, line_1="30000", line_2="5000", line_6="1200", line_9="4000", line_10="500")
        self.assertEqual((r["8"], r["11"], r["12"]), (36200, 3500, 32700))
        # 50,000 of taxes, 30,000 of income tax with 6,000 of earnings tax: 48% of the 40,000 allowed.
        r = keys(compute_mo_a_itemized, line_1="60000", line_w1="50000", line_w2="30000", line_w3="6000", line_w6="40000",
                 state_and_local_taxes_were_limited=True)
        self.assertEqual((r["w5"], r["11"], r["12"]), (48, 19200, 40800))
        with self.assertRaisesRegex(ValueError, "only for a limited"):
            keys(compute_mo_a_itemized, line_w1="1")
        with self.assertRaisesRegex(ValueError, "line 10"):
            keys(compute_mo_a_itemized, line_10="1")
        with self.assertRaisesRegex(ValueError, "lines 9 and 10 are zero"):
            keys(compute_mo_a_itemized, line_9="1", state_and_local_taxes_were_limited=True)

    def test_mo_a_part_3(self):
        r = keys(compute_mo_a_pension, filing_status="mfj", line_a1y="60000", line_c1y="10000", line_b1="50000", line_b2="10000",
                 line_b6y="9000", line_b6s="4000", age_62_or_older=True)
        self.assertEqual((r["a4y"], r["b5"], r["b8"], r["b9"], r["c4"], r["total"]), (37633, 8000, 10000, 2000, 10000, 49633))
        with self.assertRaisesRegex(ValueError, "62 or older"):
            keys(compute_mo_a_pension, filing_status="mfj", line_c1s="1", age_62_or_older=True)
        with self.assertRaisesRegex(ValueError, "not both"):
            keys(compute_mo_a_pension, filing_status="mfj", line_c1y="1", line_c2y="1", age_62_or_older=True)
        with self.assertRaisesRegex(ValueError, "filing status"):
            keys(compute_mo_a_pension, filing_status="x")

    def test_mo_nri_and_line_32(self):
        r = keys(compute_mo_nri, line_a1="30000", line_f1="-2000", line_q1="500", line_2y="60000")
        self.assertEqual((r["p1"], r["r1"], r["u1"], r["3y"]), (28000, 27500, 27500, 46))
        self.assertEqual(str(keys(compute_mo_nri, line_a1="100", line_2y="60000")["3y"]), "0.1667")
        with self.assertRaisesRegex(ValueError, "line 2"):
            keys(compute_mo_nri, line_a1="30000")
        full = compute_mo1040(filing_status="single", federal_agi="60000", reviewed=True)
        part = compute_mo1040(filing_status="single", federal_agi="60000", part_year_or_nonresident=True, mo_nri_percent_you="46", reviewed=True)
        self.assertEqual(part["33Y"], round(full["30Y"] * 46 / 100))
        for kw, words in (({"part_year_or_nonresident": True}, "needs the MO-NRI"), ({"mo_nri_percent_you": "101"}, "0 to 100"),
                          ({"mo_nri_percent_you": "50", "resident_credit": ("5", "0")}, "not both")):
            with self.assertRaisesRegex(ValueError, words):
                compute_mo1040(filing_status="single", federal_agi="60000", reviewed=True, **kw)

    def test_one_negative_column(self):
        r = compute_mo1040(filing_status="mfj", federal_agi="-15000", spouse_federal_agi="60000", reviewed=True)
        self.assertEqual((r["6"], r["7Y"], r["7S"], r["27Y"]), (45000, 0, 100, 0))

    def test_mo_cr(self):
        r = keys(compute_mo_cr, line_1y="80000", line_2y="3000", line_3y="20000", line_10y="700", line_1s="100", line_2s="10", line_3s="500",
                 line_10s="50")
        self.assertEqual((r["8y"], r["9y"], r["11y"], r["8s"], r["11s"]), (25, 750, 700, 100, 10))
        r = keys(compute_mo_cr_1, line_1y="80000", line_2y="20000", line_4y="3000")
        self.assertEqual((r["3y"], r["5y"]), (25, 750))

    def test_mo_pts_chart(self):
        go = lambda **k: keys(compute_mo_pts, **k)
        self.assertEqual(go(line_1="14300", line_11="900")["14"], 900)
        # Chart page 51: income 15,201-15,500, tax 501-525 -> 474. Page 50: 29,901-30,000, tax 1,026-1,050 -> 45.
        self.assertEqual(go(line_1="15300", line_11="510")["14"], 474)
        self.assertEqual(go(line_1="30000", line_11="1050")["14"], 45)
        r = go(line_1="20000", line_12="800", married_filing_combined=True, housing="rented or owned part of the year")
        self.assertEqual((r["9"], r["10"], r["13"], r["14"]), (2000, 18000, 750, 591))  # row 17,901-18,200, tax 726-750
        for kw, words in (({"line_1": "30001"}, "30,000"), ({"line_1": "27201", "housing": "rented or owned part of the year"}, "27,200"),
                          ({"housing": "x"}, "housing"), ({"sixty_five_or_older_but_part_year_resident": True}, "full-year")):
            with self.assertRaisesRegex(ValueError, words):
                go(**kw)

    def test_mo_wftc(self):
        r = keys(compute_mo_wftc, filing_status="hoh", line_5="4000", line_7="900", line_8="200")
        self.assertEqual((r["6"], r["9"], r["10"]), (800, 700, 700))
        for kw, words in (({"filing_status": "mfs"}, "separately"), ({"filing_status": "x"}, "must be one"),
                          ({"filing_status": "hoh", "investment_income": "4401"}, "4,400"),
                          ({"filing_status": "hoh", "claimed_as_dependent": True}, "dependent")):
            with self.assertRaisesRegex(ValueError, words):
                keys(compute_mo_wftc, **kw)


if __name__ == "__main__":
    unittest.main()
