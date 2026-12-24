"""Hand-worked cases for the Texas franchise tax report by item (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora.state_tx_report import compute_tx_05_158, compute_tx_05_169

get = lambda r, *k: [r[x] for x in k]


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_tx_05_158, compute_tx_05_169):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


class PrintTests(unittest.TestCase):
    def test_cents(self):
        self.assertEqual(print_states._draw("12.5", (0, 0, 90, 20), {"cents": [10, 20, 30, 40, 50]}).count("Tj"), 4)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ReportTests(unittest.TestCase):
    def test_long_form(self):
        r = compute_tx_05_158(revenue={"1": "5000000", "6": "-100000", "9": "50000"}, cost_of_goods={"11": "1500000", "overhead_allocable": "30000", "overhead_total": "500000", "undocumented_worker": "5000"},
                              wages=[{"person": "A", "wages": "600000"}, {"person": "B", "wages": "-20000"}], benefits_and_other={"16": "70000"}, receipts={"24": "3", "25": "4"},
                              solar_cost="100000", deduction_criteria_met=True, credits="100.25", reviewed=True)
        # COGS 1,500,000 + 20,000 - 5,000 = 1,515,000; compensation 450,000 - 20,000 + 70,000 = 500,000; margins 3,395,000 / 3,335,000 / 4,350,000 / 3,850,000
        self.assertEqual(get(r, "10", "14", "18", "19", "20", "21", "22", "23"), [D(v) for v in (4850000, 1515000, 500000, 3395000, 3335000, 4350000, 3850000, 3335000)])
        # 3,335,000 x .75 = 2,501,250 less 10,000 = 2,491,250 x .0075 = 18,684.375
        self.assertEqual(get(r, "26", "27", "28", "29", "31", "35", "payment_due"), [D("0.7500"), D(2501250), D(10000), D(2491250), D("18684.38"), D("18584.13"), D("18584.13")])

    def test_payment_floor_and_short_period(self):
        r = compute_tx_05_158(revenue={"1": "2470000"}, receipts={"24": "1", "25": "1"}, reviewed=True)
        self.assertEqual(get(r, "23", "31", "payment_due"), [D(1470000), D(11025), D(0)])
        r = compute_tx_05_158(revenue={"1": "2000000"}, wages=[{"person": "A", "wages": "400000"}], receipts={"24": "1", "25": "1"}, period_days=73, reviewed=True)
        self.assertEqual(get(r, "annualized_revenue", "15", "23", "payment_due"), [D(10000000), D(90000), D(1000000), D(7500)])

    def test_ez(self):
        r = compute_tx_05_169(revenue={"1": "10000000"}, receipts={"24": "1", "25": "2"}, reviewed=True)
        self.assertEqual(get(r, "14", "17", "payment_due"), [D(5000000), D(16550), D(16550)])
        self.assertEqual(compute_tx_05_169(revenue={"1": "3000000"}, receipts={"24": "1", "25": "20"}, reviewed=True)["payment_due"], 0)   # 496.50 is under 1,000

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(rate_class="x"), dict(period_days=0), dict(revenue={"1": "-1"}), dict(cost_of_goods={"overhead_allocable": "5"}), dict(credits="5"), dict(solar_cost="5"),
                    dict(relocation_cost="5", deduction_criteria_met=True), dict(receipts={"24": "5"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_tx_05_158(**{**dict(reviewed=True), **bad})
        for bad in (dict(reviewed=False), dict(revenue={"1": "20000001"}, receipts={"24": "1", "25": "1"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_tx_05_169(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
