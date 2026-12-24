"""Hand-worked cases for Louisiana Forms CIT-620 and IT-565 (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_la_business import compute_la565, compute_la620

get = lambda r, *k: [r[x] for x in k]
SALES = {"1A": {"total": "800000", "la": "200000"}, "1C": {"total": "200000", "la": "50000"}}                      # 25%


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_la620, compute_la565):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_620(self):
        d = {"1A": "1000000", "2": "400000", "11": "180000", "27A": "10000", "27F": "2000", "30A": "6000", "30F": "1000"}
        r = compute_la620(schedule_d=d, schedule_b=SALES, schedule_f={"1": "410000", "2a": "10000"}, loss_carryforward="60000", loss_tax_refund="10000",
                          credits_p1=[{"code": "100", "amount": "500"}], credits_p2=[{"code": "58F", "amount": "200"}], musical_production=[{"certificate": "123", "amount": "100"}],
                          transferable_p3=[{"code": "251", "certificate": "9", "amount": "300"}], credits_p4=[{"code": "50F", "amount": "50"}], lines_620={"10D": "1000", "13": "20"}, reviewed=True)
        # 600,000 - 180,000 - 20,000 = 400,000; less 8,000 = 392,000 x 25% = 98,000 + 5,000 = 103,000; loss 50,000 x 72% = 36,000
        self.assertEqual(get(r["schedule_f"], "3f", "4"), [D(20000), D(400000)])
        self.assertEqual(get(r["schedule_d"], "26", "28", "29", "31"), [D(v) for v in (400000, 392000, 98000, 103000)])
        self.assertEqual(get(r, "E", "1C", "1C1", "1D", "1E"), [D(v) for v in (25, 50000, 36000, 67000, 3685)])
        self.assertEqual(get(r, "4", "6", "9", "10F", "12", "17"), [D(v) for v in (3185, 2885, 2585, 1050, 1535, 1555)])
        self.assertEqual(r["schedule_rc_p2"]["1_code"], "58")

    def test_620_loss_limit_exclusion_and_election(self):
        r = compute_la620(schedule_d={"1A": "100000"}, resident_shares=1, total_shares=4, loss_carryforward="500000", reviewed=True)
        self.assertEqual(get(r, "1B", "1C1", "1D", "1E"), [D(v) for v in (25000, 72000, 3000, 165)])
        r = compute_la620(schedule_d={"1A": "100000"}, pass_through_election=True, lines_620={"10D": "4000", "20": "600"}, reviewed=True)
        self.assertEqual(get(r, "1E", "11", "18", "21"), [D(v) for v in (3000, 1000, 1000, 400)])
        self.assertIn("schedule_h1", r)
        r = compute_la620(schedule_d={"2": "4000"}, loss_carryforward="9", reviewed=True)
        self.assertEqual(get(r, "1D", "1C1", "1E"), [D(-4000), D(0), D(0)])
        r = compute_la620(schedule_d={"24": "0", "1A": "0"}, schedule_f={"1": "0"}, reviewed=True)
        self.assertEqual(r["schedule_f"]["3f"], 0)

    def test_oil_and_gas(self):
        r = compute_la620(schedule_d={"1A": "1000"}, schedule_b={**SALES, "2": {"total": "100", "la": "10"}}, oil_and_gas=True,
                          property_assets={"11": {"e1": "300", "e2": "500", "l1": "100", "l2": "300"}, "13": {"e1": "50", "e2": "50"}, "20": {"l2": "20"}, "1": {"e1": "5"}, "3": {"e1": "9"}}, reviewed=True)
        # 25 + 10 + 380/700 = 54.29 + 25 = 114.29 / 4 = 28.57
        self.assertEqual(get(r["schedule_c"], "10_e1", "23_l2", "23_e2", "24"), [D(-4), D(380), D(700), D("54.29")])
        self.assertEqual(get(r["schedule_b"], "5", "6"), [D("114.29"), D("28.57")])

    def test_565(self):
        g = {"1A": "500000", "9": "100000", "24E": "4000", "27E": "1000"}
        r = compute_la565(page1={"C": "350000"}, schedule_g=g, schedule_e={**SALES, "2": {"total": "100000", "la": "40000"}}, manufacturing_or_merchandising=True, schedule_d_565={"1": "340000", "2c": "10000"},
                          other_deductions=[{"description": "supplies", "amount": "50000"}], schedule_j={"1A": "500000", "9": "100000", "24E": "4000"}, schedule_i=SALES, schedule_h_565={"1": "350000"}, reviewed=True)
        # (25 + 40 + 25) / 3 = 30%; 346,000 x 30% = 103,800 + 1,000; corporate 346,000 x 25%
        self.assertEqual(get(r["schedule_e"], "6", "7"), [D(90), D(30)])
        self.assertEqual(get(r["schedule_g"], "21", "23", "25", "26", "28"), [D(v) for v in (50000, 350000, 346000, 103800, 104800)])
        self.assertEqual(r["schedule_j"]["28"], 86500)

    def test_refusals(self):
        for f, bad in ((compute_la620, dict(reviewed=False)), (compute_la620, dict(schedule_d={"3": "1"})), (compute_la620, dict(schedule_f={"1": "5"})), (compute_la620, dict(schedule_d={"27A": "1"})),
                       (compute_la620, dict(schedule_b={"2": {"total": "1"}})), (compute_la620, dict(resident_shares=2, total_shares=1)), (compute_la620, dict(resident_shares=1, total_shares=1, pass_through_election=True)),
                       (compute_la620, dict(lines_620={"20": "1"})), (compute_la620, dict(credits_p1=[{"amount": "1"}])), (compute_la620, dict(credits_p1=[{}] * 7)), (compute_la620, dict(schedule_b={"1A": {"total": "1", "la": "2"}})),
                       (compute_la620, dict(oil_and_gas=True, property_assets={"1": {"l1": "1"}})), (compute_la565, {}), (compute_la565, dict(schedule_g={"1A": "5"}, schedule_d_565={"1": "1"})),
                       (compute_la565, dict(schedule_g={"1A": "5"}, use_property_ratio=True)), (compute_la565, dict(schedule_g={"24A": "5"})), (compute_la565, dict(schedule_j={"24E": "5"}))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
