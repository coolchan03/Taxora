import unittest
from taxora.form4797 import form4797
from taxora.individual_payroll import WorkpaperError


def row(proceeds, cost, dep="0.00"):
    return dict(description="sample", proceeds=proceeds, cost=cost, depreciation=dep)


class Form4797Tests(unittest.TestCase):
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
        with self.assertRaises(WorkpaperError):
            form4797(part1=[row("-1.00", "0.00")])

    def test_negative_line8_rejected(self):
        with self.assertRaises(WorkpaperError):
            form4797(part1=[row("5000.00", "2000.00")], line8="-1.00")

    def test_empty_part1_gives_zero(self):
        r = form4797(part1=[])
        self.assertEqual(r["lines"]["7"], "0.00")
        self.assertEqual(r["lines"]["17"], "0.00")
        self.assertEqual(r["schedule_d_long_term_gain"], "0.00")

    def test_lines_3_and_5_combine_into_line_7(self):
        # 4000 (line 2g) + 500 (line 3) + 200 (line 4) - 300 (line 5) = 4400 on line 7, all to Schedule D (line 9).
        r = form4797(part1=[row("5000.00", "2000.00", "1000.00")], line3="500.00", line4="200.00", line5="-300.00")
        self.assertEqual((r["lines"]["3"], r["lines"]["5"], r["lines"]["7"], r["lines"]["9"]),
                         ("500.00", "-300.00", "4400.00", "4400.00"))

    def test_line_5_loss_alone_is_a_line_11_loss(self):
        r = form4797(part1=[], line5="-300.00")
        self.assertEqual((r["lines"]["7"], r["lines"]["9"], r["lines"]["11"]), ("-300.00", "0.00", "-300.00"))

    def test_line_3_cannot_be_negative(self):
        with self.assertRaises(WorkpaperError):
            form4797(part1=[], line3="-1.00")


if __name__ == "__main__":
    unittest.main()
