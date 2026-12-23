import unittest
from decimal import Decimal as D

from taxora import release_scope, state_in_schedules as s


def ints(lines, *names):
    return [int(lines[n]) for n in names]


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class InScheduleTests(unittest.TestCase):
    def test_deductions_are_limited(self):
        r = s.compute_schedule_2(filing_status="mfs", line_1_rent_paid="9000", line_2_homeowner_property_tax_paid="900",
                                 line_8_private_school_homeschool="2000", line_11c_other_deduction="10", reviewed=True)
        self.assertEqual(ints(r, "rent", "1", "2", "12"), [9000, 1500, 900, 4410])
        self.assertEqual(ints(s.compute_schedule_c(filing_status="single", line_1_rent_paid="9000", line_2_homeowner_property_tax_paid="9000",
                                                   reviewed=True), "12"), [5500])
        with self.assertRaisesRegex(ValueError, "1,000"):
            s.compute_schedule_2(filing_status="single", line_8_private_school_homeschool="1500", reviewed=True)

    def test_schedule_3_and_d(self):
        r = s.compute_schedule_3(filing_status="mfj", it40_line_1="30000", dependents=2, qualifying_children_count=1, age_65_or_blind_boxes=1,
                                 age_65_boxes=1, adopted_children_count=1, reviewed=True)
        self.assertEqual(ints(r, "1", "2", "3", "4", "5", "6", "7"), [2000, 2000, 1500, 1000, 500, 3000, 10000])
        d = s.compute_schedule_d(filing_status="single", schedule_a_line_36a="50000", schedule_a_line_21d=D(".450"), reviewed=True)
        self.assertEqual(ints(d, "7", "9"), [1000, 450])  # booklet page 31

    def test_simple_totals(self):
        self.assertEqual(s.compute_schedule_1(line_1_tax_addback="100", line_4_bonus_depreciation="-40", line_6o_other_addback="5", reviewed=True)["7"], 65)
        self.assertEqual(s.compute_schedule_b(line_5a_other_addback="7", reviewed=True)["6"], 7)
        self.assertEqual(s.compute_schedule_4(line_1_sales_or_use_tax="7", line_3_recapture_of_offset_credits="3", reviewed=True)["4"], 10)
        self.assertEqual(s.compute_schedule_e(line_4_team_member_county_tax="9", reviewed=True)["5"], 9)
        self.assertEqual(s.compute_schedule_5(line_1_state_tax_withheld="900", line_11_adoption_credit="100", reviewed=True)["13"], 1000)
        f = s.compute_schedule_f(line_1_state_tax_withheld="900", line_6a_earned_income_credit_before_proration="400", schedule_a_line_21d="0.5",
                                 reviewed=True)
        self.assertEqual(ints(f, "a", "6", "13"), [400, 200, 1100])

    def test_offset_credit_limits(self):
        ok = dict(line_1_local_taxes_paid_outside_indiana="100", line_4_college_credit="200", line_5_taxes_paid_to_other_states="160", reviewed=True)
        self.assertEqual(s.compute_schedule_g(it40pnr_line_8_state_tax="360", it40pnr_line_9_county_tax="250", **ok)["8"], 460)  # booklet: Tanya
        for state, county in (("359", "250"), ("360", "99")):
            with self.assertRaisesRegex(ValueError, "cannot be more"):
                s.compute_schedule_6(it40_line_8_state_tax=state, it40_line_9_county_tax=county, **ok)

    def test_schedule_a_proration(self):
        r = s.compute_schedule_a(line_1a_wages_federal="8000", line_1b_wages_indiana="3100", line_31a_ira_deduction_federal="500", reviewed=True)
        self.assertEqual((r["21d"], *ints(r, "36a", "36b")), (D(".388"), 7500, 3100))  # booklet: .3875 rounds to .388
        r = s.compute_schedule_a(line_1a_wages_federal="50000", line_2a_spouse_wages_federal="10000", line_2b_spouse_wages_indiana="10000",
                                 nonresident_military_income="50000", reviewed=True)
        self.assertEqual((r["21c"], r["21d"]), (D(10000), D(1)))
        loss = s.compute_schedule_a(line_7a_schedule_c_federal="-10", line_1b_wages_indiana="5", reviewed=True)
        self.assertEqual(loss["21d"], D(1))
        self.assertEqual(s.compute_schedule_a(line_7b_schedule_c_indiana="-10", line_1a_wages_federal="5", reviewed=True)["21d"], D(0))
        with self.assertRaisesRegex(ValueError, "military"):
            s.compute_schedule_a(line_1a_wages_federal="10", nonresident_military_income="11", reviewed=True)

    def test_county_tax(self):
        r = s.compute_ct40pnr(line_1a_your_income_as_county_resident="47000", county_you_lived=10, line_21b_spouse_work_income_in_indiana="23000",
                              line_22b_spouse_deductions="700", line_24b_spouse_exemptions="1000", county_spouse_worked=49, reviewed=True)
        # 47,000 x .02 = 940; 21,300 x .0202 = 430.26
        self.assertEqual(ints(r, "3a", "7", "25b", "27b", "28", "county tax"), [940, 940, 21300, 430, 430, 1370])
        self.assertEqual(s.compute_ct40(line_1a_your_line_7_income="10000", county=49, line_1b_spouse_line_7_income="-5", spouse_county=1, reviewed=True)["7"], 202)
        for kw in (dict(line_1a_your_income_as_county_resident="5"), dict(county_you_lived=5, county_you_worked=5), dict(county_you_lived=93),
                   dict(county_you_lived=62)):
            with self.assertRaises(ValueError, msg=str(kw)):
                s.compute_ct40pnr(reviewed=True, **kw)

    def test_credits(self):
        self.assertEqual(s.compute_in_eic(line_1_federal_earned_income_credit="4328", reviewed=True)["a-3"], 433)
        for agi in ("68650", "68675"):
            with self.assertRaises(ValueError):
                s.compute_in_eic(line_1_federal_earned_income_credit="1", line_3_indiana_agi=agi, reviewed=True)
        c = s.compute_cc40(filing_status="mfj", line_1_contributions_to_indiana_colleges="1000", line_5_state_income_tax="150", reviewed=True)
        self.assertEqual(ints(c, "2 b", "4 b", "6 b"), [500, 200, 150])
        self.assertEqual([int(s.elderly_credit(D(n), both)) for n, both in ((999, 1), (1000, 1), (3000, 1), (999, 0), (2999, 0), (9999, 0), (10000, 0))],
                         [140, 90, 80, 100, 50, 40, 0])
        self.assertEqual(s.compute_sc40(line_4_pensions="2000", both_65_and_joint=True, reviewed=True)["f"], 90)
        with self.assertRaises(ValueError):
            s.compute_sc40(line_4_pensions="10000", reviewed=True)
        lake = lambda status, agi: int(s.compute_lake_county_credit(filing_status=status, line_1_line_7_adjusted_gross_income=agi,
                                                                    line_2_property_tax_paid="1000", reviewed=True)["credit"])
        self.assertEqual([lake("single", "17999"), lake("single", "18200"), lake("single", "18600"), lake("mfs", "8999"), lake("mfs", "9100")],
                         [300, 200, 0, 150, 100])
        with self.assertRaises(ValueError):
            s.compute_lake_county_credit(filing_status="single", homeowner_deduction_claimed=True, reviewed=True)

    def test_it40pnr(self):
        r = s.compute_it40pnr(line_1_schedule_a_line_36b="50000", line_4_schedule_c_deductions="3000", line_6_schedule_d_exemptions="450",
                              line_9_county_tax="700", line_12_schedule_f_credits="2500", line_19a_applied_to_2026_estimated_tax="50",
                              line_20_underpayment_penalty="400", reviewed=True)
        # 46,550 x 3% = 1,396.50 -> 1,397; 2,097; over 403; 403 - 50 - 400 = -47 owed
        self.assertEqual(ints(r, "7", "8", "11", "18", "21", "23", "26"), [46550, 1397, 2097, 403, 0, 47, 47])
        with self.assertRaises(ValueError):
            s.compute_it40pnr(line_17_donations="1", reviewed=True)
        with self.assertRaises(ValueError):
            s.compute_it40pnr(line_19b_applied_to_2026_estimated_tax="1", reviewed=True)


if __name__ == "__main__":
    unittest.main()
