"""Hand-checked tests for New York 2025 Form IT-209 (taxora/state_ny_it209.py).

Sources (data/ny-2025-sources-sha256.json): it209_2025_fill_in.pdf and it209i.pdf (2025 EIC table rows quoted below).
"""
import unittest

from taxora import release_scope
from taxora.state_ny_it209 import ELIGIBILITY, compute_it209

YES = {k: True for k in ELIGIBILITY}


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IT209Tests(unittest.TestCase):
    def test_low_income_no_child_route_wins(self):
        # Earned income = AGI = 5,000: table row 5,000-5,050 gives column a 1,709 and column b 384.
        # 24 = 20% x 1,709 = 341.80 -> 342; 31 = 2.5 x 384 = 960; 32 = 960 (no federal EIC: line 66).
        r = compute_it209(filing_status="single", earned_income="5000", federal_agi="5000", eligibility=YES,
                          reviewed=True)
        self.assertEqual((r["18"], r["24"], r["25"], r["31"], r["32"], r["IT-201 line 66"]), (1709, 342, 384, 960, 960, 960))

    def test_schedule_b_compares_nys_eic(self):
        # Same income; federal EIC 384: 37 = 115.20 -> 115; tax 50 less no credits, household credit 20 -> 41 = 20;
        # 42 = 95 < 960, so the noncustodial EIC is claimed.
        r = compute_it209(filing_status="single", earned_income="5000", federal_agi="5000", eligibility=YES,
                          federal_eic="384", line38={"38a": "50"}, household_credit="20", reviewed=True)
        self.assertEqual((r["37"], r["41"], r["42"], r["claim"], r["IT-201 line 66"]), (115, 20, 95, "noncustodial", 960))

    def test_not_eligible(self):
        r = compute_it209(filing_status="single", earned_income="5000", federal_agi="51000",
                          eligibility=dict(YES, support_paid_in_full=False), reviewed=True)
        self.assertEqual((r["eligible"], r["32"]), (False, 0))
        self.assertEqual(r["not_eligible_because"], ["support_paid_in_full", "federal AGI is $50,434 or more"])
        with self.assertRaises(ValueError):
            compute_it209(filing_status="x", earned_income="1", federal_agi="1", reviewed=True)

    def test_agi_above_earned_income(self):
        # Earned 20,000, AGI 24,000 (not under 23,350): 22 = smaller of 4,328 and the 24,000 row (4,328 - 15.98% x
        # (24,025 - 23,350) = 4,220.13 -> 4,220); 24 = 844. No-child column is 0 at 20,000.
        r = compute_it209(filing_status="hoh", earned_income="20000", federal_agi="24000", eligibility=YES,
                          reviewed=True)
        self.assertEqual((r["18"], r["22"], r["24"], r["29"], r["32"]), (4328, 4220, 844, 0, 844))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class WiredIT201Tests(unittest.TestCase):
    def test_it201_line_66(self):
        from taxora.state_ny_it201 import compute_it201
        # Federal AGI 5,000 single: IT-201 line 38 is 0 after the $8,000 standard deduction, so line 39 = 0 and the
        # household credit is 0; IT-209 as in the first test gives 960 on line 66, added to lines 63-68.
        r = compute_it201(filing_status="single", federal_agi="5000",
                          it209={"earned_income": "5000", "eligibility": YES}, reviewed=True)
        self.assertEqual((r["it209"]["17"], r["it209"]["32"], r["66"], r["63-68"]), (5000, 960, 960, 960))
        with self.assertRaises(ValueError):
            compute_it201(filing_status="single", federal_agi="5000", refundable_credits="10",
                          it209={"earned_income": "5000", "eligibility": YES}, reviewed=True)

    def test_it201_keeps_other_credits(self):
        from taxora.state_ny_it201 import compute_it201
        # With a federal EIC of 600 the NYS EIC (30% = 180) is still below the noncustodial 960, so line 66 holds;
        # the other credits given line by line stay.
        r = compute_it201(filing_status="single", federal_agi="5000", refundable_credits={"64": "100"},
                          it209={"earned_income": "5000", "eligibility": YES, "federal_eic": "600"}, reviewed=True)
        self.assertEqual((r["it209"]["37"], r["it209"]["claim"], r["66"], r["63-68"]), (180, "noncustodial", 960, 1060))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleC(unittest.TestCase):
    def test_rate_worksheet(self):
        from taxora.state_ny_it209 import nyc_eic_rate
        # IT-209-I NYC EIC rate worksheet: 6,000 -> .30 - (6,000 - 4,999) x .00002 = .30 - .0200 = .2800.
        self.assertEqual([str(nyc_eic_rate(a)) for a in (4000, 6000, 7500, 16000, 30000, 41000, 50000)],
                         ["0.30", "0.2800", "0.25", "0.2300", "0.15", "0.1300", "0.10"])

    def test_worksheet_c(self):
        from decimal import Decimal as D
        from taxora.state_ny_it209 import compute_schedule_c
        # Federal EIC 600, NYAGI 6,000: 600 x .2800 = 168. Part-year: 168 x (3,000 / 6,000 = .5000) = 84.
        w = compute_schedule_c(federal_eic="600", ny_agi="6000", reviewed=True)
        self.assertEqual((w["2"], w["3"], w["45"]), (D("0.2800"), D("168"), D("168")))
        w = compute_schedule_c(federal_eic="600", ny_agi="6000", part_year_city_agi="3000",
                               part_year_federal_agi="6000", reviewed=True)
        self.assertEqual((w["8"], w["45"]), (D("0.5000"), D("84")))
        with self.assertRaisesRegex(ValueError, "line 4"):
            compute_schedule_c(federal_eic="600", ny_agi="6000", mfs_amount="200", reviewed=True)

    def test_it201_line_70(self):
        from taxora.state_ny_it201 import compute_it201
        # NYC resident, federal AGI 5,000 (NYAGI 5,000): rate .30 - .00002 rounds to .3000: 600 x .30 = 180.
        r = compute_it201(filing_status="single", federal_agi="5000", nyc_resident=True,
                          it209={"earned_income": "5000", "eligibility": YES, "federal_eic": "600"}, reviewed=True)
        self.assertEqual((r["70"], r["it209"]["schedule_c"]["3"]), (180, 180))
        plain = compute_it201(filing_status="single", federal_agi="5000",
                              it209={"earned_income": "5000", "eligibility": YES, "federal_eic": "600"}, reviewed=True)
        self.assertNotIn("70", plain)
