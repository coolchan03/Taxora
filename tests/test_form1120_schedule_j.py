import unittest
from decimal import Decimal

from taxora import form1120_schedule_j as j


def full(**over):
    v = {k: "0.00" for k in j.ENTERED}
    v.update(over)
    return v


class CaptionAndCoverageTests(unittest.TestCase):
    def test_caption_keys_printed_and_unique(self):
        keys = [k for k, _ in j.SCHEDULE_J_LINES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(dict(j.SCHEDULE_J_LINES)["12"],
                         "Total tax. Subtract the sum of lines 11b and 11c from 11a. Enter here and on page 1, line 31")

    def test_entry_lines_cover_all_printed_inputs(self):
        printed_entries = {k for k, _ in j.SCHEDULE_J_LINES} - {"1a", "2", "4", "6", "7", "10", "11a", "12"}
        self.assertEqual(printed_entries, set(j.ENTERED))


class IncomeTaxTests(unittest.TestCase):
    def test_21_percent_of_page1_line_30(self):
        self.assertEqual(j.income_tax_line_1a("100000.00"), Decimal("21000.00"))

    def test_half_up_rounding_to_cents(self):
        self.assertEqual(j.income_tax_line_1a("200000.01"), Decimal("42000.00") + Decimal("0.00"))
        self.assertEqual(j.income_tax_line_1a("0.05"), Decimal("0.01"))

    def test_negative_or_zero_taxable_income_gives_zero(self):
        self.assertEqual(j.income_tax_line_1a("-500.00"), Decimal("0.00"))
        self.assertEqual(j.income_tax_line_1a("0.00"), Decimal("0.00"))

    def test_missing_page1_line_30_is_none(self):
        self.assertIsNone(j.income_tax_line_1a(None))


class ComputeTests(unittest.TestCase):
    def test_full_chain_ties_to_page1_31(self):
        lines, incomplete, checks = j.compute_schedule_j(
            full(**{"8": "0.00", "3": "0.00", "5c": "1000.00", "9g": "200.00", "11b": "0.00"}),
            page1_line_30="100000.00", page1_line_31="20800.00")
        self.assertEqual(incomplete, [])
        self.assertEqual(lines["1a"], Decimal("21000.00"))
        self.assertEqual(lines["6"], Decimal("1000.00"))
        self.assertEqual(lines["7"], Decimal("20000.00"))
        self.assertEqual(lines["10"], Decimal("200.00"))
        self.assertEqual(lines["11a"], Decimal("20200.00"))
        self.assertEqual(lines["12"], Decimal("20200.00"))
        self.assertEqual(len(checks), 1)

    def test_line_12_subtracts_11b_and_11c(self):
        lines, _, _ = j.compute_schedule_j(full(**{"11b": "50.00", "11c": "25.00"}),
                                           page1_line_30="100000.00")
        self.assertEqual(lines["12"], Decimal("21000.00") - Decimal("75.00"))

    def test_tie_to_page1_31_no_mismatch(self):
        _, _, checks = j.compute_schedule_j(full(), page1_line_30="100000.00", page1_line_31="21000.00")
        self.assertEqual(checks, [])

    def test_blank_entry_is_incomplete_not_zero(self):
        v = full()
        v["5a"] = None
        lines, incomplete, _ = j.compute_schedule_j(v, page1_line_30="100000.00")
        self.assertIn("5a", incomplete)
        self.assertIsNone(lines["6"])
        self.assertIsNone(lines["12"])

    def test_unknown_or_computed_line_refused(self):
        with self.assertRaises(j.ScheduleJError):
            j.compute_schedule_j({"99": "1.00"})
        with self.assertRaises(j.ScheduleJError):
            j.compute_schedule_j({"1a": "1.00"})


if __name__ == "__main__":
    unittest.main()
