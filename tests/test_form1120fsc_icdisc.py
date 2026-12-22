"""Hand-checked synthetic tests for Forms 1120-FSC and 1120-IC-DISC."""
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import form1120fsc, form1120icdisc
from taxora.diagnostics import DiagnosticError


class TestFsc(unittest.TestCase):
    def test_pins(self):
        assert_pinned(self, form1120fsc)
        assert_pinned(self, form1120icdisc)

    def test_printed_c_corporation_percentages(self):
        self.assertEqual(form1120fsc.exemption_percentages("1"), {"2d": D("0.30000"), "3d": D("0.65217")})

    def test_return(self):
        out = form1120fsc.prepare(column_a={}, column_b={"1": "1000", "7": "400", "G2": "100"},
                                  c_corporation_share="1", nonforeign={"8": "50", "18": "5"},
                                  payments={"2b": "200"}, total_tax="150", reviewed=True)
        # b: 8 = 600, exempt 180; deductions 100 - 30 = 70; 13 = 420 - 70 = 350.
        self.assertEqual((out["columns"]["b"]["13"], out["lines"]["20"], out["page1"]["5"]),
                         (D("350"), D("395"), D("50")))
        with self.assertRaises(DiagnosticError):
            form1120fsc.prepare(column_a={}, column_b={}, c_corporation_share="1", nonforeign={}, payments={},
                                total_tax="0", reviewed=True, small_fsc=True)


class TestIcDisc(unittest.TestCase):
    def test_distributions(self):
        page = form1120icdisc.taxable_income({"1": "2000", "2": "500", "4": "300"}, reviewed=True)["lines"]
        self.assertEqual(page["7"], D("1200"))
        part2 = form1120icdisc.excess_receipts(export_receipts="11000000", days_in_year=365,
                                               income_attributable="100", reviewed=True)
        self.assertEqual((part2["6"], part2["7"]), (D("1000000"), D("100")))
        out = form1120icdisc.deemed_distributions({"1": "50", "14": "5000"}, taxable_income_line7="1200",
                                                  excess_income="100", c_corporation_percent="50",
                                                  reviewed=True)["lines"]
        # 8 = 1,050; 9 = 61.76; 22 = 75.00; 23 = 211.76 / 2.
        self.assertEqual((out["9"], out["22"], out["23"], out["24"]),
                         (D("61.76"), D("75.00"), D("105.88"), D("180.88")))
