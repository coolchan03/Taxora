"""Form 8995-A Schedule D (patrons of agricultural or horticultural cooperatives), 2025: patron reduction
carried to Form 8995-A line 14 (checklist 4.7). Source: references/federal/irs/2025/f8995ad--2025.pdf
(lines 2-6, Rev. 12-2022); f8995a--2025.pdf lines 14-15. Synthetic values."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from taxora.form8995a import form8995a, Form8995AError
from test_form8995a import trade, run


class ScheduleD(unittest.TestCase):
    def test_line6_is_smaller_of_9_percent_and_50_percent_wages(self):
        # line 2 = 10,000 -> line 3 = 900; line 4 = 2,000 -> line 5 = 1,000; line 6 = 900.
        r = run(trades=[trade("100000.00", w2="5000.00", patron_qbi="10000.00", patron_w2="2000.00")])
        d = r["schedule_d"][0]
        self.assertEqual((d["line3"], d["line5"], d["line6"]), ("900.00", "1000.00", "900.00"))

    def test_wage_limit_can_be_the_smaller(self):
        # line 2 = 10,000 -> 900; line 4 = 1,000 -> 500; line 6 = 500.
        r = run(trades=[trade("100000.00", w2="5000.00", patron_qbi="10000.00", patron_w2="1000.00")])
        self.assertEqual(r["schedule_d"][0]["line6"], "500.00")

    def test_patron_reduction_reduces_line15(self):
        # below threshold: line 13 = line 3 = 20,000; line 14 = 900; line 15 = 19,100.
        r = run(trades=[trade("100000.00", w2="5000.00", patron_qbi="10000.00", patron_w2="2000.00")])
        comp = r["components"][0]
        self.assertEqual((comp["13"], comp["14"], comp["15"]), ("20000.00", "900.00", "19100.00"))
        self.assertEqual(r["lines"]["16"], "19100.00")

    def test_no_patron_payments_leaves_line14_zero(self):
        r = run()
        self.assertEqual(r["components"][0]["14"], "0.00")

    def test_patron_qbi_above_trade_qbi_refused(self):
        with self.assertRaises(Form8995AError):
            run(trades=[trade("1000.00", patron_qbi="2000.00", patron_w2="0.00")])

    def test_patron_qbi_requires_w2_line4(self):
        with self.assertRaises(Form8995AError):
            run(trades=[trade("100000.00", patron_qbi="10000.00")])

    def test_patron_w2_above_trade_w2_refused(self):
        with self.assertRaises(Form8995AError):
            run(trades=[trade("100000.00", w2="100.00", patron_qbi="10000.00", patron_w2="200.00")])


if __name__ == "__main__":
    unittest.main()
