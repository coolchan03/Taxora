"""Form 7205 for tax years beginning in 2024 (taxora/form7205.py, tax_year=2024).

Source: Instructions for Form 7205 (Rev. December 2024), Worksheet for Form 7205, Line 1, Column (f),
"for tax years beginning on or after January 1, 2024": add 0.57 (cap $1.13); multiply by 11, add 2.83
(cap $5.65). Figures are synthetic and hand-checked.
"""
import unittest
from decimal import Decimal as D

from taxora.form1065_chain import compute as compute_1065
from taxora.form7205 import building_deduction, potential_per_sqft
from tests.test_year_2024_business import BASE_1065


class Form7205Of2024(unittest.TestCase):
    def test_worksheet_amounts(self):
        # 30%: 2b 0.05; 2d 0.10 + 0.57 = 0.67; 4b 0.05 x 11 = 0.55; 4c 0.55 + 2.83 = 3.38.
        self.assertEqual(potential_per_sqft(energy_savings_pct="30", box_1d_checked=False, tax_year=2024)["5"], D("0.67"))
        self.assertEqual(potential_per_sqft(energy_savings_pct="30", box_1d_checked=True, tax_year=2024)["5"], D("3.38"))
        # 54%: 2d 0.58 + 0.57 = 1.15, capped at 1.13; 4c 0.29 x 11 + 2.83 = 6.02, capped at 5.65.
        self.assertEqual(potential_per_sqft(energy_savings_pct="54", box_1d_checked=False, tax_year=2024)["5"], D("1.13"))
        self.assertEqual(potential_per_sqft(energy_savings_pct="54", box_1d_checked=True, tax_year=2024)["5"], D("5.65"))
        # 2025 is unchanged: 0.29 x 12 + 2.90 = 6.38, capped at 5.81.
        self.assertEqual(potential_per_sqft(energy_savings_pct="54", box_1d_checked=True)["5"], D("5.81"))
        with self.assertRaises(ValueError):
            potential_per_sqft(energy_savings_pct="54", box_1d_checked=True, tax_year=2023)

    def test_building_and_form_1065_line_20(self):
        building = dict(energy_savings_pct="30", box_1d_checked=True, building_sqft="10000", eep_cost="100000")
        self.assertEqual(building_deduction(**building, tax_year=2024)["line3"], D("33800.00"))
        # 2024 Form 1065 line 20; line 22 = 93,000 + 33,800 = 126,800 and line 23 = 202,000 - 33,800 = 168,200.
        r = compute_1065(tax_year=2024, **dict(BASE_1065, energy_efficient_20="33800.00", form7205_buildings=[building]))
        self.assertEqual((r["20"], r["22"], r["23"]), (D("33800.00"), D("126800.00"), D("168200.00")))


if __name__ == "__main__":
    unittest.main()
