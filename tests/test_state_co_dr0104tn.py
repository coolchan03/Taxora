"""Hand-checked tests for Colorado DR 0104TN (2025), taxora/state_co_dr0104tn.py, from the pinned form."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class DR0104TN(unittest.TestCase):
    def test_credit(self):
        from taxora.state_co_dr0104tn import compute_dr0104tn as f
        # One child, earned income and AGI 15,000 (same): line 13 = 2025 EIC Table 4,328; 50% = 2,164.
        r = f(lines={"1": "15000"}, federal_agi="15000", qualifying_children=1, checklist_met=True, reviewed=True)
        self.assertEqual((r["13"], r["17"], r["18"]), (D("4328"), D("4328"), D("2164")))
        # Earned 30,000, AGI 31,000 (over 23,350): table 3,261 and 3,102, smaller 3,102; 50% = 1,551.
        r = f(lines={"1": "30000"}, federal_agi="31000", qualifying_children=1, checklist_met=True, reviewed=True)
        self.assertEqual((r["13"], r["16"], r["17"], r["18"]), (D("3261"), D("3102"), D("3102"), D("1551")))
        # Self-employment: 9a 10,000 + 9b 0 - 9d 707 = 9,293; with line 1 2,000: 11,293 earned, no child, AGI 10,586
        # (under 10,620): line 17 = line 13.
        r = f(lines={"1": "2000", "9a": "10000", "9d": "707"}, federal_agi="10586", checklist_met=True,
              under_25_basis="not_specified_student", reviewed=True)
        self.assertEqual((r["9e"], r["12"]), (D("9293"), D("11293")))
        self.assertNotIn("16", r)
        self.assertEqual(r["18"], (r["13"] * D("0.5")).quantize(D("1")))
        # Part 5 limits and the checklist.
        self.assertEqual(f(lines={"1": "19104"}, federal_agi="19104", checklist_met=True, reviewed=True)["credit"], D("0"))
        self.assertEqual(f(lines={"1": "15000"}, federal_agi="15000", qualifying_children=1, reviewed=True)["credit"], D("0"))
        r = f(lines={"1": "15000"}, federal_agi="15000", qualifying_children=1, checklist_met=True,
              part_year_percentage="50", reviewed=True)
        self.assertEqual(r["19"], D("1082"))

    def test_dr0104cr_line_9(self):
        from taxora.state_co_schedules import compute_dr0104cr
        r = compute_dr0104cr(dr0104tn={"lines": {"1": "15000"}, "federal_agi": "15000", "qualifying_children": 1,
                                       "checklist_met": True}, reviewed=True)
        self.assertEqual((r["9"], r["26"]), (D("2164"), D("2164")))


if __name__ == "__main__":
    unittest.main()
