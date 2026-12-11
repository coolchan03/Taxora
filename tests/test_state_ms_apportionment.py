"""Mississippi Form 83-125 apportionment (state item 2 draft). Hand traces in each test.
Source: references/state-local/US-MS/2025/83125258.pdf Parts I and II."""
import unittest
from taxora.state_ms_apportionment import apportionment, MsApportionmentError

BASE = dict(ms_property_begin="60", ms_property_end="140", ms_rental="0",
            everywhere_property_begin="300", everywhere_property_end="500", everywhere_rental="0",
            ms_payroll="50", everywhere_payroll="200", ms_sales="300", everywhere_sales="1000")


class Apportionment(unittest.TestCase):
    def test_factors_hand_trace(self):
        # property: MS avg (60+140)/2 = 100; everywhere avg (300+500)/2 = 400 -> 0.2500.
        # payroll 50/200 = 0.2500; sales 300/1000 = 0.3000.
        r = apportionment(method="sales_only", **BASE)
        self.assertEqual((r["property_factor"], r["payroll_factor"], r["sales_factor"]),
                         ("0.2500", "0.2500", "0.3000"))

    def test_sales_only_line4(self):
        self.assertEqual(apportionment(method="sales_only", **BASE)["ratio"], "0.3000")

    def test_retail_manufacturer_line5g(self):
        # line 5c = 0.25 + 0.25 = 0.5; 5d = 0.25; 5e = 0.30; 5f = 0.55; 5g = 0.275 -> 0.2750.
        self.assertEqual(apportionment(method="retail_manufacturer", **BASE)["ratio"], "0.2750")

    def test_wholesale_financial_line6e(self):
        # 6d = 0.25 + 0.25 + 0.30 = 0.80; 6e = 0.80 / 3 = 0.2667 (rounded to four places).
        self.assertEqual(apportionment(method="wholesale_financial", **BASE)["ratio"], "0.2667")

    def test_rental_property_multiplied_by_eight(self):
        # MS rental 1 -> 8 added to MS average 100 -> 108; property factor 108/400 = 0.2700.
        r = apportionment(method="sales_only", **{**BASE, "ms_rental": "1"})
        self.assertEqual(r["property_factor"], "0.2700")

    def test_special_formula_refused(self):
        with self.assertRaises(MsApportionmentError):
            apportionment(method="airline", **BASE)

    def test_zero_everywhere_refused(self):
        with self.assertRaises(MsApportionmentError):
            apportionment(method="sales_only", **{**BASE, "everywhere_sales": "0"})


if __name__ == "__main__":
    unittest.main()
