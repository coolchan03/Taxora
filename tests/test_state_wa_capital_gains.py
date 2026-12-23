import unittest
from unittest import mock

from taxora import release_scope
from taxora.state_wa_capital_gains import compute_wa_capital_gains as wa


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            wa(filing_status="single", reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class WaTests(unittest.TestCase):
    def test_tiers(self):
        r = wa(filing_status="joint", federal_net_long_term_gain="2000000", gains_not_allocated=50000, exempt_gains=100000, losses_added_back=28000, charitable_gifts=300000,
               business_tax_credit=1000, payments=80000, reviewed=True)
        # 1,878,000 - 278,000 - 22,000 = 1,578,000; 70,000 + 578,000 x 9.9% = 57,222
        self.assertEqual((r["washington_gains"], r["charitable_deduction"], r["taxable_gains"], r["tax"], r["amount_due"]), (1878000, 22000, 1578000, 127222, 46222))
        self.assertEqual(wa(filing_status="single", federal_net_long_term_gain="1278000", reviewed=True)["tax"], 70000)
        self.assertEqual(wa(filing_status="single", federal_net_long_term_gain="900000", charitable_gifts=500000, reviewed=True)["charitable_deduction"], 111000)
        r = wa(filing_status="separate", federal_net_long_term_gain="200000", standard_deduction_used_by_spouse=178000, payments=7001, reviewed=True)
        self.assertEqual((r["tax"], r["overpayment"]), (7000, 1))
        self.assertEqual(wa(filing_status="single", federal_net_long_term_gain="-5", reviewed=True)["tax"], 0)

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(filing_status="x"), dict(standard_deduction_used_by_spouse=1), dict(filing_status="separate", standard_deduction_used_by_spouse=278001),
                    dict(filing_status="separate", charitable_gifts=278001), dict(other_jurisdiction_credit=1)):
            with self.assertRaises(ValueError, msg=str(bad)):
                wa(**{"filing_status": "single", "reviewed": True, **bad})
