import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_sc_business import compute_sc1065, compute_sc1120, compute_sc1120s


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_sc1120, compute_sc1120s, compute_sc1065):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScBusinessTests(unittest.TestCase):
    def test_1120_multistate(self):
        r = compute_sc1120(federal_taxable_income="100000", c_adjustments={"1": 5000, "7": 1000}, net_operating_loss=2000, credits_earned=300, credit_carryover=100,
                           estimated_payments=1000, extension_payment=500, interest=5, capital_and_surplus=300000, apportionment_method="sales", ratio_sc=1,
                           ratio_everywhere=3, c_allocated={"2": {"gross": "5000", "expenses": 1000, "sc": 1000}}, reviewed=True)
        # 104,000 - 4,000 = 100,000 x 33.3333% = 33,333 + 1,000
        self.assertEqual((r["3"], r["g3"], r["h13"], r["g4"], r["4"], r["6"], r["7"]), (104000, 100000, D("33.3333"), 33333, 34333, 32333, 1617))
        self.assertEqual((r["10"], r["c7"], r["13"], r["16"], r["18"]), (400, 0, 1217, 0, 5))
        # 1,500 paid is 283 more; fee 100,000 x .001 + 15 (300,000 x .333333 = 100,000)
        self.assertEqual((r["19"], r["19c"], r["20"], r["21"], r["28"], r["30"]), (283, 283, 100000, 115, 115, 120))
        r = compute_sc1120(federal_taxable_income="0", estimated_payments=100, income_overpayment_to_license=25, credit_to_2026=50, reviewed=True)
        self.assertEqual((r["19c"], r["21"], r["24b"], r["28"], r["30"]), (25, 25, 25, 0, 0))

    def test_1120_receipts_and_no_sales(self):
        r = compute_sc1120(federal_taxable_income="10000", apportionment_method="gross receipts", ratio_sc=3000, ratio_everywhere=6000,
                           c_allocated={"3": {"gross": 2000, "sc": 1000}}, reviewed=True)
        self.assertEqual((r["h23"], r["h26"], r["h27"], r["4"]), (2000, 4000, 50, 5000))      # 8,000 x 50% + 1,000
        r = compute_sc1120(federal_taxable_income="10000", apportionment_method="sales", principal_place_in_sc=False, reviewed=True)
        self.assertEqual((r["h13"], r["4"], r["7"]), (0, 0, 0))

    def test_1120s(self):
        k = dict(s_schedule_k={"1": {"b": "90000", "c": "2000", "f": "92000"}, "10": {"b": "-5000"}, "11": {"b": 4000}, "12a": {"b": 1000}},
                 s_adjustments={"1": 2000, "8": 500}, reviewed=True)
        r = compute_sc1120s(**k)
        self.assertEqual((r["1"], r["3"], r["7"], r["8"], r["10"], r["k1d"], r["k1e"]), (80000, 81500, 81500, 0, 0, 92000, 0))
        r = compute_sc1120s(**k, active_trade_income=50000, income_taxed_to_shareholders="30000", credits=100, withholding=1000, late_penalty=9,
                            license_extension_payment=125, license_overpayment_to_income=100)
        self.assertEqual((r["6"], r["8"], r["9"], r["12"], r["14"], r["15"], r["17"]), (1500, 1500, 75, 1475, 1100, 375, 384))
        self.assertEqual((r["28"], r["28c"], r["29"]), (100, 0, 384))
        r = compute_sc1120s(**k, apportionment_method="section 12-6-2310", ratio_sc=1, ratio_everywhere=4, s_allocated=[{"gross": 1500, "sc": 1500}])
        self.assertEqual((r["h33"], r["4"]), (25, 21500))

    def test_1065(self):
        r = compute_sc1065(p_schedule_k={"1": {"a": "60000", "b": "1000"}, "4": {"a": 20000, "d": 20000}, "5": {"a": 3000, "e": 3000}, "13a": {"a": 1000}},
                           receipts_everywhere=400000, receipts_sc=100000, active_trade_income=10000, credits=50, income_exempt_from_withholding="15000",
                           estimated_payments=100, interest=3, penalties=2, reviewed=True)
        # 82,000 federal; 83,000 after SC; 60,000 apportioned x 25% + 20,000
        self.assertEqual((r["k15"], r["k14c"], r["k17"], r["k20"], r["1"]), (82000, 83000, 60000, 15000, 35000))
        self.assertEqual((r["5"], r["6"], r["8"], r["9"], r["10"], r["21"]), (250, 25000, 10000, 500, 750, 655))
        r = compute_sc1065(p_schedule_k={"1": {"a": "-10"}}, withholding=20, credit_to_2026=5, reviewed=True)
        self.assertEqual((r["9"], r["16"], r["18"]), (0, 20, 15))

    def test_refusals(self):
        c, s, q = compute_sc1120, compute_sc1120s, compute_sc1065
        for f, bad in ((c, dict(reviewed=False)), (c, dict(net_operating_loss=1)), (c, dict(foreign_trade_deferred_tax=1)), (c, dict(credits_lost=1)),
                       (c, dict(credit_to_2026=1)), (c, dict(license_credit=26)), (c, dict(ratio_sc=1)), (c, dict(apportionment_method="x")),
                       (c, dict(apportionment_method="sales", ratio_sc=2, ratio_everywhere=1)), (c, dict(c_adjustments={"6": 1})),
                       (c, dict(apportionment_method="sales", c_allocated={"7": {}})),
                       (c, dict(income_overpayment_to_license=1, license_overpayment_to_income=1)),
                       (s, dict(reviewed=False)), (s, dict(active_trade_income=1)), (s, dict(credits=1)), (s, dict(income_taxed_to_shareholders="5")),
                       (s, dict(s_schedule_k={"13": {}})), (s, dict(s_allocated=[{}] * 7)),
                       (q, dict(reviewed=False)), (q, dict(active_trade_income=1)), (q, dict(credits=1)), (q, dict(receipts_sc=1)),
                       (q, dict(income_exempt_from_withholding="1")), (q, dict(credit_to_2026=1)), (q, dict(p_schedule_k={"1": {"c": 1}}))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
