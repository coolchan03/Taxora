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


if __name__ == "__main__":
    unittest.main()
