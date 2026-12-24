"""Hand-checked tests for DC Schedule HSR (2025), taxora/state_dc_hsr.py, from the pinned 2025 D-40 booklet."""
import unittest
from decimal import Decimal as D

from taxora import release_scope

ALL_YEAR = list(range(1, 13))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleHSR(unittest.TestCase):
    def test_worksheet_a1(self):
        from taxora.state_dc_hsr import compute_hsr
        # Single, AGI 60,000, uninsured all year: A-1 795; B-1 (60,000 - 15,000) x 2.5% = 1,125; C-1 4,494: 1,125.
        r = compute_hsr(filing_status="single", federal_agi="60000", reviewed=True,
                        members=[{"adult": True, "months_without_coverage": ALL_YEAR}])
        self.assertEqual((r["13"], r["14"], r["16"], r["17"]), (D("795"), D("1125"), D("4494"), D("1125")))
        # Two adults and three children all year: 1,590 + 1,193 (397.50 x 3 = 1,192.50) = 2,783, capped at 2,385;
        # AGI 90,000 joint: 1,500; five members: 22,468. Line 17 2,385.
        r = compute_hsr(filing_status="mfj", federal_agi="90000", reviewed=True,
                        members=[{"adult": True, "months_without_coverage": ALL_YEAR}] * 2
                        + [{"adult": False, "months_without_coverage": ALL_YEAR}] * 3)
        self.assertEqual((r["a1"]["2"], r["a1"]["3"], r["13"], r["14"], r["16"], r["17"]),
                         (D("1193"), D("2783"), D("2385"), D("1500"), D("22468"), D("2385")))

    def test_worksheet_a2(self):
        from taxora.state_dc_hsr import compute_hsr
        # Joint, AGI 100,000: adult uninsured January-March, child January-June, one adult covered.
        # A-2 line 5: 1.5 x 795 = 1,193 (Jan-Mar), 0.5 x 795 = 398 (Apr-Jun); line 7 = 4,773 / 12 = 398.
        # B-1 70,000 x 2.5% = 1,750; B-2 six months of 1,750 = 10,500 / 12 = 875. C-2 (2 x 3 + 3) x 375 = 3,375.
        r = compute_hsr(filing_status="mfj", federal_agi="100000", reviewed=True,
                        members=[{"adult": True, "months_without_coverage": [1, 2, 3]}, {"adult": True},
                                 {"adult": False, "months_without_coverage": [1, 2, 3, 4, 5, 6]}])
        self.assertEqual((r["a2"]["6"], r["13"], r["14"], r["16"], r["17"]),
                         (D("4773"), D("398"), D("875"), D("3375"), D("875")))

    def test_exemptions_and_d40(self):
        from taxora.state_dc_hsr import compute_hsr
        member = [{"adult": True, "months_without_coverage": ALL_YEAR}]
        self.assertEqual(compute_hsr(filing_status="single", federal_agi="34743", members=member, reviewed=True)["17"], D("0"))
        self.assertEqual(compute_hsr(filing_status="single", federal_agi="60000", members=[{"adult": True}],
                                     reviewed=True)["17"], D("0"))
        from taxora.state_dc_d40 import compute_d40
        base = dict(filing_status="single", federal_agi="60000", reviewed=True)
        r = compute_d40(**base, schedule_hsr=member)
        self.assertEqual((r["25"], r["26"]), (D("1125"), r["24"] + 1125))
        with self.assertRaisesRegex(ValueError, "comes from Schedule HSR"):
            compute_d40(**base, health_payment="5", schedule_hsr=member)


if __name__ == "__main__":
    unittest.main()
