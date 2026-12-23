"""Hand-worked cases for Massachusetts Forms 355, 355S and 3 (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ma_business import compute_ma3, compute_ma355, compute_ma355s

get = lambda r, *k: [r[x] for x in k]
HALF = {"3a": {"ma": "300000"}, "3b": {"ma": "100000", "worldwide": "800000"}, "1a": {"ma": "1", "worldwide": "4"}}


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_ma355, compute_ma355s, compute_ma3):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_355_tangible(self):
        r = compute_ma355(income={"4": "100000", "8": "10000", "15": "20000"}, dividends={"1": "10000", "4": "2000"}, schedule_f=HALF,
                          capital_assets={"1a": {"cost": "500000", "depreciation": "100000"}, "1f": {"cost": "300000", "depreciation": "100000"}}, balance_sheet={"16": "50000", "2a": "100000", "2b": "10000"},
                          excise={"15": "5000", "22": "100"}, reviewed=True)
        # B: total 760,000 less 400,000 = 360,000 x .5 = 180,000; untaxed 310,000 / 180,000 = 1.722222, so Schedule C: 710,000 - 410,000 = 300,000 x .0026 = 780
        self.assertEqual(get(r["schedule_b"], "7", "14", "15"), [D(310000), D(180000), D("1.722222")])
        self.assertEqual(r["schedule_c"]["4"], 300000)
        # E: 110,000 - 2,000 - 7,600 = 100,400 x .5 = 50,200 x 8% = 4,016
        self.assertEqual(get(r["schedule_e"], "15", "16", "19", "27"), [D(2000), D(7600), D(100400), D(50200)])
        self.assertEqual(get(r, "1", "2", "3", "6", "11", "20", "21", "23", "24"), [D(v) for v in (780, 0, 4016, 4796, 4796, 5000, 204, 104, 0)])

    def test_355_net_worth_and_minimum(self):
        r = compute_ma355(balance_sheet={"16": "900000", "12a": "100000", "21": "200000", "27": "800000"}, months=6, reviewed=True)
        # net worth 1,000,000 - 200,000 - 100,000 = 700,000, half a year 350,000 x .0026 = 910
        self.assertEqual(get(r["schedule_d"], "7", "10"), [D(300000), D(700000)])
        self.assertEqual(get(r, "2_base", "2", "11"), [D(350000), D(910), D(910)])
        self.assertEqual(r["schedule_a"]["out_of_balance"], 0)
        self.assertEqual(compute_ma355(income={"4": "-5000"}, reviewed=True)["27"], 456)
        self.assertEqual(compute_ma355(income={"4": "-5000"}, reviewed=True)["schedule_e"]["28"], 5000)

    def test_355s_receipt_steps(self):
        for receipts, months, tax in (("5999999", 12, 0), ("6000000", 12, 2000), ("8999999", 12, 2000), ("9000000", 12, 3000), ("3000000", 6, 2000), ("4500000", 6, 3000)):
            r = compute_ma355s(receipts={"1": receipts}, income={"4": "100000"}, months=months, reviewed=True)
            self.assertEqual((r["6"], r["14"]), (tax, max(tax, 456)), receipts)
        r = compute_ma355s(receipts={"1": "5000000", "15": "1500000"}, income={"4": "100000"}, excise_s={"3": "1000", "18": "500"}, reviewed=True)
        self.assertEqual(get(r, "4", "3", "9", "27", "30"), [D(6500000), D(80), D(2080), D(1580), D(1580)])

    def test_no_sales_factor(self):
        r = compute_ma355(income={"4": "100000"}, schedule_f={"1a": {"ma": "1", "worldwide": "2"}, "2a": {"ma": "1", "worldwide": "4"}}, sales_factor_inapplicable=True, reviewed=True)
        self.assertEqual((r["schedule_f"]["5"], r["3_base"]), (D("0.375"), 37500))

    def test_form_3(self):
        r = compute_ma3(lines={"13": "50000", "15": "3000", "17": "1000", "19": "-500", "21": "-4000", "27": "900", "28": "300"}, schedule_f=HALF, reviewed=True)
        self.assertEqual(get(r, "16", "18", "20", "23", "6", "46"), [D(53000), D(52000), D(51500), D(-4000), D("0.5"), D("0.5")])

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(months=0), dict(income={"99": "1"}), dict(income={"26": "1"}), dict(dividends={"4": "1"}), dict(capital_assets={"1b": {"cost": "5", "depreciation": "1"}}),
                    dict(capital_assets={"9": {}}), dict(schedule_f={"9": {}}), dict(schedule_f={"3a": {"ma": "1", "worldwide": "1"}}), dict(schedule_f={"1a": {"ma": "1", "worldwide": "1"}}),
                    dict(sales_factor_inapplicable=True), dict(excise={"7": "5"}), dict(excise={"22": "5"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_ma355(**{**dict(reviewed=True), **bad})
        for f, bad in ((compute_ma355s, dict(reviewed=False)), (compute_ma355s, dict(excise_s={"10": "5"})), (compute_ma3, dict(reviewed=False)), (compute_ma3, dict(lines={"28": "5"}))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
