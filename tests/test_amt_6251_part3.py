"""Form 6251 Part III, tax computation using maximum capital gains rates, 2025 (checklist 4.5).
Source: references/federal/irs/2025/f6251--2025.pdf page 2 (lines 12-40, captions and thresholds
$239,100 / $119,550, lines 19, 25 amounts). Synthetic values; hand arithmetic in each test."""
import unittest
from taxora.amt_6251 import amt_2025, AmtError


def run(capital_inputs=None, net_cg="10000.00", qd="0.00", status="single", agi="100000.00"):
    return amt_2025(filing_status=status, agi=agi, line14="0.00", sch1a37="0.00", salt_addback="0.00",
                    refund="0.00", nol="0.00", regular_tax="0.00", other_adjustments={},
                    net_capital_gain=net_cg, qualified_dividends=qd, capital_inputs=capital_inputs)


class Part3(unittest.TestCase):
    def test_no_schedule_d_worksheet_example(self):
        # line 4 = 100,000 -> line 5 = 88,100 -> line 6 = 11,900 (<= 239,100: 26% regular path not used).
        # line 13 = 10,000, line 14 = 0 -> line 15 = 10,000, line 16 = 10,000, line 17 = 1,900.
        # line 18 = 26% x 1,900 = 494.00; line 19 = 48,350, line 20 = 10,000, line 21 = 38,350.
        # line 22 = 10,000, line 23 = 10,000 (0%), line 24 = 0; line 29 = 533,400 - 48,350 = 485,050;
        # line 30 = 0; line 32 = 10,000 != line 12, so line 33 = 0, line 34 = 0, lines 35-37 skipped.
        # line 38 = 494.00; line 39 = 26% x 11,900 = 3,094.00; line 40 = 494.00.
        r = run(capital_inputs={"line13": "10000.00", "line14": "0.00", "line20": "10000.00",
                                "line27": "10000.00"})
        self.assertEqual(r["part3"]["40"], "494.00")
        self.assertEqual(r["line9"], "494.00")
        self.assertEqual((r["part3"]["17"], r["part3"]["18"]), ("1900.00", "494.00"))

    def test_schedule_d_worksheet_cap_applies_to_line15(self):
        # line 14 = 2,000 -> line 15 = min(10,000 + 2,000, line 10 cap 9,000) = 9,000.
        # line 16 = 9,000, line 17 = 2,900, line 18 = 754.00; line 22 = 10,000; line 23 = 10,000;
        # line 32 = 10,000 != 11,900; line 33 = 0; lines 35-36 = 0 (line 36 floored at 0 since 12 - 35 < 0).
        # line 40 = min(754.00 + 0, 3,094.00) = 754.00.
        r = run(capital_inputs={"line13": "10000.00", "line14": "2000.00", "line15_cap": "9000.00",
                                "line20": "10000.00", "line27": "10000.00"})
        self.assertEqual((r["part3"]["15"], r["part3"]["16"], r["part3"]["18"]), ("9000.00", "9000.00", "754.00"))
        self.assertEqual(r["part3"]["40"], "754.00")

    def test_qualified_dividends_also_trigger_part3(self):
        r = run(capital_inputs={"line13": "10000.00", "line14": "0.00", "line20": "10000.00",
                                "line27": "10000.00"}, net_cg="0.00", qd="500.00")
        self.assertIn("part3", r)

    def test_part3_required_without_inputs(self):
        with self.assertRaises(AmtError):
            run(capital_inputs=None)

    def test_missing_line_input_refused(self):
        with self.assertRaises(AmtError):
            run(capital_inputs={"line13": "10000.00", "line14": "0.00", "line20": "10000.00"})

    def test_line15_cap_required_when_schedule_d_worksheet_used(self):
        with self.assertRaises(AmtError):
            run(capital_inputs={"line13": "10000.00", "line14": "2000.00", "line20": "10000.00",
                                "line27": "10000.00"})

    def test_no_capital_path_has_no_part3(self):
        r = run(capital_inputs=None, net_cg="0.00", qd="0.00")
        self.assertNotIn("part3", r)


if __name__ == "__main__":
    unittest.main()
