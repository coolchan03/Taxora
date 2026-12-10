"""Schedule M-3 Part I draft tie tests (synthetic amounts; form PDF not in references)."""
import unittest
from decimal import Decimal

from taxora.schedule_m3_draft import tie_part1_line11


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
