"""Schedule M-3 Part I draft tie tests (synthetic amounts; form PDF not in references)."""
import unittest
from decimal import Decimal

from taxora.schedule_m3_draft import part1_net_4a_to_9, tie_part1_line11


class PartI11TieTests(unittest.TestCase):
    def test_tie_holds_with_adjustments(self):
        self.assertEqual(tie_part1_line11(net_4a_through_9="1000.00", line10a="50.00",
                                          line10b="-10.00", line10c="0.00", line11="1040.00"), [])

    def test_mismatch_reported_against_line11(self):
        diags = tie_part1_line11(net_4a_through_9="1000.00", line10a="0.00", line10b="0.00",
                                 line10c="0.00", line11="1040.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].line, "11")

    def test_blank_line_refused_not_zeroed(self):
        with self.assertRaises(ValueError):
            tie_part1_line11(net_4a_through_9="1000.00", line10a=None, line10b="0.00",
                             line10c="0.00", line11="1000.00")


class Part1NetTests(unittest.TestCase):
    def test_removed_lines_subtract_and_included_lines_add(self):
        net = part1_net_4a_to_9(line4a="1000.00", line5="100.00", line6a="50.00", line6b="0.00",
                                line7="200.00", line8="-25.00", line9="0.00")
        self.assertEqual(net, Decimal("1025.00"))

    def test_net_feeds_line11_tie(self):
        net = part1_net_4a_to_9(line4a="1000.00", line5="0.00", line6a="0.00", line6b="0.00",
                                line7="0.00", line8="0.00", line9="0.00")
        self.assertEqual(tie_part1_line11(net_4a_through_9=net, line10a="0.00", line10b="0.00",
                                          line10c="0.00", line11="1000.00"), [])

    def test_blank_refused(self):
        with self.assertRaises(ValueError):
            part1_net_4a_to_9(line4a="1.00", line5=None, line6a="0.00", line6b="0.00",
                              line7="0.00", line8="0.00", line9="0.00")
