"""Hand-checked tests for Colorado DR 0104CN (2025), taxora/state_co_dr0104cn.py, from the pinned form."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class DR0104CN(unittest.TestCase):
    def test_tables(self):
        from taxora.state_co_dr0104cn import compute_dr0104cn as f
        # Single, AGI 15,001: second row of each family table; regular credit $1,200 (26,000 or less).
        r = f(federal_agi="15001", children_born_2020_or_later=1, children_born_2009_to_2019=1, reviewed=True)
        self.assertEqual((r["3"], r["6"], r["9"], r["11"]), (D("1200"), D("3048"), D("2286"), D("6534")))
        # Joint, AGI 40,000: regular $600, family 2,598 and 2 x 1,949: 600 + 2,598 + 3,898 = 7,096.
        r = f(federal_agi="40000", joint=True, children_born_2020_or_later=1, children_born_2009_to_2019=2, reviewed=True)
        self.assertEqual(r["11"], D("7096"))
        # Single, AGI 80,000: Section B skipped (over 77,000); family tables $348 and $261.
        r = f(federal_agi="80000", children_born_2020_or_later=1, children_born_2009_to_2019=1, reviewed=True)
        self.assertEqual((r["4"], r["7"], r["10"], r["11"]), (D("0"), D("348"), D("261"), D("609")))
        self.assertEqual(f(federal_agi="85001", children_born_2020_or_later=1, reviewed=True)["11"], D("0"))
        self.assertEqual(f(federal_agi="20000", children_born_2020_or_later=1, nonresident=True, reviewed=True)["11"], D("0"))
        # Part-year 62.5%: 6,534 x 0.625 = 4,083.75 -> 4,084.
        r = f(federal_agi="15001", children_born_2020_or_later=1, children_born_2009_to_2019=1,
              part_year_percentage="62.5", reviewed=True)
        self.assertEqual((r["12"], r["13"]), (D("62.5000"), D("4084")))

    def test_dr0104cr_line_1(self):
        from taxora.state_co_schedules import compute_dr0104cr
        r = compute_dr0104cr(dr0104cn={"federal_agi": "80000", "children_born_2020_or_later": 1,
                                       "children_born_2009_to_2019": 1}, reviewed=True)
        self.assertEqual((r["1"], r["26"]), (D("609"), D("609")))
        with self.assertRaisesRegex(ValueError, "comes from Form DR 0104CN"):
            compute_dr0104cr(line_1_child_tax_credit_dr0104cn="5", dr0104cn={"federal_agi": "1"}, reviewed=True)


if __name__ == "__main__":
    unittest.main()
