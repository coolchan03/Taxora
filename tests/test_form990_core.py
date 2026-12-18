"""Form 990 (2025) core tie-outs: Part I lines 8-22, Part X balance sheet, Part XI reconciliation
(taxora/form990_core.py). Synthetic values, checked by hand.

Sources: f990--2025.pdf Part I lines 8-22, Part X lines 1-33, Part XI lines 1-10.
"""
import unittest
from decimal import Decimal as D

from taxora.form990_core import balance_sheet, part1_summary, reconciliation

LINES_5_9 = {"5": "-1000.00", "6": "0", "7": "0", "8": "0", "9": "0"}

# Balance sheet, end of year (column B): assets 1,000 cash + (5,000 - 1,000) land = 5,000.
# Liabilities 500. Net assets with donor restrictions 1,500 + without 3,000 = 4,500. 5,000 = 5,000.
END = {"1": "1000.00", "2": "0", "3": "0", "4": "0", "5": "0", "6": "0", "7": "0", "8": "0",
       "9": "0", "10a": "5000.00", "10b": "1000.00", "11": "0", "12": "0", "13": "0", "14": "0",
       "15": "0", "17": "500.00", "18": "0", "19": "0", "20": "0", "21": "0", "22": "0",
       "23": "0", "24": "0", "25": "0", "27": "3000.00", "28": "1500.00"}
BEGIN = {**END, "1": "700.00", "27": "3500.00", "28": "1000.00", "17": "200.00"}
# Beginning: assets 700 + 4,000 = 4,700; liabilities 200; net assets 3,500 + 1,000 = 4,500.


class Form990CoreTests(unittest.TestCase):
    def test_balance_sheet_both_columns_tie(self):
        b = balance_sheet(column=END, asc958=True)
        self.assertEqual(b["10c"], D("4000.00"))
        self.assertEqual(b["16"], D("5000.00"))
        self.assertEqual(b["32"], D("4500.00"))
        self.assertEqual(b["33"], D("5000.00"))
        a = balance_sheet(column=BEGIN, asc958=True)
        self.assertEqual(a["32"], D("4500.00"))

    def test_balance_sheet_must_balance(self):
        bad = {**END, "27": "3001.00"}
        with self.assertRaisesRegex(ValueError, "line 16"):
            balance_sheet(column=bad, asc958=True)

    def test_other_net_asset_path_uses_29_to_31(self):
        col = {k: v for k, v in END.items() if k not in ("27", "28")}
        col.update({"29": "1000.00", "30": "2000.00", "31": "1500.00"})
        b = balance_sheet(column=col, asc958=False)
        self.assertEqual(b["32"], D("4500.00"))

    def test_refuses_lines_from_the_other_path(self):
        with self.assertRaisesRegex(ValueError, "29"):
            balance_sheet(column={**END, "29": "0"}, asc958=True)

    def test_refuses_accumulated_depreciation_above_cost(self):
        with self.assertRaisesRegex(ValueError, "10b"):
            balance_sheet(column={**END, "10b": "6000.00"}, asc958=True)

    def test_refuses_missing_line(self):
        col = dict(END)
        del col["25"]
        with self.assertRaisesRegex(ValueError, "25"):
            balance_sheet(column=col, asc958=True)

    def test_part1_summary_ties(self):
        p = part1_summary(
            part8_line12="300000.00",
            part8_lines={"8": "200000.00", "9": "50000.00", "10": "30000.00", "11": "20000.00"},
            part9_line25="280000.00",
            part9_lines_13_17={"13": "100000.00", "14": "0", "15": "120000.00", "16a": "0",
                               "17": "60000.00"},
            part10_16="5000.00", part10_26="500.00")
        self.assertEqual(p["12"], D("300000.00"))
        self.assertEqual(p["18"], D("280000.00"))
        self.assertEqual(p["19"], D("20000.00"))
        self.assertEqual(p["22"], D("4500.00"))

    def test_part1_refuses_revenue_that_does_not_tie(self):
        with self.assertRaisesRegex(ValueError, "line 12"):
            part1_summary(
                part8_line12="300001.00",
                part8_lines={"8": "200000.00", "9": "50000.00", "10": "30000.00",
                             "11": "20000.00"},
                part9_line25="280000.00",
                part9_lines_13_17={"13": "100000.00", "14": "0", "15": "120000.00",
                                   "16a": "0", "17": "60000.00"},
                part10_16="5000.00", part10_26="500.00")

    def test_reconciliation_ties_to_end_balance(self):
        # Revenue 300,000 - expenses 280,000 = 20,000; beginning 3,000; line 5 unrealized
        # loss -1,000; end = 20,000 + 3,000 - 1,000 = 22,000 ... set end accordingly.
        r = reconciliation(revenue_part1_12="300000.00", expenses_part1_18="280000.00",
                           beginning_net_assets_A="3000.00", end_balance_B="22000.00",
                           lines_5_9=LINES_5_9)
        self.assertEqual(r["3"], D("20000.00"))
        self.assertEqual(r["10"], D("22000.00"))

    def test_reconciliation_refuses_break(self):
        with self.assertRaisesRegex(ValueError, "column \\(B\\)"):
            reconciliation(revenue_part1_12="300000.00", expenses_part1_18="280000.00",
                           beginning_net_assets_A="3000.00", end_balance_B="21999.00",
                           lines_5_9=LINES_5_9)

    def test_reconciliation_refuses_negative_revenue(self):
        with self.assertRaises(ValueError):
            reconciliation(revenue_part1_12="-1.00", expenses_part1_18="0",
                           beginning_net_assets_A="0", end_balance_B="0", lines_5_9=LINES_5_9)


if __name__ == "__main__":
    unittest.main()
