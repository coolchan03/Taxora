"""Hand-checked synthetic tests for Forms 1042 and 1042-S."""
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import form1042
from taxora.diagnostics import DiagnosticError


class Test1042(unittest.TestCase):
    def test_pins(self):
        assert_pinned(self, form1042)

    def test_return(self):
        # 64e = 12 x 100 + 12 x 10 + 2% of 5,000 = 1,420; paid 1,500 -> overpaid 80.
        out = form1042.annual_return(
            chapter3_months=["100"] * 12, chapter4_months=["10"] * 12, procurement_payments="5000",
            entries={"62a": "4400", "65a": "1500", "70b": "30", "s2-1": "400", "s2-2a": "4000"},
            reviewed=True)["lines"]
        self.assertEqual((out["64e"], out["69"], out["70a"], out["s2-5"]), (D("1420"), D("0"), D("50"), D("0")))
        with self.assertRaises(DiagnosticError):
            form1042.annual_return(chapter3_months=["0"] * 12, chapter4_months=["0"] * 12,
                                   entries={"62a": "1"}, reviewed=True)

    def test_slip(self):
        # The instructions' example: 600 + 120 - 50 = 670.
        out = form1042.slip(gross_income="2000", withheld="600", withheld_by_others="120", repaid="50",
                            reviewed=True)["boxes"]
        self.assertEqual((out["10"], out["6"]), (D("670"), None))
