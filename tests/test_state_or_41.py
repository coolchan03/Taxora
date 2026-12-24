"""Hand-checked tests for Oregon 2025 Form OR-41 (taxora/state_or_41.py).

Sources (data/or-2025-sources-sha256.json): form-or-41_101-041_2025.pdf (lines 1-27, Schedules 1-2, rate schedule)
and form-or-41-instr_101-041-1_2025.pdf (line 3 rounding, the federal tax subtraction table and nonresident formula).
"""
import unittest

from taxora import release_scope
from taxora.state_or_41 import compute_or41, federal_tax_cap, tax


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class OR41Tests(unittest.TestCase):
    def test_rate_schedule_and_cap(self):
        # Breakpoints match the printed bases: 4,400 -> 209; 11,100 -> 661.25 -> 661; 125,000 -> 10,627.
        self.assertEqual((tax(4400), tax(11100), tax(125000), tax(200000), tax(-1)), (209, 661, 10627, 18052, 0))
        self.assertEqual([federal_tax_cap(x) for x in (124999, 125000, 144999, 145000)], [8500, 6800, 1700, 0])

    def test_resident_with_distribution(self):
        # Federal tax 3,000 + U.S. interest 1,000 = 4,000 subtractions; 500 other-state interest added:
        # a 3,500 subtraction. Line 3 = 20,000 / 40,000 = 50.0000%; 5a = 5b = 1,750; line 7 = 20,000 - 1,750 =
        # 18,250; tax 661 + 8.75% x 7,150 = 1,286.63 -> 1,287; 500 withheld -> 787 due.
        r = compute_or41(schedule1={"A1": "40000", "B2": "20000"}, federal_tax="3000",
                         schedule2={"9": "1000", "14": "500"}, distribution={"2": "20000"}, payments={"16": "500"},
                         reviewed=True)
        self.assertEqual((r["5"], r["5_kind"], str(r["3"]), r["5a"], r["5b"], r["6"], r["7"], r["8"], r["26"]),
                         (3500, "subtracted", "50.0000", 1750, 1750, 18250, 18250, 1287, 787))
        # The federal tax subtraction is limited to 8,500 below 125,000 of federal taxable income.
        self.assertEqual(compute_or41(schedule1={"B2": "20000"}, federal_tax="9000", reviewed=True)["S2_8"], 8500)

    def test_nonresident_apportionment(self):
        # Federal taxable income 127,000 -> limit 6,800; x 50,000 / 127,000 = 2,677.17 -> 2,677.
        # Line 7 = 50,000 - 2,677 = 47,323; tax 661 + 8.75% x 36,223 = 3,830.51 -> 3,831.
        r = compute_or41(residency="nonresident", schedule1={"B2": "50000"}, all_source_line7="127000",
                         federal_taxable_income="127000", federal_tax="30000", reviewed=True)
        self.assertEqual((r["S2_8"], r["7"], r["8"]), (2677, 47323, 3831))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(residency="part-year"), dict(residency="nonresident"),
                   dict(distribution={"2": "50000"}), dict(all_source_line7="1")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_or41(**dict(dict(schedule1={"A1": "40000", "B2": "20000"}, reviewed=True), **kw))
