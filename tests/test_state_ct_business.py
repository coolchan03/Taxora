import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ct_business import compute_ct1065, compute_ct1120


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_ct1120, compute_ct1065):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CtBusinessTests(unittest.TestCase):
    def test_1120_apportioned(self):
        r = compute_ct1120(net_income_lines={"1": "500000", "3": 20000, "19": 1000}, dividends_total=30000, dividends_under_20=10000,
                           bonus_depreciation={"2023": {"federal": 100, "connecticut": 600}}, income_receipts={"1": {"a": 1, "b": 3}},
                           loss_carryovers={"2005": {"loss": 5000, "used": 1000}, "2024": {"loss": 200000}},
                           capital={"1": {"a": 100000, "b": 100000}, "2": {"a": -20000, "b": 60000}, "5": {"b": 10000}},
                           capital_assets={"1a": {"a": 10, "b": 30}, "2c": {"a": 10, "b": 50}}, estimated_payments=9000, credits=1000,
                           pe_credit_carryforward=500, pe_credit_applied=500, credit_to_2026=100, interest=10, reviewed=True)
        t, q = r["form_ct1120att"], r["form_ct1120a"]
        # 7,000 - 500 = 6,500; 20,000 - 1,000 = 19,000; net 520,000 - 25,500 - 500 - 1,000 = 493,000
        self.assertEqual((t["i2e"], t["i3e"], r["d11"], r["d14"], r["d25"]), (6500, 19000, 25500, 500, 493000))
        self.assertEqual((q["q9"], r["a3"]), (D("0.333333"), 164333))       # 493,000 x .333333 = 164,333.17
        self.assertEqual((t["h1e"], t["h20e"], r["a4"], t["h20g"], t["h23"]), (4000, 78167, 82167, 121833, 121833))      # half is 82,166.50
        self.assertEqual((r["a5"], r["a6"]), (82166, 6162))
        # average 120,000 - 5,000 = 115,000 x .25
        self.assertEqual((r["e4c"], r["e5c"], r["b1"], r["b2"], r["b3"], r["b6"]), (120000, 5000, 115000, D("0.25"), 28750, 60))
        self.assertEqual((r["c1"], r["c2"], r["c6"], r["c8"], r["c10"], r["c12"], r["c12b"]), (6162, 3080, 5162, 4662, -4338, 4328, 4228))

    def test_1120_small_cases(self):
        r = compute_ct1120(net_income_lines={"1": "-1000"}, reviewed=True)
        self.assertEqual((r["c1a"], r["c13"], r["form_ct1120att"]["h21g"], r["form_ct1120att"]["h23"]), (250, 250, 1000, 1000))
        self.assertNotIn("a2", r)
        r = compute_ct1120(capital={"1": {"a": "4000000", "b": "4000000"}}, months=6, federal_gross_income=100000000, reviewed=True)
        self.assertEqual((r["b5"], r["b6"], r["c1b"], r["c1"]), (2000000, 4200, 420, 4620))
        self.assertEqual(compute_ct1120(capital={"1": {"a": 10**9, "b": 10**9}}, reviewed=True)["b6"], 1000000)
        self.assertNotIn("b1", compute_ct1120(financial_service_company=True, reviewed=True))

    def test_1065(self):
        r = compute_ct1065(members=[{"identification": "A", "income": 100000, "credit": 200, "pe_credit": 6000, "indirect_credit": 100},
                                    {"identification": "B", "income": "50000"}], subsidiaries=[{"a": "-10", "b": 5, "c": 40, "d": 100}],
                           schedule_k={"1": {"a": "150000", "b": "-10"}, "9a": {"b": 3}}, receipts={"1": {"a": 2, "b": 3}}, months_late=2, penalty=50,
                           extension_payment=1000, reviewed=True)
        # 6,990 - 200 = 6,790; 3,495 (50,000 x .0699)
        self.assertEqual((r["b1f"], r["b2d"], r["b1g"], r["a2"], r["a4"]), (6790, 3495, 6100, 10485, 10285))
        self.assertEqual((r["a5"], r["a6"], r["a7b"], r["a9"], r["a8"]), (7140, 3145, 63, 3258, 0))
        self.assertEqual((r["k1c"], r["k9ac"], r["r8"], r["d7a"]), (150010, -3, D("0.666667"), -10))
        r = compute_ct1065(members=[{"income": 1000}], pet_overpayment=100, reviewed=True)
        self.assertEqual((r["a8"], r["a9"], r["r8"]), (30, 0, 1))

    def test_refusals(self):
        for f, bad in ((compute_ct1120, dict(reviewed=False)), (compute_ct1120, dict(credits=1)), (compute_ct1120, dict(net_income_lines={"11": 1})),
                       (compute_ct1120, dict(dividends_under_20=1)), (compute_ct1120, dict(income_receipts={"1": {"a": 1}})),
                       (compute_ct1120, dict(loss_carryovers={"2004": {"loss": 1}})), (compute_ct1120, dict(loss_carryovers={"2010": {"loss": 1, "used": 2}})),
                       (compute_ct1120, dict(loss_carryovers={"2024": {"loss": 5, "used": 1}})),
                       (compute_ct1120, dict(bonus_depreciation={"2006": {"federal": 1}})), (compute_ct1120, dict(months=0)),
                       (compute_ct1120, dict(financial_service_company=True, capital={"1": {"a": 1}})), (compute_ct1120, dict(excess_credit_utilization=251)),
                       (compute_ct1120, dict(pe_credit_applied=1)), (compute_ct1120, dict(credit_to_2026=1)),
                       (compute_ct1065, dict(reviewed=False)), (compute_ct1065, dict(members=[{"income": -1}])), (compute_ct1065, dict(members=[{}] * 9)),
                       (compute_ct1065, dict(schedule_k={"6b": {"a": 1}}))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
