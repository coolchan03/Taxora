"""Hand-worked cases for North Dakota Forms 40, 58 and 60 (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_nd_business import compute_nd40, compute_nd58, compute_nd60

get = lambda r, *k: [r[x] for x in k]
ds = lambda *v: [D(str(x)) for x in v]
T = lambda total=0, nd=0: {"total": str(total), "north_dakota": str(nd)}
FACT = {"1": T(100000, 20000), "6": T(200000, 40000), "8": T(300000, 100000), "9": T(1000000), "10": T(0, 400000), "11": T(0, 50000)}      # .2, .333333, .45 -> .983333 / 3 = .327778
owner = lambda treatment, federal, **k: {"name": "Owner", "type": "I", "treatment": treatment, "percent": "25", "federal": str(federal), **k}


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_nd40, compute_nd58, compute_nd60):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_40(self):
        r = compute_nd40(lines_40={"1": "1000000", "7": "5000", "9": "10000", "10": "2000", "14": "1222", "21": "9000", "22": "100", "24a": "30", "24b": "20"}, factors=FACT,
                         schedule_sa={"3": "30000", "8": "5000", "10": "1000", "11": "26000", "12": "2000"}, losses=[{"year": "2023", "available": "20000"}, {"year": "2024", "available": "2000"}],
                         schedule_tc={"1": "2500", "15": "500"}, reviewed=True)
        self.assertEqual(get(r["schedule_fact"], "7_factor", "8_factor", "12_factor", "13", "14"), ds("0.2", "0.333333", "0.45", "0.983333", "0.327778"))
        # 1,000,000 x .327778 = 327,778 + 5,000 - 12,000 - 22,000 = 298,778 + 1,222 = 300,000; 1,240 + 4.31% x 250,000 = 12,015
        self.assertEqual(get(r, "2", "3", "4", "6", "8", "11", "12", "13", "15", "16", "19", "20"), ds(30000, 30000, 1000000, 327778, 332778, 320778, 22000, 298778, 300000, 12015, 3000, 9015))
        self.assertEqual(get(r, "23", "24", "24c", "25", "25b"), ds(9100, 0, 30, 65, 65))

    def test_40_methods(self):
        r = compute_nd40(filing_method="combined", schedule_ww={"1": "90000", "2": "10000", "4": "5000", "5": "7000", "6": "-1000", "8": "2000", "9": "3000"}, factors={"9": T(1000), "10": T(0, 500)}, sales_factor_only=True, reviewed=True)
        # 80,000 + 5,000 + 6,000 + 2,000 - 3,000 = 90,000 x .5 = 45,000; 352.50 + 710 = 1,062.50
        self.assertEqual(get(r["page_4"], "WW3", "WW7", "WW10", "25"), ds(80000, 6000, 90000, 0))
        self.assertEqual(get(r, "1", "5", "15", "16", "24", "24c"), ds(90000, "0.5", 45000, 1063, 1063, 1063))
        self.assertEqual(r["schedule_fact"]["16"], D("0.5"))
        self.assertNotIn("14", r["schedule_fact"])
        r = compute_nd40(filing_method="waters_edge", schedule_we={"1": "10000", "2": "4000", "5": "1000", "6": "2000", "7": "3000", "10": "1000"}, reviewed=True)
        # 14,000 - 6,000 = 8,000 + 600 + 300 = 8,900; 125 + 3.5% 312
        self.assertEqual(get(r["schedule_we"], "8", "9", "11", "12"), ds(8000, 600, 300, 8900))
        self.assertEqual(get(r, "5", "16", "17", "18"), ds(1, 125, 312, 437))
        r = compute_nd40(lines_40={"1": "-5000", "14": "300", "21": "8"}, losses=[{"available": "9", "year": "2020"}], reviewed=True)
        self.assertEqual(get(r, "12", "13", "15", "16", "24", "25"), ds(0, -5000, 300, 4, 0, 0))      # $4 either way is below $5
        self.assertEqual(compute_nd40(lines_40={"1": "-5000"}, reviewed=True)["15"], -5000)

    def test_60(self):
        r = compute_nd60(factors=FACT, schedule_bg={"1": "50000", "2": "100000", "6": "90000"}, schedule_k60={"5": "750", "23a": "4000"},
                         shareholders=[owner("R", 40000), owner("W", 40000), owner("W", 3000), owner("P", 40000, pwa="100"), owner("C", 2000), owner("C", -100), owner("N", 10000, allocable="4000", us_interest="1000", nd_allocable="4000")],
                         lines_60={"5": "50", "6": "400", "12p": "5", "12i": "2"}, reviewed=True)
        # 150,000 x .327778 = 49,167 - 32,778 = 16,389 x 1.41% = 231
        self.assertEqual(get(r["page_2"], "BG3", "BG4", "BG5", "BG6", "BG7", "BG8"), ds(150000, "0.327778", 49167, 32778, 16389, 231))
        k = r["schedule_ks"]
        self.assertEqual(get(k, "a3", "b6", "b7", "c6", "c7", "d7", "e6", "e8", "f6", "f8", "g6"), ["code:I", *ds(13111, 328, 983, 0, 100, 656, 16, -33, 0, 5639)])
        self.assertNotIn("a6", k)
        self.assertEqual(get(k, "5", "6", "7", "8"), ds(134900, 33467, 428, 16))
        self.assertEqual(get(r, "1", "2", "3", "4", "7", "8", "11", "12", "13"), ds(231, 428, 16, 675, 450, 0, 225, 7, 232))
        r = compute_nd60(shareholders=[owner("R", 5)], lines_60={"6": "20", "9": "17"}, reviewed=True)
        self.assertEqual(get(r, "8", "10", "11"), ds(20, 0, 0))
        self.assertEqual(r["page_2"], {"14": D(1)})

    def test_58(self):
        r = compute_nd58(factors=FACT, schedule_k58={"26a": "30000", "26b": "30000", "26c": "9000"}, partners=[owner("C", 50000, guaranteed="20000", nd_guaranteed="9000"), owner("R", 50000)], lines_58={"5": "500", "8": "5"}, reviewed=True)
        # 30,000 x .327778 = 9,833 + 9,000 = 18,833 x 2.5% = 471
        self.assertEqual(get(r["schedule_kp"], "a6", "a8", "5", "6"), ds(18833, 471, 100000, 18833))
        self.assertEqual(get(r, "2", "3", "6", "7", "9", "10", "12"), ds(471, 471, 500, 29, 24, 0, 0))

    def test_refusals(self):
        one = [owner("R", 1)]
        cases = {compute_nd40: (dict(reviewed=False), dict(filing_method="b1"), dict(schedule_ww={"1": "1"}), dict(filing_method="combined"), dict(filing_method="combined", schedule_ww={"1": "1"}, lines_40={"1": "1"}),
                                dict(lines_40={"7": "1"}), dict(lines_40={"1": "-1", "9": "1"}), dict(schedule_tc={"1": "2501"}, lines_40={"1": "9999999"}), dict(schedule_tc={"1": "80"}, lines_40={"1": "10000"}),
                                dict(schedule_tc={"4": "1"}), dict(lines_40={"21": "10", "25a": "4"}), dict(lines_40={"21": "10", "25a": "11"}), dict(lines_40={"21": "10", "24b": "11"}), dict(sales_factor_only=True),
                                dict(sales_factor_only=True, factors=FACT), dict(factors={"9": T(1, 1)}), dict(factors={"11": T(1, 1)}), dict(factors={"1": T(1, 2)}), dict(factors={"1": T(0, 2)}), dict(factors={"1": T()}), dict(factors={"13": T(1)})),
                 compute_nd60: (dict(reviewed=False, shareholders=one), dict(), dict(shareholders=one * 8), dict(shareholders=[owner("X", 1)]), dict(shareholders=[owner("W", 1, pwa="1")]), dict(shareholders=[owner("R", 1, us_interest="1")]),
                                dict(shareholders=[{**owner("R", 1), "type": ""}]), dict(shareholders=[{**owner("R", 1), "percent": "101"}]), dict(shareholders=one, lines_60={"9": "1"})),
                 compute_nd58: (dict(reviewed=False, partners=one), dict(partners=one, schedule_k58={"26b": "1"}), dict(partners=one, schedule_k58={"26a": "1", "26c": "1"}))}
        for f, bad in cases.items():
            for b in bad:
                with self.assertRaises(ValueError, msg=str(b)):
                    f(**{**dict(reviewed=True), **b})


if __name__ == "__main__":
    unittest.main()
