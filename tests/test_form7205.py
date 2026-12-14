"""Form 7205 rough draft tests (synthetic amounts; sources in references/federal/irs/2025)."""
import unittest
from decimal import Decimal, getcontext

from taxora.form7205 import building_deduction, potential_per_sqft


class WorksheetTests(unittest.TestCase):
    def test_full_amount_at_54_percent_is_capped_at_5_81(self):
        ws = potential_per_sqft(energy_savings_pct="54", box_1d_checked=True)
        self.assertEqual(ws["2b"], Decimal("0.29"))
        self.assertEqual(ws["3"], Decimal("1.16"))
        self.assertEqual(ws["4c"], Decimal("6.38"))
        self.assertEqual(ws["5"], Decimal("5.81"))

    def test_partial_amount_uses_line3(self):
        ws = potential_per_sqft(energy_savings_pct="30", box_1d_checked=False)
        self.assertEqual(ws["3"], Decimal("0.68"))
        self.assertEqual(ws["5"], Decimal("0.68"))
        self.assertIsNone(ws["4c"])

    def test_below_25_percent_refused(self):
        with self.assertRaises(ValueError):
            potential_per_sqft(energy_savings_pct="20", box_1d_checked=True)

    def test_percentage_above_100_and_non_boolean_selection_refused(self):
        with self.assertRaisesRegex(ValueError, "25 through 100"):
            potential_per_sqft(energy_savings_pct="100.01", box_1d_checked=True)
        with self.assertRaisesRegex(ValueError, "explicit boolean"):
            potential_per_sqft(energy_savings_pct="54", box_1d_checked="yes")

    def test_percentage_rounding_is_independent_of_process_decimal_context(self):
        original = getcontext().prec
        try:
            getcontext().prec = 6
            result = potential_per_sqft(energy_savings_pct="54.55", box_1d_checked=False)
        finally:
            getcontext().prec = original
        self.assertEqual(result["2b"], Decimal("0.30"))
        self.assertEqual(result["5"], Decimal("1.16"))


class BuildingDeductionTests(unittest.TestCase):
    def test_full_amount_no_prior_claims(self):
        # column 1(f) = 5.81; 1(h) = 58100; 2(b) = 5.81 >= 5.81 so 2(d) = 58100; line 3 = 58100.
        r = building_deduction(energy_savings_pct="54", box_1d_checked=True,
                               building_sqft="10000", eep_cost="100000")
        self.assertEqual(r["line3"], Decimal("58100.00"))

    def test_prior_claims_reduce_the_allowance(self):
        # prior 40000 / 10000 sq ft = 4.00 per sq ft; 2(b) = 1.81; 2(f) = 18100; line 3 = 18100.
        r = building_deduction(energy_savings_pct="54", box_1d_checked=True,
                               building_sqft="10000", prior_claimed_total="40000", eep_cost="100000")
        self.assertEqual(r["2a"], Decimal("4"))
        self.assertEqual(r["2b"], Decimal("1.81"))
        self.assertEqual(r["line3"], Decimal("18100.00"))

    def test_partial_amount_building(self):
        # box 1(d) not checked: 1(f) = 0.68; 2(b) = 1.16; 2(d) = 6800; line 3 = 6800.
        r = building_deduction(energy_savings_pct="30", box_1d_checked=False,
                               building_sqft="10000", eep_cost="100000")
        self.assertEqual(r["line3"], Decimal("6800.00"))

    def test_cost_limits_the_deduction(self):
        r = building_deduction(energy_savings_pct="54", box_1d_checked=True,
                               building_sqft="10000", eep_cost="30000")
        self.assertEqual(r["line3"], Decimal("30000.00"))

    def test_owner_share_applies_to_column_2i(self):
        r = building_deduction(energy_savings_pct="54", box_1d_checked=True,
                               building_sqft="10000", eep_cost="100000", owner_share_pct="50")
        self.assertEqual(r["line3"], Decimal("29050.00"))

    def test_designer_takes_lesser_of_2i_and_2j(self):
        # 2(i) = 58100 (full amount, owner share not applied for designers); 2(j) allocated 40000 -> 2(k) = 40000.
        r = building_deduction(energy_savings_pct="54", box_1d_checked=True, building_sqft="10000",
                               eep_cost="100000", designer=True, designer_allocated_amount="40000")
        self.assertEqual(r["2k"], Decimal("40000.00"))
        self.assertEqual(r["line3"], Decimal("40000.00"))

    def test_designer_requires_allocated_amount(self):
        with self.assertRaises(ValueError):
            building_deduction(energy_savings_pct="54", box_1d_checked=True, building_sqft="10000",
                               eep_cost="100000", designer=True)

    def test_building_inputs_enforce_whole_square_feet_nonnegative_prior_and_cost(self):
        common = dict(energy_savings_pct="54", box_1d_checked=True,
                      building_sqft="10000", eep_cost="100000")
        for change in (dict(building_sqft="10000.50"), dict(prior_claimed_total="-1"),
                       dict(eep_cost="-1")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                building_deduction(**(common | change))

    def test_owner_share_is_bounded_and_designer_flag_is_boolean(self):
        common = dict(energy_savings_pct="54", box_1d_checked=True,
                      building_sqft="10000", eep_cost="100000")
        for share in ("-0.01", "100.01"):
            with self.subTest(share=share), self.assertRaisesRegex(ValueError, "share percentage"):
                building_deduction(**common, owner_share_pct=share)
        with self.assertRaisesRegex(ValueError, "explicit boolean"):
            building_deduction(**common, designer=1)

    def test_designer_allocation_is_nonnegative_and_not_allowed_for_owner_path(self):
        common = dict(energy_savings_pct="54", box_1d_checked=True,
                      building_sqft="10000", eep_cost="100000")
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            building_deduction(**common, designer=True, designer_allocated_amount="-1")
        with self.assertRaisesRegex(ValueError, "must be omitted"):
            building_deduction(**common, designer_allocated_amount="100")

    def test_blank_input_refused_not_zeroed(self):
        with self.assertRaises(ValueError):
            building_deduction(energy_savings_pct="54", box_1d_checked=True, building_sqft=None,
                               eep_cost="1")


if __name__ == "__main__":
    unittest.main()
