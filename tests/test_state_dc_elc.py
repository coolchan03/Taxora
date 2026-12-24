"""Hand-checked tests for DC Schedule ELC (2025), taxora/state_dc_elc.py, from the pinned 2025 D-40 booklet."""
import unittest
from decimal import Decimal as D

from taxora import release_scope

KID = {"claimed_as_your_dependent": True, "under_4_on_sept_30": True, "licensed_facility": True}


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleELC(unittest.TestCase):
    def test_children_and_limits(self):
        from taxora.state_dc_elc import compute_elc
        r = compute_elc(filing_status="mfj", dc_taxable_income="150000", reviewed=True,
                        children=[dict(KID, amount_paid="18000"), dict(KID, amount_paid="900.50"),
                                  dict(KID, amount_paid="5000", subsidized_care=True),
                                  dict(KID, amount_paid="5000", under_4_on_sept_30=False)])
        self.assertEqual([c["12"] for c in r["children"]], [D("1200"), D("901"), D("0"), D("0")])
        self.assertEqual(r["total"], D("2101"))
        r = compute_elc(filing_status="mfs", dc_taxable_income="90001", children=[dict(KID, amount_paid="5000")],
                        reviewed=True)
        self.assertEqual((r["over_income_limit"], r["total"]), (True, D("0")))
        r = compute_elc(filing_status="single", dc_taxable_income="180100", children=[dict(KID, amount_paid="5000")],
                        reviewed=True)
        self.assertEqual(r["total"], D("1200"))
        with self.assertRaisesRegex(ValueError, "no income limit"):
            compute_elc(filing_status="widowed", dc_taxable_income="1", children=[KID], reviewed=True)

    def test_d40_schedule_u(self):
        from taxora.state_dc_d40 import compute_d40
        base = dict(filing_status="single", federal_agi="60000", reviewed=True)
        plain = compute_d40(**base)
        r = compute_d40(**base, schedule_elc=[dict(KID, amount_paid="18000")])
        self.assertEqual(r["schedule_u"]["r2"], D("1200"))
        self.assertEqual(r["29"], plain["29"] + 1200)
        with self.assertRaisesRegex(ValueError, "comes from Schedule ELC"):
            compute_d40(**base, child_care_affordable="5", schedule_elc=[KID])


if __name__ == "__main__":
    unittest.main()
