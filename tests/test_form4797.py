import unittest
from taxora.form4797 import form4797, form4797_part3, form4797_part4, review_record, Form4797Error
from taxora.individual_payroll import WorkpaperError
from taxora.diagnostics import DiagnosticError


def row(proceeds, cost, dep="0.00"):
    return dict(description="sample", proceeds=proceeds, cost=cost, depreciation=dep)


class Form4797Tests(unittest.TestCase):
    def test_review_record_returns_part_one_output(self):
        result = review_record({"part1": [row("5000.00", "2000.00", "1000.00")]})
        self.assertEqual(result["part1_2"]["lines"]["7"], "4000.00")

    def test_review_record_requires_part_one(self):
        with self.assertRaises(Form4797Error):
            review_record({})

    def test_gain_with_no_prior_nonrecaptured_loss_goes_to_schedule_d(self):
        # 2025 Form 4797 line 2 (g) = (d) + (e) - (f) = 5000 + 1000 - 2000 = 4000.
        # Line 7 = 4000; line 8 = 0; line 9 = 4000; line 12 = line 8 = 0.
        r = form4797(part1=[row("5000.00", "2000.00", "1000.00")])
        self.assertEqual(r["lines"]["2g"], "4000.00")
        self.assertEqual(r["lines"]["7"], "4000.00")
        self.assertEqual(r["lines"]["9"], "4000.00")
        self.assertEqual(r["lines"]["12"], "0.00")
        self.assertEqual(r["schedule_d_long_term_gain"], "4000.00")
        self.assertEqual(r["lines"]["17"], "0.00")

    def test_prior_nonrecaptured_loss_reduces_gain_and_goes_ordinary(self):
        # Line 7 = 4000, line 8 = 1000, line 9 = 3000, line 12 = 1000.
        r = form4797(part1=[row("5000.00", "2000.00", "1000.00")], line8="1000.00")
        self.assertEqual(r["lines"]["9"], "3000.00")
        self.assertEqual(r["lines"]["12"], "1000.00")
        self.assertEqual(r["schedule_d_long_term_gain"], "3000.00")
        self.assertEqual(r["lines"]["17"], "1000.00")

    def test_reviewed_part_i_carry_in_lines_three_through_six_feed_line_seven(self):
        r = form4797(part1=[row("5000.00", "2000.00")], line3="100.00",
                     line4="-25.00", line5="50.00", line6="75.00")
        self.assertEqual(r["lines"]["7"], "3200.00")
        self.assertEqual(r["lines"]["3"], "100.00")
        self.assertEqual(r["lines"]["4"], "-25.00")
        self.assertEqual(r["lines"]["5"], "50.00")
        self.assertEqual(r["lines"]["6"], "75.00")

    def test_gain_fully_offset_by_prior_loss_stays_ordinary(self):
        # Line 7 = 500, line 8 = 800, line 9 = 0, so line 12 = line 7 = 500.
        r = form4797(part1=[row("1500.00", "1000.00")], line8="800.00")
        self.assertEqual(r["lines"]["9"], "0.00")
        self.assertEqual(r["lines"]["12"], "500.00")
        self.assertEqual(r["schedule_d_long_term_gain"], "0.00")

    def test_net_loss_on_line_11_flows_to_line_17_and_18b(self):
        # Line 7 = -2000, line 11 = (2000), line 12 = 0, line 17 = -2000.
        r = form4797(part1=[row("1000.00", "3000.00")])
        self.assertEqual(r["lines"]["7"], "-2000.00")
        self.assertEqual(r["lines"]["11"], "-2000.00")
        self.assertEqual(r["lines"]["12"], "0.00")
        self.assertEqual(r["lines"]["17"], "-2000.00")
        self.assertEqual(r["lines"]["18b"], "-2000.00")
        self.assertEqual(r["schedule_d_long_term_gain"], "0.00")

    def test_part_ii_ordinary_items_sum_into_line_17(self):
        # Line 10 = 100, line 13 = 200, line 14 = -50, line 15 = 0, line 16 = 0,
        # line 11 = -2000 from Part I. Line 17 = 100 + 200 - 50 - 2000 = -1750.
        r = form4797(part1=[row("1000.00", "3000.00")],
                     line10="100.00", line13="200.00", line14="-50.00",
                     line15="0.00", line16="0.00")
        self.assertEqual(r["lines"]["17"], "-1750.00")
        self.assertEqual(r["lines"]["18b"], "-1750.00")

    def test_line_18a_is_split_out_of_line_18b_for_individuals(self):
        # Line 18a is the Form 4684 loss inside line 11, entered as a positive
        # amount. Line 18b excludes it: 18b = line 17 + 18a = -1750 + 500 = -1250.
        r = form4797(part1=[row("1000.00", "3000.00")],
                     line10="100.00", line13="200.00", line14="-50.00",
                     line15="0.00", line16="0.00", line18a="500.00")
        self.assertEqual(r["lines"]["18a"], "500.00")
        self.assertEqual(r["lines"]["18b"], "-1250.00")
        self.assertEqual(r["schedule_a_line16_loss"], "500.00")

    def test_negative_proceeds_rejected(self):
        with self.assertRaises(DiagnosticError) as ctx:
            form4797(part1=[row("-1.00", "0.00")])
        self.assertIsInstance(ctx.exception, WorkpaperError)
        self.assertEqual(ctx.exception.diagnostic.form, "Form 4797")

    def test_negative_line8_rejected(self):
        with self.assertRaises(WorkpaperError):
            form4797(part1=[row("5000.00", "2000.00")], line8="-1.00")

    def test_empty_part1_gives_zero(self):
        r = form4797(part1=[])
        self.assertEqual(r["lines"]["7"], "0.00")
        self.assertEqual(r["lines"]["17"], "0.00")
        self.assertEqual(r["schedule_d_long_term_gain"], "0.00")

    def test_part_iii_1245_recapture_and_summary(self):
        r = form4797_part3([{"section": "1245", "proceeds": "12000", "basis": "10000",
                             "depreciation": "7000"}])
        self.assertEqual(r["properties"][0]["23"], "3000.00")
        self.assertEqual(r["properties"][0]["24"], "9000.00")
        self.assertEqual(r["properties"][0]["25b"], "7000.00")
        self.assertEqual(r["lines"]["30"], "9000.00")
        self.assertEqual(r["lines"]["31"], "7000.00")
        self.assertEqual(r["lines"]["32"], "2000.00")

    def test_part_iii_1250_uses_explicit_percentage_and_caps_recapture(self):
        r = form4797_part3([{"section": "1250", "proceeds": "9000", "basis": "10000",
                             "depreciation": "3000", "additional_depreciation": "2500",
                             "applicable_percentage": "0.25"}])
        self.assertEqual(r["properties"][0]["24"], "2000.00")
        self.assertEqual(r["properties"][0]["26b"], "500.00")
        self.assertEqual(r["properties"][0]["26g"], "500.00")

    def test_part_iii_preserves_fractional_percentage_exactly(self):
        r = form4797_part3([{"section": "1250", "proceeds": "12000", "basis": "10000",
                             "depreciation": "0", "additional_depreciation": "10000",
                             "applicable_percentage": "0.125"}])
        self.assertEqual(r["properties"][0]["26b"], "250.00")

    def test_part_iii_rejects_unknown_section_and_missing_percentage(self):
        with self.assertRaises(WorkpaperError):
            form4797_part3([{"section": "1231", "proceeds": "1", "basis": "1", "depreciation": "0"}])
        with self.assertRaises(WorkpaperError):
            form4797_part3([{"section": "1250", "proceeds": "2", "basis": "1", "depreciation": "0",
                             "additional_depreciation": "1"}])

    def test_part_iv_calculates_both_recapture_columns(self):
        r = form4797_part4(section179_prior="5000", section179_recomputed="3200",
                           section280f_prior="2400", section280f_recomputed="1900")
        self.assertEqual(r["lines"], {"33a": "5000.00", "34a": "3200.00", "35a": "1800.00",
                                       "33b": "2400.00", "34b": "1900.00", "35b": "500.00"})

    def test_part_iv_rejects_recomputed_depreciation_above_prior_amount(self):
        with self.assertRaises(DiagnosticError) as ctx:
            form4797_part4(section179_prior="100", section179_recomputed="101")
        self.assertEqual(ctx.exception.diagnostic.line, "34a")


if __name__ == "__main__":
    unittest.main()
