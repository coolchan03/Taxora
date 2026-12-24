"""Hand-worked cases for Hawaii Forms N-30, N-35 and N-20 (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_hi_business import compute_n20, compute_n30, compute_n35, corporation_tax

get = lambda r, *k: [r[x] for x in k]
want = lambda *v: [D(str(x)) for x in v]


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_n30, compute_n35, compute_n20):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_tax(self):
        self.assertEqual([corporation_tax(D(v)) for v in (-5, 25000, 100000, 200000)], want(0, 1100, 5150, 11550))

    def test_n30(self):
        r = compute_n30(lines_n30={"1a": "300000", "1b": "10000", "2": "90000", "3": "2000", "9": "60000", "12": "100", "14": "300", "16b": "7000", "17": "9", "20a": "0"},
                        dividends=[{"payer": "A", "bank": "1000", "all": "5000"}, {"payer": "B", "all": "6000"}], mutual_fund_dividends="500", short_term=[{"price": "1000", "cost": "3000"}],
                        long_term=[{"price": "30000", "cost": "12000"}], schedule_d={"14": "4000"}, schedule_j={"2b": "1500", "5": "11500", "6": "2000", "17": "50"}, loss_before_2018="5000", loss_after_2017="1000", reviewed=True)
        self.assertEqual(get(r["schedule_c"], "6", "7", "8", "9", "11"), want(11000, 1000, 10000, 3000, 3500))
        self.assertEqual(get(r["schedule_d"], "7", "15", "16", "17", "18"), want(-2000, 22000, 20000, 0, 20000))
        # 290,000 - 90,000 + 2,000 + 20,000 - 60,000 = 162,000 + 5,000 - 13,500 - 6,000 = 147,500; 127,500 at 6.4% less 1,250 + 800 = 7,710; all: 8,190
        self.assertEqual(get(r["schedule_j"], "1", "3", "4", "9", "11", "12", "14", "15a", "15b3", "15b3_gross", "15c", "15d", "16", "25"), want(162000, 5000, 167000, 6000, 19500, 147500, 127500, 800, 6910, 8160, 7710, 8190, 7710, 7760))
        self.assertEqual(get(r, "11", "13", "15", "16d", "18", "19"), want(7760, 7660, 7360, 7000, 369, 0))

    def test_n30_losses_and_refund(self):
        r = compute_n30(lines_n30={"3": "10000", "12": "900", "20a": "100"}, loss_after_2017="50000", reviewed=True)           # 80%: 2,000 left, tax 88
        self.assertEqual(get(r["schedule_j"], "9", "12", "16"), want(8000, 2000, 88))
        self.assertEqual(get(r, "13", "15", "18", "19", "20a", "20b"), want(-812, -812, 0, 812, 100, 712))
        r = compute_n30(lines_n30={"9": "10000"}, loss_after_2017="50000", reviewed=True)
        self.assertEqual(get(r["schedule_j"], "9", "12", "25"), want(0, -10000, 0))

    def test_n30_apportioned(self):
        r = compute_n30(lines_n30={"1a": "200000", "9": "50000"}, dividends=[{"all": "1000"}], schedule_j={"5": "1000"},
                        schedule_o={"4": "8000", "9": "300", "12": "2000", "20": "1000", "26": "5000", "31b": "1000", "32a": "2000"}, loss_after_2017="1000",
                        property_30={"land": {"begin_total": "300000", "end_total": "500000", "begin_hawaii": "100000", "end_hawaii": "100000"}, "rented": {"end_total": "100000", "end_hawaii": "25000"}},
                        payroll_30={"officers": {"total": "90000", "hawaii": "30000"}}, sales_30={"everywhere": "200000", "from_outside": "30000", "from_within": "20000"}, reviewed=True)
        p, o, j = r["schedule_p"], r["schedule_o"], r["schedule_j"]
        # 125,000 / 500,000 = 25%; 33.33333%; 25% -> 83.33333 / 3 = 27.77778
        self.assertEqual(get(p, "1a", "1b", "1_percent", "2_percent", "3_percent", "4", "5"), want(500000, 125000, "25", "33.33333", "25", "83.33333", "27.77778"))
        # 150,000 + 300 + 8,000 - 1,000 - 300 = 157,000 - 2,000 + 1,000 = 156,000 x 27.77778% = 43,333 + 3,000 = 46,333; contributions 2,222; loss 1,000
        self.assertEqual(get(o, "11", "23", "24", "25", "33", "34", "35", "36", "38"), want(157000, 156000, 43333, 38333, 3000, 46333, 2222, 1000, 43111))
        # 6,000 at 4% = 240 + 37,111 x 5.4% - 250 = 1,754 -> 1,994; all 43,111 x 5.4% - 250 = 2,078
        self.assertEqual(get(j, "12", "13", "14", "15b2", "15c", "15d", "16"), want(43111, 6000, 37111, 1754, 1994, 2078, 1994))
        self.assertNotIn("2b", j)

    def test_n35(self):
        r = compute_n35(lines_n35={"1a": "100000", "5": "1000", "8": "20000", "23b": "3000", "26a": "500"}, goods={"1": "5000", "2": "30000", "7": "5000"}, electing_members_income="20000",
                        schedule_k35={"3a": {"hawaii": "500", "elsewhere": "0"}, "3b": {"hawaii": "100"}, "11": {"hawaii": "50"}, "16h": {"hawaii": "9"}}, sales_hawaii="3", sales_everywhere="4", payroll_hawaii="1", payroll_everywhere="4", reviewed=True)
        self.assertEqual(get(r, "2", "3", "6", "20", "21", "22f", "22g", "25", "26b", "27"), want(30000, 70000, 71000, 20000, 51000, 1800, 1800, 1200, 700, 0))
        self.assertEqual(get(r["schedule_o"], "2", "3", "4"), want("50", 25500, 25500))
        self.assertEqual(get(r["schedule_k"], "1_hawaii", "3c_hawaii", "23_hawaii", "23_elsewhere"), want(25500, 400, 25850, 25500))
        r = compute_n35(lines_n35={"1a": "100"}, reviewed=True)
        self.assertEqual(r["schedule_k"]["1_hawaii"], 100)
        self.assertNotIn("schedule_o", r)

    def test_n20(self):
        r = compute_n20(lines_n20={"1a": "100000", "6": "-2000", "9": "40000", "11a": "3000", "11b": "-1000", "14c": "500", "18": "700", "21": "10"}, schedule_k20={"4": {"everywhere": "1000"}, "15": {"everywhere": "100"}},
                        property_values={"other": {"end_total": "200", "end_hawaii": "50"}, "leasehold": {"end_total": "100", "end_hawaii": "50"}}, reviewed=True)
        # 100,000 - 2,000 - 40,000 = 58,000; + 2,000 - (-2,000 + 500) = 61,500; 75 / 200 = 37.5%
        self.assertEqual(get(r, "8", "10", "12", "13", "14a", "15", "16", "19", "24"), want(98000, 58000, 2000, 60000, -2000, -1500, 61500, 700, 710))
        self.assertEqual(get(r["schedule_p"], "1_a", "1_b", "2", "8"), want(75, 200, "37.5", "37.5"))
        self.assertEqual(get(r["schedule_k"], "1_hawaii", "1_everywhere", "33a"), want(23063, 61500, 62400))

    def test_refusals(self):
        for f, bad in ((compute_n30, dict(reviewed=False)), (compute_n30, dict(dividends=[{"bank": "2", "all": "1"}])), (compute_n30, dict(dividends=[{}] * 3)), (compute_n30, dict(short_term=[{}] * 12)),
                       (compute_n30, dict(schedule_o={"4": "1"})), (compute_n30, dict(sales_30={"everywhere": "1"}, schedule_j={"2b": "1"})), (compute_n30, dict(sales_30={"from_within": "1"})), (compute_n30, dict(lines_n30={"14": "1"})),
                       (compute_n30, dict(lines_n30={"20a": "1"})), (compute_n35, dict(goods={"7": "1"})), (compute_n35, dict(schedule_k35={"16a": {"elsewhere": "1"}})), (compute_n35, dict(schedule_k35={"99": {}})),
                       (compute_n35, dict(property_values={"rented": {"begin_total": "1"}})), (compute_n35, dict(sales_hawaii="2", sales_everywhere="1")), (compute_n20, dict(schedule_k20={"16": {"everywhere": "1"}})), (compute_n20, dict(lines_n20={"23a": "1"}))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
