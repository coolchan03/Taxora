"""New Mexico 2025 PIT-ADJ, PIT-RC, PIT-B, PIT-CR and worksheets. Figures worked by hand from the form lines and tables."""
import unittest
from decimal import Decimal

from taxora.state_nm_pit1 import compute_pit1
from taxora.state_nm_schedules import (compute_child_day_care, compute_other_state_credit, compute_pit_adj, compute_pit_b, compute_pit_cr, compute_pit_rc)
from test_state_mo_schedules import keys


class NewMexicoSchedules(unittest.TestCase):
    def refuse(self, function, base, *cases):
        for kw, words in cases:
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                keys(function, **{**base, **kw})

    def test_pit_adj(self):
        # 34,000 is two steps of 3,000 over 30,000: 8,000 - 2,000 = 6,000 a person.
        r = keys(compute_pit_adj, filing_status="2", federal_agi="34000", people_65_or_blind_count=2, line_1="100", line_5="50", line_25="9000",
                 line_27="2000", teachers_count=2, medical_expenses_28000_and_age_65=True)
        self.assertEqual((r["6"], r["13"], r["18"], r["28"]), (150, 12000, 3000, 26000))
        for status, agi, amount in (("1", "18000", 8000), ("1", "18001", 7000), ("1", "28500", 1000), ("1", "28501", 0), ("3", "25500", 1000), ("4", "51000", 1000)):
            with self.subTest(status=status, agi=agi):
                self.assertEqual(keys(compute_pit_adj, filing_status=status, federal_agi=agi, people_65_or_blind_count=1)["13"], amount)
        self.refuse(compute_pit_adj, dict(filing_status="3", federal_agi="60000"), (dict(line_19="5001"), "5,000"), (dict(line_23="25001"), "25,000"),
                    (dict(line_24="30001"), "30,000"), (dict(line_27="1001"), "1,000"), (dict(federal_agi="75001", line_25="1"), "Table 2"),
                    (dict(line_12="5", people_65_or_blind_count=1), "12 and 13"), (dict(filing_status="6"), "status"))

    def test_pit_rc(self):
        # Instruction example for section 4: 800 of tax, income 19,000, 45% = 360, limited to 350.
        r = keys(compute_pit_rc, filing_status="1", federal_agi="19000", line_4="19000", statements_a_to_d_true=True, county="Santa Fe", line_18a="800",
                 you_are_65=True, qualifying_children_count=2)
        self.assertEqual((r["3"], r["14"], r["18b"], r["18c"], r["25"], r["26"]), (3, 166, 45, 350, 1274, 1790))
        # Section 3: 200 + 6% of 3,000 = 380; Table 2 at 9,500 is 75; 305 is limited to 250. Table 1, 2 exemptions + 2 for age, 9,001-10,000: 488.
        r = keys(compute_pit_rc, filing_status="2", exemptions=2, federal_agi="0", line_5="9500", statements_a_to_d_true=True, spouse_is_65=True, line_15="200",
                 line_16a="3000")
        self.assertEqual((r["14"], r["16c"], r["17a"], r["17b"], r["17c"], r["26"]), (488, 180, 380, 75, 250, 738))
        # Separate: (380 - 75) / 2 = 152.5, limited to 125; child care (900 - 100) / 2; adoption 750; child 637 / 2 = 318.5 -> 319.
        r = keys(compute_pit_rc, filing_status="3", exemptions=1, federal_agi="0", line_5="9500", statements_a_to_d_true=True, you_are_65=True, line_15="380",
                 line_2h="1", line_g="900", line_21="100", child_care_dependents=2, special_needs_adopted_count=1, qualifying_children_count=1)
        self.assertEqual((r["13a"], r["14"], r["17c"], r["22"], r["24"], r["25"]), (2, 144, 125, 400, 750, 319))
        self.assertEqual(keys(compute_pit_rc, filing_status="1", federal_agi="36001", line_4="36001", statements_a_to_d_true=True)["26"], 0)
        base = dict(filing_status="1", federal_agi="0", statements_a_to_d_true=True)
        self.refuse(compute_pit_rc, base, (dict(line_18a="1"), "choose the county"), (dict(line_15="1"), "65 or older"), (dict(federal_agi="5"), "at least"),
                    (dict(line_15="1", line_4="16001"), "16,000"), (dict(line_18a="1", line_4="24001"), "24,000"), (dict(line_g="1", line_4="30161"), "30,160"),
                    (dict(line_g="1", statements_a_to_d_true=False), "statements A to D"), (dict(spouse_is_65=True), "2f"), (dict(line_2h="1"), "2h"),
                    (dict(county="Taos"), "Los Alamos"), (dict(filing_status="x"), "status"))

    def test_day_care(self):
        # 200 days x 8 (10 paid) x 40% = 640, limited to 480; 100 x 5 x 40% = 200.
        r = keys(compute_child_day_care, line_c1="200", line_d1="10", line_c2="100", line_d2="5")
        self.assertEqual((r["e1"], r["g1"], r["g2"], r["g8"]), (1600, 480, 200, 680))

    def test_pit_b_and_return(self):
        # Factors 25%, 50%, 30% average 35%: 20,000 x 35% = 7,000. New Mexico 27,000 of 60,000 = 45%.
        r = keys(compute_pit_b, filing_status="1", line_1a="40000", line_1b="20000", line_8a="20000", line_w1a="1000", line_w1b="250", line_w2a="1000",
                 line_w2b="500", line_w3a="1000", line_w3b="300", line_t17="45000", line_t19="100")
        self.assertEqual((r["w1c"], r["w4"], r["w4a"], r["w5"], r["8b"], r["9b"], r["12"]), (25, 105, 3, 35, 7000, 27000, 45))
        self.assertEqual(r["14"], (r["13"] * Decimal("0.45")).quantize(Decimal(1), rounding="ROUND_HALF_UP"))
        self.assertEqual(keys(compute_pit_b, filing_status="1", line_1a="10", line_1b="20")["12"], 100)
        self.assertEqual(keys(compute_pit_b, filing_status="1", line_1a="10", line_5b="-20")["12"], 0)
        self.refuse(compute_pit_b, dict(filing_status="1"), (dict(line_w1a="1", line_w1b="2"), "everywhere"), (dict(filing_status="9"), "status"))
        kw = dict(filing_status="1", exemptions=1, qualified_dependents=0, federal_agi="60000", federal_deduction="15000", part_year_or_nonresident=True, reviewed=True)
        p = compute_pit1(**kw, pit_b_tax="800", lump_sum_tax="50", lump_sum_tax_in_pit_b=True, federal_earned_income_credit="1000", withholding="600")
        self.assertEqual((p["18"], p["22"], p["23"], p["25"], p["27"], p["32"], p["39"]), (800, 800, 800, 250, 600, 850, 50))
        for extra, words in ((dict(), "PIT-B line 14"), (dict(pit_b_tax="1", federal_earned_income_credit="1", working_families_credit="1"), "not both"),
                             (dict(part_year_or_nonresident=False, lump_sum_tax_in_pit_b=True), "only when")):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                compute_pit1(**{**kw, **extra})

    def test_credits(self):
        r = keys(compute_pit_cr, line_1c="100", line_2c="50", line_2d="20", line_t="200", line_o="50")
        self.assertEqual((r["a"], r["b"]), (150, 20))
        self.refuse(compute_pit_cr, dict(line_1c="151", line_t="200", line_o="50"), (dict(), "cannot be more"))
        # 1,500 / 50,000 = 0.0300 x 20,000 = 600; 900 / 20,000 = 0.0450 = 900: the lesser is 600.
        r = keys(compute_other_state_credit, line_1a="1500", line_1b="900", line_2a="50000", line_2b="20000", line_4="20000")
        self.assertEqual((r["5a"], r["5b"], r["6"]), (600, 900, 600))


if __name__ == "__main__":
    unittest.main()
