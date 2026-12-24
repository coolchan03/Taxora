"""Hand-checked tests for New Jersey 2025 Form NJ-2210 (taxora/state_nj_2210.py) and its link to NJ-1040 line 52.

Form, worksheets and instructions: nj-2210-2025.pdf, pinned in data/nj-2025-sources-sha256.json. Option 1 multipliers
.018, .027, .036 and .025.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_nj_2210 import compute_nj2210
from taxora.state_nj_nj1040 import compute_nj1040


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class FormNJ2210(unittest.TestCase):
    def test_nothing_paid(self):
        # 4a = 80% of 10,000 = 8,000; 5 = 2,000 each. Option 1 balances 2,000, 4,000, 6,000, 8,000:
        # 36.00 + 108.00 + 216.00 + 200.00 = 560.
        r = compute_nj2210(line1="10000")
        self.assertEqual([r["opt1_" + c]["E"] for c in "ABCD"], [2000, 4000, 6000, 8000])
        self.assertEqual([r["opt1_" + c]["G"] for c in "ABCD"], [D("36.00"), D("108.00"), D("216.00"), D("200.00")])
        self.assertEqual(r["19"], 560)

    def test_part_one_and_a_catch_up(self):
        # 4b = 6,000 < 8,000; 5 = 1,500. Withholding 2,000 (500 a quarter); estimates 0, 2,000, 1,000, 1,000.
        # Part I: (A) 10 = 500, 12 = 1,000; (B) 8 = 2,500, 9 = 1,000, 10 = 1,500, 12 = 0, 13 = 0.
        r = compute_nj2210(line1="10000", line2="2000", prior_year_tax="6000",
                           estimated_payments=["0", "2000", "1000", "1000"])
        self.assertEqual((r["12A"], r["8B"], r["9B"], r["10B"], r["12B"], r["13B"]), (1000, 2500, 1000, 1500, 0, 0))
        # Option 1: E = 1,000, then 1,500 + 1,000 - 2,500 = 0, then 0, 0: 1,000 x .018 = 18.00.
        self.assertEqual(([r["opt1_" + c]["E"] for c in "ABCD"], r["19"]), ([1000, 0, 0, 0], 18))

    def test_exceptions(self):
        self.assertIn("exception", compute_nj2210(line1="5000", line2="4700"))
        # Exception 1: 25% of the 2024 tax (2,000) met by 2,000 paid in column A; B-D short of 4,000, 6,000, 8,000.
        r = compute_nj2210(line1="10000", prior_year_tax="8000", estimated_payments=["2000", "0", "0", "0"])
        self.assertEqual((r["15A"], r["opt1_A"]["G"], r["opt1_B"]["E"], r["19"]), (2000, 0, 2000, 54 + 144 + 150))
        # Exception 3: 20%, 40%, 60% of 0, nothing earned by August 31: A-C not charged, D: 8,000 x .025 = 200.
        r = compute_nj2210(line1="10000", exception3_tax=["0", "0", "0"])
        self.assertEqual((r["opt1_C"]["exception"], r["19"]), ("Exception 3", 200))
        with self.assertRaises(ValueError):
            compute_nj2210(line1="10000", late_payments=True)

    def test_nj1040_line_52(self):
        base = dict(filing_status="single", wages="200000", reviewed=True)
        plain = compute_nj1040(**base)
        r = compute_nj1040(**base, nj2210={})
        self.assertEqual((r["nj2210"]["1"], r["52"]), (plain["50"], r["nj2210"]["19"]))
        self.assertEqual(r["54"], plain["54"] + r["52"])
        with self.assertRaises(ValueError):
            compute_nj1040(**base, estimate_interest="5", nj2210={})

    def test_screen_boxes(self):
        from taxora import entry_states
        r = entry_states.compute("NJ NJ-1040", {"filing_status": "single", "wages": "200000", "reviewed": "1",
                                                "nj2210.estimated_payments.A": "1000"})
        self.assertEqual((r["nj2210"]["6A"] >= 1000, r["52"]), (True, r["nj2210"]["19"]))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NJ2210Option2(unittest.TestCase):
    def setUp(self):
        from taxora.state_nj_2210 import compute_nj2210
        self.f = compute_nj2210

    def test_months_or_fractions(self):
        # 4a = 8,000, 2,000 a quarter. June's 2,000 paid July 20: June 15 to July 20 is one month and a fraction = 2 months
        # at 10.75% / 12 = 35.83
        r = self.f(line1="10000", estimated_payments=["2000", "0", "2000", "2000"], later_payments=[["2025-07-20", "2000"]])
        self.assertEqual((r["option"], r["opt2_B"]["interest"], r["19"]), (2, D("35.83"), 36))
        self.assertEqual(r["6C"], 4000)   # the July payment counts in the next column on line 6

    def test_rate_change_and_open_to_april_15(self):
        r = self.f(line1="10000", later_payments=[["2026-04-15", "1"]])
        # A: 9 months at 10.75% and 3 at 10% on 2,000 = 211.25; B 7 + 3 = 175.42; C 4 + 3 = 121.67; D 3 at 10% = 50.00
        self.assertEqual([r["opt2_" + c]["interest"] for c in "ABCD"], [D("211.25"), D("175.42"), D("121.67"), D("50.00")])
        self.assertEqual(r["19"], 558)    # Option 1 gives 560 on the same facts
        with self.assertRaisesRegex(ValueError, "later_payments"):
            self.f(line1="10000", late_payments=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NJ2210NR(unittest.TestCase):
    def test_on_the_nj1040nr(self):
        from taxora.state_nj_1040nr import compute_1040nr
        base = dict(filing_status="single", income_everywhere={"15": "300000"}, income_new_jersey={"15": "200000"},
                    withholding="1000", reviewed=True)
        plain = compute_1040nr(**base)
        r = compute_1040nr(**base, nj2210nr={})
        self.assertEqual((r["nj2210nr"]["form"], r["nj2210nr"]["1"], r["nj2210nr"]["2"]), ("NJ-2210NR", plain["47"], 1000))
        self.assertEqual((r["48"], r["49"]), (r["nj2210nr"]["19"], plain["49"] + r["nj2210nr"]["19"]))
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_1040nr(**base, estimate_interest="5", nj2210nr={})


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NJ2210OnNJ1041(unittest.TestCase):
    def test_fiduciary_return(self):
        from taxora.state_nj_1041 import compute_nj1041
        base = dict(income={"6": "300000"}, payments={"37": "1000"}, reviewed=True)
        plain = compute_nj1041(**base)
        r = compute_nj1041(**base, nj2210={})
        self.assertEqual((r["nj2210"]["1"], r["nj2210"]["2"]), (plain["31"], 1000))
        self.assertEqual((r["32"], r["33"], r["39"]), (r["nj2210"]["19"], plain["33"] + r["nj2210"]["19"], plain["39"] + r["nj2210"]["19"]))
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_nj1041(income={"6": "300000"}, payments={"37": "1000", "32": "5"}, nj2210={}, reviewed=True)
