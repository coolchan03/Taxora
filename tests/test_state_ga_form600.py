import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ga_form600 import compute_600, nol_schedule9


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_600(federal_taxable_income=0)
            with self.assertRaisesRegex(ValueError, "not active"):
                nol_schedule9(current_income=0)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Ga600Tests(unittest.TestCase):
    def test_booklet_nol_example(self):
        r = nol_schedule9(current_income=450000, pre_2018_available=274043, post_2017_available=300000, reviewed=True)
        self.assertEqual((r["1"], r["3"], r["4"], r["5"], r["6"]),
                         (D(574043), D(274043), D(175957), D(450000), D(124043)))

    def test_eighty_percent_limit_and_current_loss(self):
        r = nol_schedule9(current_income=1000, post_2017_available=5000, reviewed=True)
        self.assertEqual((r["4"], r["6"]), (D(800), D(4200)))
        self.assertEqual(nol_schedule9(current_income=-300, post_2017_available=100, reviewed=True)["6"], D(400))

    def test_single_state(self):
        r = compute_600(federal_taxable_income=500000, schedule4={"2": 20000}, schedule5={"1": 10000},
                        post_2017_nol=10000, capital_stock=600000, retained_earnings=300000,
                        payments_income=20000, reviewed=True)
        self.assertEqual(r["s1_5"], D(510000))
        self.assertEqual(r["s1_10"], D(25950))  # 500,000 x 5.19%
        self.assertEqual(r["s2_7"], D("500"))  # 900,000 net worth
        self.assertEqual(r["s3_6a"], D(5950))
        self.assertEqual(r["s3_11"], D(6450))
        r = compute_600(federal_taxable_income=0, payments_income=100, credit_to_2026=30, interest_due=10, reviewed=True)
        self.assertEqual((r["s3_7c"], r["s3_12credit"], r["s3_12"]), (100, 30, 60))

    def test_apportioned_and_foreign(self):
        r = compute_600(federal_taxable_income=1000000, gross_receipts_georgia=1, gross_receipts_everywhere=3,
                        allocated_everywhere=100000, allocated_to_georgia=40000, foreign_corporation=True,
                        capital_stock=2000000, schedule8={"property_georgia": 100, "property_everywhere": 400,
                                                          "receipts_georgia": 100, "receipts_everywhere": 400},
                        reviewed=True)
        self.assertEqual(r["s7_4"], D("0.333333"))
        self.assertEqual(r["s7_9"], D(340000))  # 900,000 x .333333 = 299,999.7 -> 300,000 + 40,000
        self.assertEqual(r["s1_10"], D(17646))
        self.assertEqual(r["s2_6"], D(500000))
        self.assertEqual(r["s2_7"], D("250"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(consolidated=True), dict(credit_to_2026=1), dict(schedule4={"5": 1}),
                   dict(passive_capital_loss_deduction=1000), dict(schedule10_credits=1),
                   dict(payments_net_worth=5), dict(gross_receipts_georgia=1), dict(farm_or_insurance_loss=True)):
            base = dict(federal_taxable_income=0, reviewed=True)
            if "payments_net_worth" in kw:
                base["federal_taxable_income"] = 1000
            base.update(kw)
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_600(**base)
