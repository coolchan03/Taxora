"""Hand-checked tests for DC Schedule N (2025), taxora/state_dc_schedule_n.py, from the pinned 2025 D-40 booklet."""
import unittest
from decimal import Decimal as D

from taxora import release_scope

YES = {"dc_resident": True, "age_18_to_30": True, "parent_of_minor_living_elsewhere": True,
       "court_ordered_support": True, "order_in_effect_183_days": True, "paid_through_government_unit": True,
       "paid_all_support_due": True}


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleN(unittest.TestCase):
    def test_table_and_checklist(self):
        from taxora.state_dc_schedule_n import compute_schedule_n
        # Federal AGI 20,000 with one child: the 2025 EIC Table gives the $4,328 maximum.
        r = compute_schedule_n(federal_agi="20000", children=1, reviewed=True, **YES)
        self.assertEqual((r["eligible"], r["14"]), (True, D("4328")))
        r = compute_schedule_n(federal_agi="20000", children=4, reviewed=True, **YES)
        self.assertEqual(r["14"], D("8046"))       # three or more children
        # Question 1 limit: 50,434 is not less than 50,434 (single, one child).
        r = compute_schedule_n(federal_agi="50434", children=1, reviewed=True, **YES)
        self.assertEqual((r["1"], r["14"]), (False, D("0")))
        r = compute_schedule_n(federal_agi="20000", children=1, reviewed=True, **dict(YES, paid_all_support_due=False))
        self.assertEqual(r["14"], D("0"))
        # Part-year: 4,328 x 0.5000 = 2,164.
        r = compute_schedule_n(federal_agi="20000", children=1, share="0.5000", reviewed=True, **YES)
        self.assertEqual(r["14"], D("2164"))

    def test_d40(self):
        from taxora.state_dc_d40 import compute_d40
        base = dict(filing_status="single", federal_agi="20000", reviewed=True)
        plain = compute_d40(**base)
        r = compute_d40(**base, schedule_n=dict(YES, children=1))
        self.assertEqual((r["schedule_u"]["r1"], r["29"]), (D("4328"), plain["29"] + 4328))
        with self.assertRaisesRegex(ValueError, "takes federal AGI"):
            compute_d40(**base, schedule_n=dict(YES, children=1, federal_agi="1"))


if __name__ == "__main__":
    unittest.main()
