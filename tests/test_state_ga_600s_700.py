import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ga_600s_700 import compute_600s, compute_700

RECEIPTS = dict(gross_receipts_georgia=250000, gross_receipts_everywhere=1000000, reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_600s, compute_700):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class GaPassThroughTests(unittest.TestCase):
    def test_600s(self):
        k = dict(RECEIPTS, s_income={"1": "200000", "3a": "9000", "3b": "10000", "4a": "3000", "6": "-2000"}, additions={"2": "5000"}, subtractions={"1": "1000"},
                 allocated_everywhere="4000", allocated_to_georgia="4000", capital_stock=100000, retained_earnings=30000)
        r = compute_600s(**k)
        # 200,000 - 1,000 + 3,000 - 2,000 = 200,000 + 5,000 - 1,000 = 204,000; 200,000 x .25 + 4,000
        self.assertEqual((r["s6_7"], r["s6_11"], r["s5_3"], r["s5_5"], r["s5_7"]), (200000, 204000, 200000, 50000, 54000))
        self.assertEqual((r["s1_7"], r["s3_7"], r["s4_1c"], r["s4_11"]), (0, 125, 125, 125))
        r = compute_600s(**k, entity_election=True, post_2017_nol=60000, payments_income=1000, payments_net_worth=125)
        # 80% of 54,000 = 43,200; 10,800 x 5.19% = 560.52
        self.assertEqual((r["s1_4"], r["s10_6"], r["s1_7"], r["s4_7c"], r["s4_12"]), (43200, 16800, 561, 439, 439))

    def test_700(self):
        r = compute_700(p_income={"1": "80000", "5": "20000"}, entity_election=True, reviewed=True, payments=6000, credits=100, interest_due=5, credit_to_2026=200)
        self.assertEqual((r["s8_12"], r["s2_4"], r["s2_7"], r["s3_1"]), (100000, 1, 100000, 5190))
        self.assertEqual((r["s3_7"], r["s3_11"], r["s3_12"], r["s3_13"]), (910, 0, 200, 705))
        self.assertEqual(compute_700(**RECEIPTS, p_income={"1": "80000"}, additional_income="1000")["s1_7"], 52)
        r = compute_700(p_income={"1": "1000"}, entity_election=True, post_2017_nol=900, reviewed=True)
        self.assertEqual((r["s9_1"], r["s9_2"], r["s9_3"], r["s9_4"], r["s1_6"]), (900, 1000, 800, 100, 200))

    def test_refusals(self):
        for f, bad in ((compute_600s, dict(reviewed=False)), (compute_600s, dict(additions={"4": "1"})), (compute_600s, dict(credits=1)),
                       (compute_600s, dict(gross_receipts_everywhere=None)), (compute_600s, dict(passive_capital_loss_deduction=1)),
                       (compute_600s, dict(net_worth_ratio={"property_georgia": 1})), (compute_600s, dict(s_income={"7": "1"})), (compute_600s, dict(credit_to_2026=1)),
                       (compute_700, dict(reviewed=False)), (compute_700, dict(p_income={"8": "1"})),
                       (compute_700, dict(gross_receipts_georgia=None, gross_receipts_everywhere=None, allocated_everywhere="5"))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{**RECEIPTS, **bad})
