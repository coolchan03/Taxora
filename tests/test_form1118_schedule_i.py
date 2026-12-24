"""Schedule I (Form 1118) Rev. 12-2021, reduction of foreign oil and gas taxes. Synthetic values, hand-checked.
Source: f1118s1.pdf Parts I-III and the instructions printed on it."""
import unittest
from decimal import Decimal as D

from taxora.form1118 import compute
from taxora.form1118_schedule_i import schedule_i
from tests.test_form1118 import category, request


def row(**kw):
    r = {"id": "98-0000001", "country": "NO", "2": "10000", "3": "0", "4": "0", "5": "0", "7": "1000", "8": "0",
         "11": "3000", "12": "0"}
    r.update(kw)
    return r


class ScheduleITests(unittest.TestCase):
    def test_reduction(self):
        # Column 10 = 9,000; line 2 = 21% = 1,890; line 3 = 3,000; line 4 = 1,110.
        r = schedule_i(rows=[row()], reviewed=True)
        self.assertEqual((r["part2"]["2"], r["part2"]["4"], r["part3"]["3"]), (D("1890.00"), D("1110.00"), D("0.00")))

    def test_loss_country_offsets_and_carryover(self):
        # 9,000 - 2,000 = 7,000; line 2 = 1,470; taxes 1,000: Part III line 1 = 470, carryover 500 -> line 3 = 470.
        r = schedule_i(rows=[row(**{"11": "1000"}), row(country="GB", **{"2": "0", "7": "2000", "11": "0"})],
                       carryover="500", reviewed=True)
        self.assertEqual((r["part2"]["1"], r["part2"]["4"], r["part3"]["1"], r["part3"]["3"]),
                         (D("7000.00"), D("0.00"), D("470.00"), D("470.00")))

    def test_wired_into_form1118(self):
        cat = category(schedule_i={"rows": [row()]}, schedule_g={"B": "1110"}, schedule_g_reductions="1110")
        self.assertEqual(compute(request([cat]))["categories"][0]["line3"], D("1110.00"))
        with self.assertRaises(ValueError):
            compute(request([category(schedule_i={"rows": [row()]}, schedule_g={"B": "1000"},
                                      schedule_g_reductions="1000")]))
        with self.assertRaises(ValueError):  # Part III line 3 belongs on line 5
            compute(request([category(schedule_i={"rows": [row(**{"11": "1000"})], "carryover": "500"},
                                      schedule_g={}, schedule_g_reductions="0")]))
        ok = category(schedule_i={"rows": [row(**{"11": "1000"})], "carryover": "500"}, schedule_g={},
                      schedule_g_reductions="0", carrybacks_carryovers="500")
        self.assertEqual(compute(request([ok]))["categories"][0]["line5"], D("500.00"))

    def test_refusals(self):
        for bad in ([], [{"id": "x"}], [row(**{"2": "-1"})]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                schedule_i(rows=bad, reviewed=True)
