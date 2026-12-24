import unittest
from decimal import Decimal as D

from taxora import release_scope, state_az_140py as s


def ints(lines, *names):
    return [int(lines[n]) for n in names]


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class AzPartYearTests(unittest.TestCase):
    def test_ratio_rules(self):
        cases = ((25650, 92100, ".279"), (10000, 9000, "1"), (5, 0, "1"), (5, -5, "1"), (-5, 5, "0"), (0, 0, "1"), (0, -5, "0"), (-3, -6, ".5"), (-9, -6, "1"))
        for az, fed, want in cases:
            self.assertEqual(s.income_ratio(D(az), D(fed)), D(want), (az, fed))  # 140PY booklet, line 27

    def test_part_year(self):
        r = s.compute_140py(filing_status="mfj", line_15a_wages_federal="80000", line_15b_wages_arizona="40000", line_20a_schedule_d_federal="20000",
                            line_20b_schedule_d_arizona="10000", line_35_long_term_gain_or_loss="10000", line_36_long_term_gain_acquired_after_2011="8000",
                            age_65_boxes=1, under_17_dependents=2, line_1c_gifts_by_cash_or_check="1000", line_5c_gifts_claimed_as_an_arizona_credit="400",
                            line_63_withholding="500", line_73_voluntary_gift="20", reviewed=True)
        # ratio 50,000 / 100,000 = .500; 39 = 50,000 - 2,000; 51 = 2,100 x .5; 52 = 46,950; 54 = 600 x .34 = 204
        # 55 = 46,950 - 31,500 - 204 = 15,246; tax 381; credit 200 x .5 = 100; 281; over 219; less gift 20
        self.assertEqual(ints(r, "39", "51", "52", "53", "54", "55", "56", "59", "62", "70", "88", "89"),
                         [48000, 1050, 46950, 31500, 204, 15246, 381, 100, 281, 219, 199, 0])

    def test_part_year_low_income_credits(self):
        r = s.compute_140py(filing_status="single", line_15a_wages_federal="12000", line_15b_wages_arizona="9000", excise_credit_eligible=True, reviewed=True)
        self.assertEqual(ints(r, "60", "62", "66", "88"), [40, 0, 25, 25])
        military = s.compute_140py(filing_status="single", line_15a_wages_federal="80000", line_15b_wages_arizona="40000", under_17_dependents=1,
                                   active_duty_military_part_year=True, reviewed=True)
        self.assertEqual(military["59"], 100)

    def test_nonresident(self):
        r = s.compute_140nr(filing_status="single", line_15a_wages_federal="100000", line_15b_wages_arizona="25000", blind_boxes=1, under_17_dependents=1,
                            line_1c_gifts_by_cash_or_check="1000", line_62_withholding="100", line_83_estimated_payment_penalty="5", reviewed=True)
        # ratio .250; 51 = 375; 52 = 24,625; 53 = 3,937.50 -> 3,938; 9C = 340 x .25 = 85; 55 = 20,602; tax 515; credit 25; 490; due 390 + 5
        self.assertEqual(ints(r, "51", "53", "9c", "55", "56", "59", "61", "67", "87"), [375, 3938, 85, 20602, 515, 25, 490, 390, 395])

    def test_dependent_credit_phase_out(self):
        self.assertEqual(s.prorated_dependent_credit(filing_status="single", federal_agi=D(201500), ratio=D(".5"), under_17=2), D(90))  # .90, booklet
        self.assertEqual(s.prorated_dependent_credit(filing_status="mfj", federal_agi=D(419001), ratio=D(1), under_17=2), D(0))

    def test_schedule_a(self):
        r = s.compute_schedule_a(line_1_medical_expenses="9000", line_2_medical_allowed_federally="1500", line_6_gifts_claimed_as_an_arizona_credit="400",
                                 line_11_federal_itemized_deductions="30000", line_21a_state_income_taxes_before_the_limit="45000",
                                 line_22a_part_claimed_as_an_arizona_credit="6000", line_26a_state_income_taxes_claimed_federally="40000", reviewed=True)
        # worksheet 45,000 - 6,000 = 39,000; 40,000 - 39,000 = 1,000; 30,000 + 7,500 - 1,400
        self.assertEqual(ints(r, "3", "7", "9", "10", "15"), [7500, 1000, 7500, 1400, 36100])

    def test_refusals(self):
        for f, kw in ((s.compute_140py, dict(filing_status="x")), (s.compute_140py, dict(filing_status="single", age_65_boxes=2)),
                      (s.compute_140py, dict(filing_status="single", line_34_short_term_gain_or_loss="5")),
                      (s.compute_140py, dict(filing_status="single", line_71_applied_to_2026_estimated_tax="5")),
                      (s.compute_140py, dict(filing_status="single", excise_dependents=1)),
                      (s.compute_140nr, dict(filing_status="single", line_37_long_term_gain_acquired_after_2011="5")),
                      (s.compute_140nr, dict(filing_status="single", itemized_deduction_schedule_a_nr="5", line_1c_gifts_by_cash_or_check="5")),
                      (s.compute_140nr, dict(filing_status="single", itemized_deduction_schedule_a_nr="-5")),
                      (s.compute_schedule_a, dict(line_22a_part_claimed_as_an_arizona_credit="5"))):
            with self.assertRaises(ValueError, msg=str(kw)):
                f(reviewed=True, **kw)


if __name__ == "__main__":
    unittest.main()
