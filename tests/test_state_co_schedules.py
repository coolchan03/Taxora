"""Colorado 2025 DR 0104AD, PN, CR and AMT. Every expected figure was worked by hand from the form lines and the 104 Book."""
import unittest
from decimal import Decimal

from taxora.state_co_0104 import compute_dr0104
from taxora.state_co_schedules import compute_dr0104ad, compute_dr0104amt, compute_dr0104cr, compute_dr0104pn
from test_state_mo_schedules import keys


class ColoradoSchedules(unittest.TestCase):
    def test_subtractions(self):
        # 66 years old: 18,000 of social security in full, pension limited to 24,000 - 18,000. Spouse 58, income over 95,000: 20,000 then nothing.
        r = keys(compute_dr0104ad, filing_status="mfj", federal_agi="120000", age_count=66, spouse_age_count=58, line_1="500", line_3="18000",
                 line_4="30000", line_5="21000", line_6="5000", line_12="1700", line_10="40000")
        self.assertEqual([r[k] for k in ("3", "4", "5", "6", "10", "12", "22")], [18000, 6000, 20000, 0, 38100, 1200, 83800])
        r = keys(compute_dr0104ad, filing_status="single", federal_agi="75000", age_count=60, line_3="21000", line_4="100")
        self.assertEqual((r["3"], r["4"]), (21000, 0))
        r = keys(compute_dr0104ad, filing_status="single", age_count=40, benefits_because_of_a_death=True, line_4="22000", line_7="16000")
        self.assertEqual((r["4"], r["7"]), (20000, 15000))
        for kw, words in (({"line_4": "1"}, "need the person's age"), ({"line_4": "1", "age_count": 40}, "because of a death"),
                          ({"line_5": "1"}, "joint return"), ({"line_7": "1", "age_count": 55}, "under 55"),
                          ({"line_12": "1", "itemized_on_federal_return": True}, "itemized"), ({"filing_status": "x"}, "must be one")):
            with self.assertRaisesRegex(ValueError, words):
                keys(compute_dr0104ad, **{"filing_status": "single", **kw})

    def test_part_year(self):
        r = keys(compute_dr0104pn, line_4="60000", line_5="25000", line_6="3000", line_7="1000", line_20="63000", line_22="1000", line_23="400",
                 line_24="62000", line_30="2000", line_31="600", line_35="2000")
        self.assertEqual((r["21"], r["25"], r["32"], r["33"], r["34"], r["36"]), (26000, 25600, 60000, 25000, Decimal("41.6667"), 833))
        with self.assertRaisesRegex(ValueError, "line 24"):
            keys(compute_dr0104pn, line_20="5")
        full = compute_dr0104(filing_status="single", federal_taxable_income="60000", federal_agi="75000", reviewed=True)
        part = compute_dr0104(filing_status="single", federal_taxable_income="60000", federal_agi="75000", part_year_or_nonresident=True,
                              dr0104pn_percentage_line_34="41.6667", reviewed=True)
        self.assertEqual((full["13"], part["13"]), (2640, 1100))
        for kw, words in (({"part_year_or_nonresident": True}, "need the percentage"), ({"dr0104pn_percentage_line_34": "5"}, "only for a part-year"),
                          ({"part_year_or_nonresident": True, "dr0104pn_percentage_line_34": "-5"}, "negative"),
                          ({"part_year_or_nonresident": True, "dr0104pn_percentage_line_34": "5", "tabor_eligible": True}, "TABOR")):
            with self.assertRaisesRegex(ValueError, words):
                compute_dr0104(filing_status="single", federal_taxable_income="60000", federal_agi="75000", reviewed=True, **kw)

    def test_credits(self):
        r = keys(compute_dr0104cr, line_1="600", line_4="2001", line_28="2000", line_29="10000", line_30="60000", line_33="300", line_43a="150",
                 line_43b="100")
        self.assertEqual((r["5"], r["26"], r["31"], r["32"], r["34"], r["64a"], r["65"]), (1001, 1601, Decimal("16.6667"), 333, 300, 150, 400))
        r = keys(compute_dr0104cr, line_4="2000", part_year_percentage_dr0104pn_line_34="41.6667")
        self.assertEqual((r["6"], r["26"]), (417, 417))
        for kw, words in (({"line_43b": "1"}, "exceed credit available"), ({"line_33": "1", "colorado_nonresident": True}, "nonresident"),
                          ({"part_year_percentage_dr0104pn_line_34": "-1"}, "negative")):
            with self.assertRaisesRegex(ValueError, words):
                keys(compute_dr0104cr, **kw)

    def test_amt(self):
        r = keys(compute_dr0104amt, line_1="200000", line_2="10000", line_4="5000", line_7="6500")
        self.assertEqual((r["5"], r["6"], r["8"]), (205000, 7114, 614))  # 7,113.50
        r = keys(compute_dr0104amt, line_1="200000", line_t1="200000", line_c1="50000", part_year_or_nonresident=True)
        self.assertEqual((r["percent"], r["6"]), (25, 1735))
        with self.assertRaisesRegex(ValueError, "only for a part-year"):
            keys(compute_dr0104amt, line_t1="1")


if __name__ == "__main__":
    unittest.main()
