import unittest
from decimal import Decimal as D

from taxora.state_ga_other_state_credit import full_year_credit, part_year_credit


class GaOtherStateCreditTests(unittest.TestCase):
    def test_full_year_worksheet(self):
        # Other-state AGI 30,000 / Georgia AGI 100,000 = 30%; deductions 12,000 + dependent credit 4,000 = 16,000 x 30% = 4,800;
        # 30,000 - 4,800 = 25,200 x 5.19% = 1,307.88 -> 1,308; other-state tax 2,000 -> credit 1,308.
        r = full_year_credit(other_state_income="30000", georgia_agi="100000", georgia_deductions="12000",
                             georgia_dependent_credit="4000", other_state_tax="2000", reviewed=True)
        self.assertEqual(r["ratio"], D("0.3"))
        self.assertEqual(r["line6"], D("16000.00"))
        self.assertEqual(r["line7"], D("4800.000"))
        self.assertEqual(r["line8"], D("25200.00"))
        self.assertEqual(r["line9"], D(1308))
        self.assertEqual((r["line10"], r["line11"], r["form500_line18"]), (D("2000.00"), D("1308"), D("1308")))
        # 30,000 x 5.19% = 1,557; other-state tax 1,000 is smaller -> credit 1,000.
        r2 = full_year_credit(other_state_income="30000", georgia_agi="30000", georgia_deductions="0",
                              georgia_dependent_credit="0", other_state_tax="1000", reviewed=True)
        self.assertEqual((r2["line9"], r2["line11"]), (D(1557), D("1000.00")))

    def test_part_year_worksheet(self):
        # 20,000 / 80,000 = 25%; Schedule 3 line 13 deductions 16,000 x 25% = 4,000; 20,000 - 4,000 = 16,000 x 5.19% = 830.40 -> 830.
        r = part_year_credit(other_state_income_resident="20000", georgia_agi="80000", schedule3_ratio_deduction="16000",
                             other_state_tax="900", reviewed=True)
        self.assertEqual(r["ratio"], D("0.25"))
        self.assertEqual((r["line5"], r["line6"], r["line7"], r["line8"], r["line9"]),
                         (D("4000.0000"), D("16000.0000"), D(830), D("900.00"), D(830)))
        r2 = part_year_credit(other_state_income_resident="20000", georgia_agi="80000", schedule3_ratio_deduction="0",
                              other_state_tax="500", reviewed=True)
        self.assertEqual(r2["line9"], D("500.00"))

    def test_refusals(self):
        base = dict(other_state_income="30000", georgia_agi="100000", georgia_deductions="12000",
                    georgia_dependent_credit="4000", other_state_tax="2000", reviewed=True)
        for kw in (dict(reviewed=False), dict(other_state_income="-1"), dict(georgia_agi="0"),
                   dict(other_state_income="100001"), dict(other_state_tax="-5"), dict(georgia_deductions="abc")):
            with self.assertRaises(ValueError, msg=str(kw)):
                full_year_credit(**{**base, **kw})
        pbase = dict(other_state_income_resident="20000", georgia_agi="80000", schedule3_ratio_deduction="16000",
                     other_state_tax="900", reviewed=True)
        for kw in (dict(reviewed=False), dict(georgia_agi="0"), dict(other_state_income_resident="90000"),
                   dict(schedule3_ratio_deduction="-1"), dict(other_state_tax="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                part_year_credit(**{**pbase, **kw})
        # line 5 above line 1: ratio 0.25, deduction 100,000 -> 25,000 > 20,000
        with self.assertRaises(ValueError):
            part_year_credit(**{**pbase, "schedule3_ratio_deduction": "100000"})


if __name__ == "__main__":
    unittest.main()
