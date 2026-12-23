"""Hand-worked cases for Minnesota Forms M4, M8 and M3 (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_mn_business import compute_m3, compute_m4, compute_m8, minimum_fee

get = lambda r, *k: [r[x] for x in k]


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (lambda: compute_m4(reviewed=True), lambda: compute_m8(reviewed=True), lambda: compute_m3(reviewed=True), lambda: minimum_fee(D(1))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_fee_table_edges(self):
        for value, fee in ((1249999, 0), (1250000, 260), (2509999, 260), (2510000, 750), (12539999, 750), (12540000, 2510), (25070000, 5020), (50139999, 5020), (50140000, 12540)):
            self.assertEqual(minimum_fee(D(value)), fee, value)

    def test_m4(self):
        r = compute_m4(income={"1a": "300000", "2a": "20000", "4a": "5000", "8": "15000"}, factors={"1": {"b1": "100000"}, "5": {"b1": "200000"}, "6": {"b1": "1000000"}}, sales_everywhere="3000000",
                       tax={"4a": {"b1": "15000"}, "6": {"b1": "10000"}, "14": {"b1": "1000"}}, dividends={"1": "30000", "5": "10000"}, payments={"10": "9000"}, reviewed=True)
        # 300,000 x .333333 = 99,999.90 -> 100,000 + 15,000 - 10,000; DIV 10,000 + 4,000 = 14,000 x .333333 = 4,667; 100,333 x 9.8% = 9,832.63 -> 9,833 - 1,000 + 260
        self.assertEqual(get(r["m4t"], "3_b1", "5_b1", "8_b1", "9_b1", "10_b1", "16_b1", "27_b1", "28"), [D(v) for v in (100000, 115000, 4667, 100333, 9833, 260, 9093, 9093)])
        self.assertNotIn("9_b2", r["m4a"])
        self.assertEqual(get(r, "13", "17", "18"), [D(93), D(93), D(0)])

    def test_m4_combined(self):
        r = compute_m4(income={"1a": "1000000"}, factors={"6": {"b1": "2500000", "b2": "1500000"}}, sales_everywhere="10000000", payments={"10": "50000", "19": "500", "14": "40"}, reviewed=True)
        # 250,000 and 150,000 x 9.8% = 24,500 + 260 and 14,700 + 260
        self.assertEqual(get(r["m4t"], "27_b1", "27_b2", "28"), [D(24760), D(14960), D(39720)])
        self.assertEqual(get(r, "18", "20", "17"), [D(10240), D(9740), D(0)])

    def test_m8_m3(self):
        a = {"1b": "500000", "2": "80000", "4": "300000", "5": "2000000", "5_total": "3000000"}
        r = compute_m8(apportionment=a, lines_m8={"1": "100", "4": "2000", "7": "900", "18": "1000"}, reviewed=True)
        self.assertEqual(get(r["apportionment"], "3", "5_c", "8", "9"), [D(580000), D("0.66667"), D(2880000), D(750)])
        self.assertEqual(get(r, "6", "13", "14", "20", "24"), [D(v) for v in (2850, 850, 2000, 1000, 1000)])     # credits limited to 100 + 750
        r = compute_m3(apportionment=a, lines_m3={"3": "2000", "15": "3000", "18": "50", "23": "100"}, reviewed=True)
        self.assertEqual(get(r, "1", "5", "17", "22", "24"), [D(v) for v in (750, 2750, 0, 200, 100)])
        self.assertEqual(compute_m3(apportionment=a, farm_partnership=True, reviewed=True)["1"], 0)

    def test_refusals(self):
        sales = dict(factors={"6": {"b1": "1"}}, sales_everywhere="1")
        for bad in (dict(reviewed=False), dict(income={"2i": "1"}), dict(income={"1a": "5"}), dict(factors={"6": {"b1": "5"}}, sales_everywhere="1"), dict(factors={"6": {"b9": "1"}}), dict(factors={"x": {}}),
                    dict(dividends={"5": "1"}), dict(payments={"19": "1"}), dict(income={"1a": "100"}, tax={"6": {"b1": "71"}}, **sales), dict(tax={"14": {"b1": "1"}}, **sales), dict(tax={"18": {"b1": "1"}}, **sales)):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_m4(**{**dict(reviewed=True), **bad})
        for f, k in ((compute_m8, "lines_m8"), (compute_m3, "lines_m3")):
            for bad in (dict(reviewed=False), {k: {"99": "1"}}, dict(apportionment={"5": "2", "5_total": "1"})):
                with self.assertRaises(ValueError, msg=str(bad)):
                    f(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
