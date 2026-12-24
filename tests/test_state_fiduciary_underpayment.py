"""State trust and estate returns reach the underpayment forms built for individuals (hand-checked)."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class FiduciaryUnderpayment(unittest.TestCase):
    def test_ct1041_line_22(self):
        from taxora.state_ct_1041 import compute_ct1041
        base = dict(federal_taxable_income="300000", payments={"10": "1000"}, reviewed=True)
        plain = compute_ct1041(**base)
        r = compute_ct1041(**base, ct2210={})
        self.assertEqual((r["ct_2210"]["1"], r["22"]), (plain["9"], r["ct_2210"]["17"]))
        self.assertEqual(r["23"], plain["23"] + r["22"])
        with self.assertRaisesRegex(ValueError, "fills line 22"):
            compute_ct1041(federal_taxable_income="300000", payments={"10": "1000", "22": "5"}, ct2210={}, reviewed=True)

    def test_wi_form2_line_24(self):
        from taxora.state_wi_form2 import compute_wi_form2
        base = dict(federal_taxable_income="100000", payments={"12": "1000"}, reviewed=True)
        plain = compute_wi_form2(**base)
        r = compute_wi_form2(**base, schedule_u={"short_method": {}})
        # 8 = 90% of 4,714 = 4,243; 12 = 3,243; 13 = 3,243 x .0798 = 258.79
        self.assertEqual((r["24"], r["25"]), (259, plain["25"] + 259))
        with self.assertRaisesRegex(ValueError, "20,000 or more"):
            compute_wi_form2(**base, schedule_u={"prior_year_tax": "100", "short_method": {}})
        small = compute_wi_form2(federal_taxable_income="10000", reviewed=True, schedule_u={"prior_year_tax": "100"})
        self.assertIn("schedule_u", small)

    def test_ok_513_line_39(self):
        from taxora.state_ok_fiduciary import compute
        r = compute(line_1a_interest_federal="200000", line_1b_interest_oklahoma="200000", reviewed=True,
                    ow8p={"prior_year_tax": "3000"})
        # 8 = the smaller of 70% of 9,313 and 3,000; 750 a quarter for 971 days in all at 20% = 399.04
        self.assertEqual((r["ow8p"]["1"], r["ow8p"]["8"], r["39"]), (r["25"], 3000, 399))
        self.assertEqual(r["41"], r["38"] + 399)

    def test_ca541_line_45(self):
        from taxora.state_ca_541 import compute_541
        base = dict(income={"1": "300000"}, payments={"29": "1000"}, reviewed=True)
        plain = compute_541(**base)
        r = compute_541(**base, ftb5805={"short_method": {}})
        # 6 = 90% of 24,338 = 21,904; 10 = 20,904; 11 = 20,904 x .05028767 = 1,051.21
        self.assertEqual((r["ftb_5805"]["1"], r["45"]), (plain["28"], 1051))
        self.assertEqual(r["44"], plain["44"])   # line 45 is shown, not added to line 44

    def test_ny_it205_line_42(self):
        from taxora.state_ny_it205 import compute_it205
        base = dict(federal_agi="300000", income={"43": "300000"}, payments={"34": "1000"}, reviewed=True)
        plain = compute_it205(**base)
        r = compute_it205(**base, it2105_9={"short_method": {}})
        # 17 = 90% of 20,550 = 18,495; 21 = 17,495; 22 = 17,495 x .06313 = 1,104.46
        self.assertEqual((r["it2105_9"]["1"], r["42"], r["41"]), (plain["29"], 1104, plain["41"] + 1104))
        with self.assertRaisesRegex(ValueError, "fills line 42"):
            compute_it205(federal_agi="300000", income={"43": "300000"}, payments={"34": "1000", "42": "5"},
                          it2105_9={}, reviewed=True)

    def test_ga501_line_18(self):
        from taxora.state_ga_form501 import compute_ga501
        base = dict(adjusted_total_income="300000", payments={"11b": "1000"}, reviewed=True)
        plain = compute_ga501(**base)
        r = compute_ga501(**base, form500uet={})
        self.assertEqual((r["500uet"]["1"], r["18"]), (plain["8"], r["500uet"]["penalty"]))
        self.assertEqual(r["19"], plain["19"] + r["18"])
        self.assertEqual(compute_ga501(**base, form500uet={"estate_exception": True})["18"], 0)


if __name__ == "__main__":
    unittest.main()
