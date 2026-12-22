"""Hand-checked synthetic tests for Form 1040-SS."""
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import form1040ss as ss
from taxora.diagnostics import DiagnosticError


class Test1040SS(unittest.TestCase):
    def test_pins(self):
        assert_pinned(self, ss)

    def test_tax_and_actc_limited_by_social_security(self):
        # SE 1,530 -> half 765; PR withholding 500; limit 1,265 is below 2 x 1,700.
        out = ss.prepare(filing_status="single", entries={"3": "1530", "8": "200"}, reviewed=True,
                         qualifying_children=2, part2_entries={"13a": "500"}, puerto_rico_resident=True)
        self.assertEqual(out["part2"]["19"], D("1265"))
        self.assertEqual((out["lines"]["12"], out["lines"]["16"]), (D("1465"), D("65")))

    def test_phaseout(self):
        # MAGI 241,025 -> 42,000; 5% 2,100; 2,200 + 500 - 2,100 = 600.
        out = ss.prepare(filing_status="hoh", entries={"3": "20000"}, reviewed=True, qualifying_children=1,
                         other_dependents=1, modified_agi="241025", puerto_rico_resident=True)
        self.assertEqual((out["part2"]["5"], out["part2"]["19"]), (D("42000"), D("600")))

    def test_refusals(self):
        with self.assertRaises(DiagnosticError):
            ss.prepare(filing_status="single", entries={}, reviewed=True, qualifying_children=1)
        with self.assertRaises(DiagnosticError):
            ss.prepare(filing_status="single", entries={"7": "1"}, reviewed=True)
