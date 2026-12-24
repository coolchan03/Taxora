"""Hand-worked cases for Arkansas Forms AR1100CT, AR1100S, AR1050 and AR1100PET (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ar_business import compute_ar1050, compute_ar1100ct, compute_ar1100pet, compute_ar1100s, corporation_tax

get = lambda r, *k: [r[x] for x in k]
ds = lambda *v: [D(str(x)) for x in v]
T = lambda total=0, arkansas=0: {"total": str(total), "arkansas": str(arkansas)}
ALL = (compute_ar1100ct, compute_ar1100s, compute_ar1050, compute_ar1100pet)
SALES = {"a": T(200000, 200000), "c": T(100000), "j": T(700000)}      # 200,000 + 71,420 of 1,000,000 = 27.142%


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in ALL:
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)
            with self.assertRaisesRegex(ValueError, "not active"):
                corporation_tax(D(1))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_table(self):
        # rows copied from the printed Corporation Income Tax Table
        for income, tax in ((-5, 0), (99, 0), (100, 1), (200, 3), (2999, 30), (3000, 31), (3150, 33), (5999, 89), (6000, 92), (6100, 95), (9999, 209), (10000, 212), (10899, 236), (10900, 240), (11000, 240), (100000, 4067)):
            self.assertEqual(corporation_tax(D(income)), tax, income)

    def test_ct_arkansas_only(self):
        r = compute_ar1100ct(lines_ct={"1": "500000", "2": "200000", "6": "5000", "13": "100000"}, reconciliation={"A1": "3000", "A2": "500", "A3": "1000", "B1": "9000", "B3": "2000", "C1": "40000", "C2": "10000",
                             "C5": "30000", "C8": "4000", "C10": "4000"}, losses=[{"year": "12/31/2022", "loss": "20000", "claimed": "5000"}, {"year": "12/31/2023", "loss": "8000"}],
                             credits=[{"code": "0004", "amount": "1000"}], schedule_b={"5": "9000", "10": "500", "15": "7"}, reviewed=True)
        self.assertEqual(get(r["ar1100rec"], "A4", "B4", "C3", "C9", "C11"), ds(2500, 7000, 50000, 24000, 20000))
        self.assertEqual(get(r, "3", "11", "26", "27", "28", "29"), ds(300000, 307500, 127000, 180500, 23000, 157500))
        # 240 + 4.3% x 146,500 = 6,539.50, rounded up
        self.assertEqual(get(r["page_2"], "B2", "B3", "B4", "B9", "B12", "B13", "B17"), ds(6540, 1000, 5540, 3460, 2960, 0, 7))
        self.assertEqual((r["30"], r["31"]), (2960, 0))
        self.assertEqual(get(r["ar1100nol"], "2_available", "2_used", "3_used", "3_next", "available", "current_claimed", "next"), ds(15000, 15000, 8000, 0, 23000, 23000, 0))

    def test_ct_multistate_and_loss_year(self):
        r = compute_ar1100ct(schedule_a={"A1": "100000", "A2": "20000", "A3": "10000", "C2": "144"}, sales=SALES, losses=[{"year": "2023", "loss": "40000"}], reviewed=True)
        # 110,000 x 27.142% = 29,856 + 144 = 30,000, all covered by the loss
        self.assertEqual(get(r["page_2"], "c_arkansas", "k_arkansas", "k_total", "k", "5", "C1", "C3", "C4", "B2"), ds(71420, 271420, 1000000, "27.142", "27.142", 29856, 30000, 0, 0))
        self.assertEqual(r["ar1100nol"]["next"], 10000)
        r = compute_ar1100ct(schedule_a={"A1": "-100000"}, special_percentage="50", losses=[{"year": "2023", "loss": "300"}], loss_addback={"2a": "20000"}, reviewed=True)
        self.assertEqual(get(r["ar1100nol"], "1", "2i", "3", "4", "5", "current_next", "next", "current_claimed"), ds(-50000, 20000, 50, 10000, -40000, 40000, 40300, 0))
        self.assertEqual(r["29"], -50000)
        rows = [{"year": str(y), "loss": "100"} for y in range(2015, 2025)]
        r = compute_ar1100ct(lines_ct={"1": "50"}, losses=rows, reviewed=True)["ar1100nol"]
        self.assertEqual(get(r, "1_used", "2_next", "next"), ds(50, 100, 900))      # the oldest row expires and carries nothing
        self.assertNotIn("1_next", r)

    def test_s(self):
        r = compute_ar1100s(lines_s={"7": T(100000), "13": T(40000)}, sales=SALES, gains_tax={"a_income": "20000", "a_gain": "200000", "b_income": "9000", "b_gain": "50000", "b_deduction": "1000"},
                            lines_s_tax={"28": "10", "31": "2000", "36": "100"}, reviewed=True)
        # gain 200,000 x 27.142% = 54,284 - 25,000 = 29,284 x 4.3% = 1,259; tax on 20,000 = 627; built-in 9,000 - 1,000 = 8,000 x 4.3% = 344
        self.assertEqual(get(r["page_2"], "DA2", "DA3", "DA5", "DA6", "DA7", "DB2", "DB3", "DB5", "DB6", "C3"), ds(627, 54284, 29284, 1259, 627, 13571, 9000, 8000, 344, 16285))
        self.assertEqual(get(r, "27_total", "27_arkansas", "29", "30", "34", "35", "37"), ds(60000, 16285, 971, 981, 0, 1019, 919))
        r = compute_ar1100s(lines_s={"7": T(9, 9), "8": T(4, 4)}, lines_s_tax={"33": "-5"}, reviewed=True)
        self.assertEqual(get(r, "27_total", "27_arkansas", "34"), ds(5, 5, 5))
        self.assertNotIn("page_2", r)

    def test_1050(self):
        r = compute_ar1050(lines_1050={"4": T(90000), "8": T(-1000), "13": T(9000)}, goods={"1": "5000", "2": "20000", "6": "6000"}, schedule_a={"C2": "-286"}, sales=SALES,
                           schedule_k={"1": T(61000, 16271), "9": T(-500, -500), "11": T(300, 300), "13": T(9000, 9000)}, reviewed=True)
        # (90,000 - 19,000 - 1,000 - 9,000) = 61,000 x 27.142% = 16,557 - 286
        self.assertEqual(get(r, "5_total", "11_total", "24_total", "24_arkansas"), ds(19000, 70000, 61000, 16271))
        self.assertEqual(get(r["schedule_k"], "19_total", "19_arkansas"), ds(60200, 15471))
        r = compute_ar1050(lines_1050={"4": T(5, 5)}, reviewed=True)
        self.assertEqual(r["24_arkansas"], 5)
        self.assertNotIn("schedule_a", r)

    def test_pet(self):
        r = compute_ar1100pet(schedule_k={"1": T(100000, 100000), "7": T(-1000, -1000), "8": T(21000, 21000), "9": T(-2000, -2000), "11": T(8000, 8000)}, losses=[{"year": "2024", "loss": "10000"}],
                              credits=[{"code": "0004", "amount": "510"}], lines_pet={"6": "10", "10": "3000", "13": "-100", "19": "40"}, reviewed=True)
        # 100,000 - 2,000 - 8,000 = 90,000 - 10,000 = 80,000 x 3.9% = 3,120; gains 20,000 x 1.95% = 390
        self.assertEqual(get(r["schedule_k"], "19_arkansas", "20_arkansas", "21_arkansas", "22_arkansas"), ds(90000, 10000, 80000, 20000))
        self.assertEqual(get(r, "1", "2", "3", "4", "5", "9", "14", "17", "21"), ds(80000, 3120, 20000, 390, 3510, 3010, 0, 110, 150))
        r = compute_ar1100pet(schedule_a={"A1": "100000"}, sales=SALES, capital_gains={"A1": "100000", "A4": "-142", "A5": "7000"}, gains_tax={"b_income": "9000", "b_gain": "50000"},
                              lines_pet={"10": "9999", "15": "9"}, reviewed=True)
        # 27,142 x 3.9% = 1,058.54; gains 27,142 - 142 - 7,000 = 20,000 x 1.95% = 390; built-in 9,000 x 4.3% = 387
        self.assertEqual(get(r, "1", "2", "3", "4", "7", "9", "14", "16"), ds(27142, 1059, 20000, 390, 387, 1836, 8163, 8154))
        self.assertEqual(get(r["page_3"], "DA2", "DA3", "DA6", "DC6"), ds("27.142", 27142, 20000, 387))

    def test_refusals(self):
        many = [{"year": "x", "loss": "1"}] * 11
        cases = {compute_ar1100ct: (dict(reviewed=False), dict(lines_ct={"5": "1"}, reconciliation={"A1": "1"}), dict(lines_ct={"1": "1"}, sales=SALES), dict(schedule_a={"A1": "1"}), dict(special_percentage="101"),
                                    dict(sales={"c": T(5, 1)}), dict(sales={"a": T(1, 2)}), dict(sales={"z": T(1)}), dict(sales={"a": {"x": "1"}}), dict(losses=many), dict(losses=[{"year": "1", "loss": "1", "claimed": "2"}]),
                                    dict(credits=[{"code": "1", "amount": "1"}]), dict(credits=[{"amount": "1"}]), dict(credits=[{}] * 6), dict(schedule_b={"10": "1"}), dict(reconciliation={"A3": "1"}),
                                    dict(loss_addback={"2a": "1"}), dict(lines_ct={"99": "1"})),
                 compute_ar1100s: (dict(reviewed=False), dict(schedule_a={"A1": "1"}), dict(lines_s={"7": T(1, 1)}, sales=SALES), dict(lines_s_tax={"36": "1"})),
                 compute_ar1050: (dict(reviewed=False), dict(schedule_a={"A1": "1"}), dict(lines_1050={"5": T(1)}, goods={"1": "1"}), dict(goods={"6": "1"}), dict(lines_1050={"4": T(1, 1)}, sales=SALES), dict(schedule_a={"A2": "1"})),
                 compute_ar1100pet: (dict(reviewed=False), dict(capital_gains={"A1": "1"}), dict(lines_pet={"15": "1"}), dict(credits=[{"code": "1", "amount": "1"}]))}
        for f, bad in cases.items():
            for b in bad:
                with self.assertRaises(ValueError, msg=str(b)):
                    f(**{**dict(reviewed=True), **b})


if __name__ == "__main__":
    unittest.main()
