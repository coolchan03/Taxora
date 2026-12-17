"""Form 6252 (2025) and its routing to Form 4797 and Schedule D, hand-checked.

Source: printed 2025 Form 6252 and its instructions (pages 2-4): line 19 to at least 4 decimals,
line 26 routing (Form 4797 line 4 or 10, Schedule D), line 25 to Form 4797 line 15, line 33 =
lines 22 + 23. Schedule D lines 4 and 11 and Form 4797 lines 4, 9 and 18b per their 2025 forms.
"""
import unittest

from taxora.capital_leaves_1040 import capital_leaves
from taxora.form6252 import form6252
from taxora.individual_payroll import WorkpaperError

A = dict(kind="capital_long", year_of_sale=True, line5="100000", line8="40000", line11="5000", line21="20000")
B = dict(kind="business_long", year_of_sale=True, line5="200000", line6="150000", line8="140000",
         line9="40000", line11="10000", line12="30000", line21="5000")
E = dict(kind="business_short_or_ordinary", year_of_sale=True, line5="10000", line8="6000", line21="10000")


class Form6252Tests(unittest.TestCase):
    def test_year_of_sale_capital(self):
        l = form6252(**A)["lines"]
        self.assertEqual((l["13"], l["14"], l["18"], l["19"], l["22"], l["24"], l["26"]),
                         ("45000.00", "55000.00", "100000.00", "0.5500", "20000.00", "11000.00", "11000.00"))
        self.assertEqual(form6252(**A)["route"]["schedule_d_line11"], "11000.00")

    def test_mortgage_over_basis(self):
        r = form6252(**B)
        l = r["lines"]
        self.assertEqual((l["7"], l["10"], l["13"], l["14"], l["17"], l["18"], l["19"], l["20"], l["24"]),
                         ("50000.00", "100000.00", "140000.00", "60000.00", "10000.00", "60000.00", "1.0000",
                          "10000.00", "15000.00"))
        self.assertEqual(r["route"]["form4797_line4"], "15000.00")

    def test_later_year_rounds_line19_to_four_places(self):
        r = form6252(kind="capital_short", year_of_sale=False, line5="90000", line8="60000",
                     line21="10000", line23="20000")
        self.assertEqual((r["lines"]["19"], r["lines"]["20"], r["lines"]["24"]), ("0.3333", "0.00", "3333.00"))
        self.assertEqual(r["route"]["schedule_d_line4"], "3333.00")

    def test_related_party_second_disposition(self):
        r = form6252(**A, related_party={"second_disposition": True, "exception": None, "line30": "80000"})
        l = r["lines"]
        self.assertEqual((l["31"], l["32"], l["33"], l["34"], l["35"], l["37"]),
                         ("100000.00", "80000.00", "20000.00", "60000.00", "33000.00", "33000.00"))
        self.assertEqual(r["route"]["schedule_d_line11"], "44000.00")
        skipped = form6252(**A, related_party={"second_disposition": True, "exception": "29e"})
        self.assertEqual((skipped["route"]["schedule_d_line11"], "37" in skipped["lines"]), ("11000.00", False))

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            form6252(kind="capital_long", year_of_sale=True, line5="40000", line8="40000", line11="5000")
        with self.assertRaises(WorkpaperError):
            form6252(**dict(A, line25="12000"))
        with self.assertRaises(WorkpaperError):
            form6252(**dict(A, kind="gift"))

    def test_routing_into_4797_schedule_d_and_schedule1(self):
        r = capital_leaves(part1=[{"proceeds": "10000", "cost": "12000"}],
                           form6252=[form6252(**A), form6252(**B), form6252(**E)])
        f = r["form4797"]["lines"]
        # Form 4797: line 2 -2,000 + line 4 15,000 = line 7 13,000 = line 9; line 10 4,000 = line 18b.
        self.assertEqual((f["4"], f["7"], f["9"], f["10"], f["18b"]),
                         ("15000.00", "13000.00", "13000.00", "4000.00", "4000.00"))
        self.assertEqual(r["schedule_d"], {"line4": "0.00", "line11": "24000.00"})
        self.assertEqual(r["schedule1"], {"4": "4000.00"})
        self.assertEqual(r["unrecaptured_1250_inputs"]["form4797_line7"], "13000.00")


if __name__ == "__main__":
    unittest.main()
