"""Hand-worked checks of the Delaware business returns."""
import unittest
from decimal import Decimal as D

from taxora import state_de_business as s
from test_state_mo_schedules import keys as run


class DelawareBusinessTests(unittest.TestCase):
    def test_cit_tax(self):
        r = run(s.compute_cit_tax, line_1=100000, line_i1b=2000, line_a1=5000, line_14=61, line_16=9000, line_22c=20)
        # 100,000 - 2,000 + 5,000 = 103,000 x 8.7% = 8,961.
        self.assertEqual([r[k] for k in ("s2", "3", "5", "12", "13", "15", "22a", "22b")], [2000, 98000, 103000, 103000, 8961, 8900, 100, 80])
        # 100,000 - 10,000 nonapportionable = 90,000 x 33.333333% = 30,000; + 4,000 Delaware = 34,000 x 8.7% = 2,958.
        r = run(s.compute_cit_tax, line_1=100000, line_n1a=5000, line_n1b=6000, line_n7a=1000, line_g1a=1, line_g1b=3, line_p1a=10, line_p1b=20,
                line_w1a=9, line_w1b=9, line_w2a=4, line_w2b=4, income_from_other_states=True)
        self.assertEqual([r[k] for k in ("6", "7", "8", "9", "10", "11", "13", "p6a", "w3a")], [10000, 90000, D("33.333333"), 30000, 4000, 34000, 2958, 15, 5])
        # Interest from other states 400 is added back and allocated: 100 to Delaware.
        r = run(s.compute_cit_tax, line_i1d=400, line_n5a=100, line_g1b=5, income_from_other_states=True)
        self.assertEqual([r[k] for k in ("a3", "5", "n5b", "n5c", "6", "7", "10", "12")], [400, 400, 300, 400, 400, 0, 100, 100])
        self.assertEqual(run(s.compute_cit_tax, line_1=-5)["13"], 0)

    def test_s_corporation(self):
        r = run(s.compute_sct_ssa, line_1=60000, line_a6=500, line_b6=100, line_a14=200, line_b14=50, delaware_percent="50")
        self.assertEqual([r[k] for k in ("3", "a13", "b13", "a20", "b20")], [30000, 60500, 30100, 60300, 30050])
        # 30,050 - 50 = 30,000 x 40% = 12,000 x 6.6% = 792.
        r = run(s.compute_sct_rtn, line_1=30050, line_2a=50, line_9=700, line_11=2, nonresident_stock_percent="40")
        self.assertEqual([r[k] for k in ("5", "7", "8", "13", "14")], [30000, 12000, 792, 702, 90])
        # Property 50%, no wages, receipts 25%: the average of two is 37.5%.
        r = run(s.compute_sct_rtn, line_p1a=100, line_p1b=100, line_p1c=200, line_p1d=200, line_g2a=1, line_g2b=4, income_from_other_states=True)
        self.assertEqual([r[k] for k in ("q1", "q2", "q3", "d7", "d8")], [50, 0, 25, 75, D("37.5")])
        r = run(s.compute_sct_ssr, line_x1=900, line_x4=100, line_x12=50, line_x26=60, delaware_resident=False)
        self.assertEqual((r["b11"], r["b17"], r["b18"], r["b26"], "a1" in r), (1000, 50, 950, 60, False))
        self.assertNotIn("a26", run(s.compute_sct_ssr, line_x1=5))

    def test_partnership(self):
        r = run(s.compute_prt_rtn, line_1=1000, line_a8=50, line_a12=-20, line_12b=5)
        self.assertEqual([r[k] for k in ("2", "b4", "b8", "a15", "b15")], [100, 1000, 50, 1030, 1030])
        r = run(s.compute_prt_rtn, line_1=1000, line_a8=50, line_w8a=1, line_w8b=3, line_g9a=2, line_g9b=2, line_g10b=1, line_p1c=9, income_from_other_states=True)
        # Wages 33.333333%, receipts 66.666666%, property 0% of an average of 5: 99.999999 / 3.
        self.assertEqual([r[k] for k in ("d12b", "q12", "q13", "q14", "d15", "d16", "3", "b15")],
                         [5, 0, D("33.333333"), D("66.666666"), D("99.999999"), D("33.333333"), 333, 333])

    def test_refusals(self):
        for function, values, words in (
            (s.compute_cit_tax, {"line_s6": 5001}, "limited to"),
            (s.compute_cit_tax, {"line_g1a": 5}, "Schedules 2 and 3"),
            (s.compute_cit_tax, {"income_from_other_states": True}, "needs gross receipts"),
            (s.compute_cit_tax, {"income_from_other_states": True, "line_n5a": 5}, "columns 4 and 5"),
            (s.compute_cit_tax, {"income_from_other_states": True, "line_p4a": 5}, "owned and rented"),
            (s.compute_cit_tax, {"income_from_other_states": True, "line_w2a": 5}, "all wages"),
            (s.compute_cit_tax, {"income_from_other_states": True, "line_g1a": 5}, "receipts everywhere"),
            (s.compute_cit_tax, {"line_22c": 5}, "line 22a"),
            (s.compute_sct_ssa, {"delaware_percent": "101"}, "between 0 and 100"),
            (s.compute_sct_rtn, {"line_11": 5}, "line 8"),
            (s.compute_sct_rtn, {"line_w1a": 5}, "Schedule 1 is only"),
            (s.compute_sct_rtn, {"income_from_other_states": True}, "needs property, wages"),
            (s.compute_sct_rtn, {"income_from_other_states": True, "line_w1a": 5}, "Delaware factor"),
            (s.compute_sct_ssr, {"line_x26": 5}, "nonresident shareholder"),
            (s.compute_prt_rtn, {"line_w8a": 5}, "Schedule 2 is only"),
            (s.compute_prt_rtn, {"line_a8": 5, "line_b8": 4}, "both columns are the same"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
