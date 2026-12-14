import unittest
from decimal import Decimal

from taxora.form1125a import cost_of_goods_sold


class Form1125ATests(unittest.TestCase):
    def test_line6_totals_components_and_line8_subtracts_ending_inventory(self):
        result = cost_of_goods_sold(line1="10000.00", line2="40000.00", line3="12000.00",
                                    line4="2000.00", line5="3000.00", line7="15000.00")
        self.assertEqual(result["6"], Decimal("67000.00"))
        self.assertEqual(result["8"], Decimal("52000.00"))

    def test_ending_inventory_cannot_exceed_total_costs(self):
        with self.assertRaisesRegex(ValueError, "line 7"):
            cost_of_goods_sold(line1="100", line2="0", line3="0", line4="0", line5="0", line7="101")

    def test_all_cost_inputs_are_required(self):
        with self.assertRaisesRegex(ValueError, "line 5"):
            cost_of_goods_sold(line1="100", line2="0", line3="0", line4="0", line5=None, line7="50")

    def test_negative_costs_refuse(self):
        with self.assertRaisesRegex(ValueError, "line 3"):
            cost_of_goods_sold(line1="100", line2="0", line3="-1", line4="0", line5="0", line7="50")


if __name__ == "__main__":
    unittest.main()
