"""Schedule M-3 Part I draft tie tests (synthetic amounts; form PDF not in references)."""
import unittest
from decimal import Decimal

from taxora.schedule_m3_draft import part1_line11, tie_part1_line11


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


ZERO_PART1 = dict(line5a="0", line5b="0", line6a="0", line6b="0", line7a="0", line7b="0",
                  line7c="0", line8="0", line9="0", line10a="0", line10b="0", line10c="0")


class Part1Line11Tests(unittest.TestCase):
    def test_net_income_removed_subtracts_and_net_loss_removed_adds_back(self):
        kw = dict(ZERO_PART1, line4a="1000.00", line5a="100.00", line5b="30.00", line6a="0", line6b="20.00")
        self.assertEqual(part1_line11(**kw), Decimal("950.00"))

    def test_included_entities_and_adjustments_add(self):
        kw = dict(ZERO_PART1, line4a="1000.00", line7a="10.00", line7b="5.00", line7c="200.00",
                  line8="-25.00", line9="2.00", line10a="3.00")
        self.assertEqual(part1_line11(**kw), Decimal("1195.00"))

    def test_line11_tie_uses_the_same_identity(self):
        kw = dict(ZERO_PART1, line4a="1000.00", line5a="100.00")
        net = part1_line11(**kw)
        self.assertEqual(tie_part1_line11(net_4a_through_9=net, line10a="0.00", line10b="0.00",
                                          line10c="0.00", line11=net), [])

    def test_blank_refused(self):
        with self.assertRaises(ValueError):
            part1_line11(**dict(ZERO_PART1, line4a=None))
