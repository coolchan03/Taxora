"""Hand-checked tests for Colorado DR 0347 (2025), taxora/state_co_dr0347.py, from the pinned form."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class DR0347(unittest.TestCase):
    def test_parts_3_4_5(self):
        from taxora.state_co_dr0347 import compute_dr0347 as f
        # Part III: AGI 45,000, federal tax 2,000, Form 2441 line 11 600: 50% = 300.
        r = f(federal_agi="45000", children=[{"year_of_birth": 2020, "expenses": "4000"}], earned_income="45000",
              federal_1040_line18="2000", federal_2441_line11="600", reviewed=True)
        self.assertEqual((r["3"], r["9"], r["credit"]), (D("4000"), D("300"), D("300")))
        # Part IV: AGI 20,000, no federal tax; two children under 13 and one born 2010 (left out).
        # 2e = 3,000 + 2,500 = 5,500, earned 18,000: 25% = 1,375, Table A $1,000.
        kids = [{"year_of_birth": 2018, "expenses": "3000"}, {"year_of_birth": 2014, "expenses": "2500"},
                {"year_of_birth": 2010, "expenses": "4000"}]
        r = f(federal_agi="20000", children=kids, earned_income="18000", reviewed=True)
        self.assertEqual((r["2e"], r["11"], r["12"]), (D("5500"), D("1375"), D("1000")))
        # Joint, spouse earned 1,200: line 3 = 1,200; 300 < $500 for one child.
        r = f(federal_agi="20000", joint=True, children=kids[:1], earned_income="18000", spouse_earned_income="1200",
              reviewed=True)
        self.assertEqual((r["3"], r["12"]), (D("1200"), D("300")))
        # Over $60,000, or separate: none. Part-year 40%: 300 x 0.4 = 120.
        self.assertEqual(f(federal_agi="60001", children=kids[:1], earned_income="60001", federal_1040_line18="1",
                           federal_2441_line11="600", reviewed=True)["credit"], D("0"))
        r = f(federal_agi="45000", children=kids[:1], earned_income="45000", federal_1040_line18="2000",
              federal_2441_line11="600", part_year_percentage="40", reviewed=True)
        self.assertEqual(r["14"], D("120"))

    def test_dr0104cr_line_2(self):
        from taxora.state_co_schedules import compute_dr0104cr
        r = compute_dr0104cr(dr0347={"federal_agi": "45000", "children": [{"year_of_birth": 2020, "expenses": "4000"}],
                                     "earned_income": "45000", "federal_1040_line18": "2000",
                                     "federal_2441_line11": "600"}, reviewed=True)
        self.assertEqual((r["2"], r["26"]), (D("300"), D("300")))


if __name__ == "__main__":
    unittest.main()
