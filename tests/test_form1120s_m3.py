"""Schedule M-3 (Form 1120-S) (Rev. December 2019) for 2025: Part I line 11, Parts II-III totals and ties.

Synthetic figures, hand-checked. Sources: f1120ss3.pdf and i1120ss3.pdf (Rev. December 2019).
"""
from decimal import Decimal as D
import unittest

from taxora.form1120s_m3 import PART1_LINES, PART2_INPUT, PART3_INPUT, reconcile
from taxora.individual_payroll import WorkpaperError
from test_form1120s_return import ats5, rebuild

Z = {c: "0" for c in "abcd"}


def part1(**over):
    out = dict.fromkeys(PART1_LINES, "0")
    out["4a"] = "89997"
    out.update(over)
    return out


def parts23():
    # Part II line 25 (no differences) 100,000; Part III line 31 expense 10,003 per books, 19,968 per return.
    p2 = {k: dict(Z) for k in PART2_INPUT}
    p2["25"] = {"a": "100000", "b": "0", "c": "0", "d": "100000"}
    p3 = {k: dict(Z) for k in PART3_INPUT}
    p3["31"] = {"a": "10003", "b": "0", "c": "9965", "d": "19968"}
    return p2, p3


class Schedule(unittest.TestCase):
    def test_part1_line11(self):
        # 89,997 - 5a 1,000 + 5b 400 - 6a 200 + 6b 0 + 7a -50 + 7c 25 + 9 -172 = 89,000.
        r = reconcile(part1_lines=part1(**{"5a": "1000", "5b": "400", "6a": "200", "7a": "-50", "7c": "25",
                                           "9": "-172"}),
                      schedule_m1_line1="89000", total_assets_end="12000000")
        self.assertEqual(r["part1"]["11"], D("89000.00"))
        self.assertIsNone(r["part2"])

    def test_parts_2_and_3(self):
        p2, p3 = parts23()
        r = reconcile(part1_lines=part1(), part2_rows=p2, part3_rows=p3, schedule_k_line18="80032")
        self.assertEqual(r["part3"]["32"]["d"], D("19968.00"))
        self.assertEqual(r["part2"]["24"]["a"], D("-10003.00"))
        self.assertEqual((r["part2"]["26"]["a"], r["part2"]["26"]["d"]), (D("89997.00"), D("80032.00")))

    def test_refusals(self):
        p2, p3 = parts23()
        with self.assertRaises(WorkpaperError):   # column (d) doesn't tie to Schedule K line 18
            reconcile(part1_lines=part1(), part2_rows=p2, part3_rows=p3, schedule_k_line18="80000")
        with self.assertRaises(WorkpaperError):   # $50 million or more: complete the schedule entirely
            reconcile(part1_lines=part1(), schedule_m1_line1="89997", total_assets_end="50000000")
        bad = {k: dict(v) for k, v in p3.items()}
        bad["8"] = {"a": "100", "b": "0", "c": "0", "d": "50"}
        with self.assertRaises(WorkpaperError):   # (a) + (b) + (c) must equal (d)
            reconcile(part1_lines=part1(), part2_rows=p2, part3_rows=bad)


class InTheReturn(unittest.TestCase):
    def test_parts_2_and_3_replace_schedule_m1(self):
        q = ats5()
        del q["schedule_m1"]
        p2, p3 = parts23()
        q["schedule_m3"] = {"part1": part1(), "part2": p2, "part3": p3}
        r = rebuild(q)
        self.assertEqual(r["schedule_m3"]["part2"]["26"]["d"], r["schedule_k"]["18"])
        self.assertIsNone(r["schedule_m1"])
        q["schedule_m3"]["part3"]["31"] = {"a": "10003", "b": "0", "c": "9966", "d": "19969"}
        with self.assertRaises(WorkpaperError):
            rebuild(q)


    def test_tax_year_2024(self):
        # Schedule M-3 (Form 1120-S) Rev. December 2019 and its instructions serve 2024 too.
        from test_form1120s_return import ats5_2024
        from taxora.form1120s_return import build
        q = ats5_2024()
        del q["schedule_m1"]
        p2, p3 = parts23()
        q["schedule_m3"] = {"part1": part1(), "part2": p2, "part3": p3}
        r = build(q, tax_year=2024)
        self.assertEqual(r["schedule_m3"]["part2"]["26"]["d"], r["schedule_k"]["18"])


if __name__ == "__main__":
    unittest.main()
