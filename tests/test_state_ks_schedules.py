"""Kansas 2025 Schedule S, Schedule A, other-state credit worksheets and the K-40 nonresident lines. Figures worked by hand from the form lines."""
import unittest
from decimal import Decimal

from taxora.state_ks_k40 import compute_k40
from taxora.state_ks_schedules import (compute_other_state_part_year, compute_other_state_resident, compute_schedule_a, compute_schedule_s_a,
                                       compute_schedule_s_b)
from test_state_mo_schedules import keys


class KansasSchedules(unittest.TestCase):
    def test_schedule_s(self):
        r = keys(compute_schedule_s_a, line_a1="100", line_a8="50", line_a10="2000", line_a25="5")
        self.assertEqual((r["a9"], r["a26"], r["a27"]), (150, 2005, -1855))
        r = keys(compute_schedule_s_b, line_b1k="30000", line_b6k="-1000", line_b17k="500", line_b20="-300", line_b22="60000", line_b1f="61000")
        self.assertEqual((r["b12"], r["b18"], r["b19"], r["b21"], r["b23"]), (29000, 500, 28500, 28200, 47))
        self.assertEqual(keys(compute_schedule_s_b, line_b1k="9", line_b22="5")["b23"], 100)
        self.assertEqual(keys(compute_schedule_s_b, line_b6k="-9", line_b22="5")["b23"], 0)
        with self.assertRaisesRegex(ValueError, "B22"):
            keys(compute_schedule_s_b, line_b1k="9")

    def test_schedule_a(self):
        r = keys(compute_schedule_a, line_1="9000", line_2="100000", line_5="4000", line_6="100", line_8a="7000", line_10="300")
        self.assertEqual((r["3"], r["4"], r["7"], r["9"], r["13"], r["14"]), (7500, 1500, 4100, 7000, 300, 12900))

    def test_other_state_worksheets(self):
        r = keys(compute_other_state_resident, line_1="900", line_2="3000", line_3="15000", line_4="60000")
        self.assertEqual((r["5"], r["6"], r["7"]), (25, 750, 750))
        # 1,000 x 6,000/20,000 = 300; 2,000 x 6,000/30,000 = 400.
        r = keys(compute_other_state_part_year, line_1="1000", line_2="2000", line_3="20000", line_4="30000", line_5="6000")
        self.assertEqual((r["7"], r["9"], r["10"]), (300, 400, 300))

    def test_k40_nonresident_percentage(self):
        base = dict(filing_status="single", federal_agi="60000", reviewed=True)
        full = compute_k40(**base)
        part = compute_k40(**base, part_year_or_nonresident=True, schedule_s_percentage_line_b23="47.0000")
        self.assertEqual(part["9"], Decimal("47"))
        self.assertEqual(part["12"], (full["8"] * Decimal("0.47")).quantize(Decimal(1), rounding="ROUND_HALF_UP"))
        for kw, words in (({"part_year_or_nonresident": True}, "need the percentage"), ({"schedule_s_percentage_line_b23": "5"}, "only for a part-year"),
                          ({"part_year_or_nonresident": True, "schedule_s_percentage_line_b23": "101"}, "0 to 100"),
                          ({"part_year_or_nonresident": True, "schedule_s_percentage_line_b23": "50", "federal_eitc": "9"}, "residents only")):
            with self.assertRaisesRegex(ValueError, words):
                compute_k40(**base, **kw)


if __name__ == "__main__":
    unittest.main()
