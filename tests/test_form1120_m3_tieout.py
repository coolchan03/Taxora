import unittest

from taxora import form1120_m3_tieout as t


def by_name(results):
    return {name: (status, detail) for name, status, detail in results}


class TieOutTests(unittest.TestCase):
    def test_all_pass(self):
        r = by_name(t.tie_out(part1_line_11="100.00", part2_line_30a="100.00", part2_line_30d="95.00",
                              form1120_line_28="95.00", m1_line_1="100.00"))
        for status, _ in r.values():
            self.assertEqual(status, "PASS")

    def test_part1_vs_part2_fail(self):
        r = by_name(t.tie_out(part1_line_11="100.00", part2_line_30a="99.00"))
        self.assertEqual(r["Part I line 11 = Part II line 30(a)"][0], "FAIL")

    def test_form_1120_line_28_fail(self):
        r = by_name(t.tie_out(part2_line_30d="95.00", form1120_line_28="96.00"))
        self.assertEqual(r["Part II line 30(d) = Form 1120 page 1 line 28"][0], "FAIL")

    def test_m1_line_1_fail(self):
        r = by_name(t.tie_out(part1_line_11="100.00", m1_line_1="101.00"))
        self.assertEqual(r["Schedule M-1 line 1 = Part I line 11"][0], "FAIL")

    def test_missing_side_not_checked_not_passed(self):
        r = by_name(t.tie_out(part1_line_11="100.00"))
        for name in r:
            self.assertEqual(r[name][0], "NOT CHECKED")

    def test_money_compared_exactly(self):
        r = by_name(t.tie_out(part1_line_11="100", part2_line_30a="100.00"))
        self.assertEqual(r["Part I line 11 = Part II line 30(a)"][0], "PASS")

    def test_render_mentions_status(self):
        text = t.render_tieout(part1_line_11="100.00", part2_line_30a="100.00")
        self.assertIn("PASS", text)
        self.assertIn("NOT CHECKED", text)


if __name__ == "__main__":
    unittest.main()
