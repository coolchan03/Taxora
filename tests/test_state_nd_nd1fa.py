"""Hand-checked tests for North Dakota Schedule ND-1FA (2025), taxora/state_nd_nd1fa.py, from the pinned schedule."""
import unittest
from decimal import Decimal as D

from taxora import release_scope

BASE = dict(base_taxable_income={2022: "30000", 2023: "40000", 2024: "50000"},
            base_tax={2022: "330", 2023: "0", 2024: "56"})


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ND1FA(unittest.TestCase):
    def test_rate_schedules(self):
        from taxora.state_nd_nd1fa import base_year_tax
        # 2022 single 50,000: 459.53 + 2.04% x 8,225 = 627.32; 2023 single 60,000: 1.95% x 15,275 = 297.86;
        # 2024 joint 300,000: 4,118.40 + 2.5% x 10,025 = 4,369.03.
        self.assertEqual([base_year_tax(2022, "single", 50000), base_year_tax(2023, "single", 60000),
                          base_year_tax(2024, "mfj", 300000), base_year_tax(2023, "single", -5000)],
                         [D("627"), D("298"), D("4369"), D("0")])

    def test_schedule(self):
        from taxora.state_nd_nd1fa import compute_nd1fa
        # Line 1 150,000, line 2 90,000: line 3 60,000, 2025 table (60,025 - 48,475) x 1.95% = 225.
        # Line 6 30,000: 2022 tax on 60,000 = 831; 2023 on 70,000 = 493; 2024 on 80,000 = 641.
        # 17 = 2,190; 22 = 386; 23 = 1,804.
        r = compute_nd1fa(filing_status="single", nd1_line18="150000", elected_farm_income="90000", reviewed=True, **BASE)
        self.assertEqual((r["4"], r["8"], r["12"], r["16"], r["17"], r["22"], r["23"]),
                         (D("225"), D("831"), D("493"), D("641"), D("2190"), D("386"), D("1804")))
        # A negative base year: 2023 at -40,000 + 30,000 = -10,000 gives no tax (line 11 stays negative).
        r = compute_nd1fa(filing_status="single", nd1_line18="150000", elected_farm_income="90000", reviewed=True,
                          base_taxable_income={2022: "30000", 2023: "-40000", 2024: "50000"}, base_tax=BASE["base_tax"])
        self.assertEqual((r["11"], r["12"]), (D("-10000"), D("0")))

    def test_nd1_line_20(self):
        from taxora.state_nd_nd1 import compute_nd1
        base = dict(filing_status="single", federal_agi="150000", federal_taxable_income="150000", reviewed=True)
        r = compute_nd1(**base, nd1fa=dict(elected_farm_income="90000", **BASE))
        self.assertEqual((r["18"], r["20"], r["schedule_nd1fa"]["23"]), (D("150000"), D("1804"), D("1804")))


if __name__ == "__main__":
    unittest.main()
