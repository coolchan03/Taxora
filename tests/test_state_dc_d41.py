import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_dc_d41 import compute_d41


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            compute_d41(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class D41Tests(unittest.TestCase):
    def test_rate_schedule(self):
        tax = lambda t: compute_d41(federal_total_income=t, reviewed=True)["14"]
        self.assertEqual([tax(t) for t in ("10000", "40000", "60000", "250000", "500000", "1000000", "1000100")], [400, 2200, 3500, 19650, 42775, 91525, 91536])

    def test_trust(self):
        r = compute_d41(entity="complex trust", federal_total_income="50000", adjustments={"2a": 3000, "aa": 500, "ae": 100, "4a": 1000, "ba": 600},
                        deductions={"7": 1000, "8": 400, "9": 8900, "10": 1500}, credits={"15": 200, "16a": 50}, payments={"18a": 1000, "18b": 2000, "24": 100}, reviewed=True)
        self.assertEqual((r["3"], r["5"], r["6"], r["12"], r["13"]), (53600, 1600, 52000, 11900, 40100))
        self.assertEqual((r["14"], r["17"], r["22"], r["23"], r["25"], "26" in r), (D(2207), 1957, 3000, 1043, 943, False))   # 2,200 + 6.50, half up

    def test_loss_and_amended(self):
        r = compute_d41(federal_total_income="-100", deductions={"7": 5}, reviewed=True)
        self.assertEqual((r["minus1"], r["minus6"], "13" in r, r["17"], r["23"]), ("X", "X", False, 0, 0))
        r = compute_d41(federal_total_income="10000", payments={"20": 500, "21": 150}, reviewed=True)
        self.assertEqual((r["22"], r["26"], "23" in r), (500, 50, False))
        self.assertEqual(compute_d41(federal_total_income="10", deductions={"7": 20}, reviewed=True)["minus13"], "X")

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(entity="x"), dict(adjustments={"4a": 1}), dict(federal_total_income="100", credits={"15": 5}), dict(payments={"24": 1}),
                    dict(adjustments={"3": 1})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_d41(**{"reviewed": True, **bad})
