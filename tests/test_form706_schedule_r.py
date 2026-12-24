"""Form 706 Schedule R (taxora/form706_schedule_r.py). Synthetic values, hand-checked.
Source: f706sr--2025.pdf; i706--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.form706_schedule_r import schedule_r


def part(items=(), line3="0", line4="0", line7="0"):
    return {"items": list(items), "line3": line3, "line4": line4, "line7": line7}


def run(**kw):
    a = dict(line1="13990000.00", line2="0", line3="0", line6="0", part2=part(), part3=part(),
             trust_allocations=[], reviewed=True)
    a.update(kw)
    return schedule_r(**a)


class ScheduleRTests(unittest.TestCase):
    def test_hand_case(self):
        # Part II: 2 = 1,000,000; 5 = 40,000 + 10,000 = 50,000; 6 = 950,000; 7 = 400,000;
        # 8 = 550,000; 9 = 550,000 / 3.5 = 157,142.86 (half-up).
        # Part III: 2 = 700,000; 5 = 100,000; 6 = 600,000; 7 = 600,000 -> 8 = 0; 9 = 0.
        # Line 11 = 157,142.86; Part I: 7 = 400,000 + 600,000 = 1,000,000 (+ lines 2, 3, 6 = 0);
        # 8 = 12,990,000; trusts 2,000,000 -> 11 = 10,990,000.
        r = run(part2=part(["1000000.00"], "40000.00", "10000.00", "400000.00"),
                part3=part(["700000.00"], "100000.00", "0", "600000.00"),
                trust_allocations=["2000000.00"])
        self.assertEqual((r["part2"]["9"], r["part2"]["11"], r["form706_part2_line19"]),
                         (D("157142.86"), D("157142.86"), D("157142.86")))
        p1 = r["part1"]
        self.assertEqual((p1["4"], p1["5"], p1["7"], p1["8"], p1["10"], p1["11"]),
                         (D("400000.00"), D("600000.00"), D("1000000.00"), D("12990000.00"),
                          D("2000000.00"), D("10990000.00")))

    def test_part_iii_is_40_percent_and_feeds_part_ii_line_10(self):
        # Part III: 2 = 1,000,000, 7 = 200,000 -> 8 = 800,000; 9 = 320,000 -> Part II line 10.
        r = run(part3=part(["1000000.00"], line7="200000.00"))
        self.assertEqual((r["part3"]["9"], r["part2"]["10"], r["form706_part2_line19"]),
                         (D("320000.00"), D("320000.00"), D("320000.00")))

    def test_feeds_part_ii_credits_line_19(self):
        from taxora.form706_part2_credits import part2_credits
        r = run(part3=part(["1000000.00"], line7="200000.00"))
        c = part2_credits(line12="1000000.00", line13="0", line14="0", line15="0", line16="0",
                          line19=str(r["form706_part2_line19"]), line21="0", reviewed=True)
        self.assertEqual(c["20"], D("1320000.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "13,990,000"):
            run(line1="13990000.01")
        with self.assertRaisesRegex(ValueError, "line 7 can't be more than line 6"):
            run(part2=part(["100.00"], line7="100.01"))
        with self.assertRaisesRegex(ValueError, "line 5"):
            run(part3=part(["100.00"], line3="100.01"))
        with self.assertRaisesRegex(ValueError, "line 7"):
            run(line2="13000000.00", part2=part(["2000000.00"], line7="1000000.00"))
        with self.assertRaisesRegex(ValueError, "line 10"):
            run(line2="13000000.00", trust_allocations=["990000.01"])
        with self.assertRaises(ValueError):
            run(line6=None)
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()


class ScheduleR1AndInclusionRatioTests(unittest.TestCase):
    """f706sr1--2025.pdf Part II lines 2-9; i706--2025 Worksheet (Inclusion Ratio)."""

    def test_schedule_r1_and_part_i_line_6(self):
        from taxora.form706_schedule_r import schedule_r1
        # 4 = 2,500,000; 6 = 2,400,000; 8 = 1,400,000; 9 = 1,400,000 / 3.5 = 400,000 (40% if it won't bear it:
        # 560,000).
        t = {"items": ["2000000.00", "500000.00"], "line5": "100000.00", "line7": "1000000.00"}
        self.assertEqual([schedule_r1(**t)[k] for k in ("4", "6", "8", "9")],
                         [D("2500000.00"), D("2400000.00"), D("1400000.00"), D("400000.00")])
        self.assertEqual(schedule_r1(**t, bears_tax=False)["9"], D("560000.00"))
        # Part I line 6 = the R-1 line 7 total; the fiduciary's tax stays out of Part II line 11.
        r = run(line6=None, schedule_r1_list=[t, {"items": ["300000.00"], "line5": "0", "line7": "300000.00"}])
        self.assertEqual((r["part1"]["6"], r["part1"]["7"], r["part2"]["11"]),
                         (D("1300000.00"), D("1300000.00"), D("0.00")))
        with self.assertRaises(Exception):
            run(schedule_r1_list=[t])  # line 6 entered too
        with self.assertRaises(Exception):
            schedule_r1(items=["100.00"], line5="0", line7="101.00")

    def test_inclusion_ratio_worksheet(self):
        from taxora.form706_schedule_r import inclusion_ratio
        # 5 = 200,000 + 300,000; 6 = 2,500,000; 8 = 1,000,000 / 2,500,000 = 0.400; 9 = 0.600.
        r = inclusion_ratio(line1="3000000", line2="200000", line3="0", line4="300000", line7="1000000")
        self.assertEqual((r["6"], r["8"], r["9"]), (D("2500000.00"), D("0.400"), D("0.600")))
        # 1,000,000 / 3,000,000 rounds to 0.333 (nearest one-thousandth); 9 = 0.667.
        self.assertEqual(inclusion_ratio(line1="3000000", line2="0", line3="0", line4="0", line7="1000000")["9"],
                         D("0.667"))
