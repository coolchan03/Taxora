"""Schedule A (Form 990) 2025 public support tests (taxora/form990_schedule_a.py).

Sources: f990sa--2025.pdf Part II lines 1-18 and Part III lines 1-20; i990sa--2025.pdf
Line 5 example (2% limit $12,000, excess $127,000), Line 7b example ($25,000 received,
$5,000 floor, $20,000 excess), Line 7a example (disqualified persons $31,000), rounding
rules for Part II line 14 and Part III lines 15 and 17.
"""
import unittest
from decimal import Decimal as D

from taxora.form990_schedule_a import part2, part3

DONORS = [  # i990sa Line 5 example, 2021-2025
    {"name": "XYZ Foundation", "amounts": ["0", "0", "59000", "3000", "18000"]},
    {"name": "Banana Office Supply", "amounts": ["12000", "0", "0", "3000", "1000"]},
    {"name": "Plum Corporation", "amounts": ["0", "0", "15000", "15000", "0"]},
    {"name": "John Smith", "amounts": ["5000", "5000", "5000", "1000", "0"]},
    {"name": "Sue Adams", "amounts": ["0", "10000", "0", "10000", "10000"]},
    {"name": "Raisin Trade Association", "amounts": ["0", "0", "20000", "7000", "0"]},
]


class PartII(unittest.TestCase):
    def test_instruction_example(self):
        # Line 1 = 400,000 and line 8 = 200,000, so line 11 (f) = 600,000 and 2% = 12,000.
        r = part2({"1": ["80000"] * 5, "8": ["40000"] * 5}, donors=DONORS)
        self.assertEqual((r["11"]["f"], r["2pct_limit"], r["5"]),
                         (D("600000.00"), D("12000.00"), D("127000.00")))
        self.assertEqual([x["excess"] for x in r["donors"]],
                         [D("68000.00"), D("4000.00"), D("18000.00"), D("4000.00"),
                          D("18000.00"), D("15000.00")])
        # Line 6 = 400,000 - 127,000 = 273,000; 273,000 / 600,000 = 45.50%.
        self.assertEqual((r["6"], r["14"], r["result"]),
                         (D("273000.00"), D("45.50"), "16a"))

    def test_lower_support_paths(self):
        # Line 11 (f) 400,000; 2% = 8,000; one donor 30,000 -> 22,000 excess; a publicly
        # supported donor of 20,000 has no limit. Line 6 = 50,000 - 22,000 = 28,000; 7.00%.
        entries = {"1": ["10000"] * 5, "8": ["70000"] * 5}
        donors = [{"name": "A", "amounts": ["6000"] * 5},
                  {"name": "United Fund", "amounts": ["4000"] * 5, "excluded": True}]
        r = part2(entries, donors=donors)
        self.assertEqual((r["5"], r["6"], r["14"], r["result"]),
                         (D("22000.00"), D("28000.00"), D("7.00"), "18"))
        self.assertEqual(part2(entries, donors=donors, prior_year_pct="40")["result"], "16b")
        self.assertEqual(part2(entries, donors=donors, prior_year_pct="12.5",
                               facts_and_circumstances=True)["result"], "17b")
        self.assertEqual(part2(entries, donors=donors, prior_year_pct="12.5")["result"], "18")
        self.assertEqual(part2(entries, first_five_years=True)["result"], "13")

    def test_refusals(self):
        with self.assertRaises(ValueError):  # donors more than line 1
            part2({"1": ["1000"] * 5}, donors=[{"name": "A", "amounts": ["2000"] * 5}])
        with self.assertRaises(ValueError):
            part2({"1": ["1000"] * 4})
        with self.assertRaises(ValueError):
            part2({"1": ["0"] * 5})  # no support


class PartIII(unittest.TestCase):
    def test_instruction_examples(self):
        # 2021-2024: line 1 50,000, line 2 50,000, line 10a 20,000 -> line 13 120,000 (1% =
        # 1,200, so the floor is 5,000). 2025: line 1 30,000, line 2 150,000, 10a 20,000 ->
        # line 13 200,000 (1% = 2,000, floor 5,000). Word Processing, Inc. paid 25,000 in 2025
        # -> 20,000 on line 7b (e). Line 7a = 7,000/6,000/5,000/7,000/6,000 = 31,000.
        entries = {"1": ["50000"] * 4 + ["30000"], "2": ["50000"] * 4 + ["150000"],
                   "10a": ["20000"] * 5, "7a": ["7000", "6000", "5000", "7000", "6000"]}
        r = part3(entries, payers=[{"name": "Word Processing, Inc.",
                                    "amounts": ["0", "0", "0", "0", "25000"]}])
        self.assertEqual((r["7b"]["e"], r["7b"]["f"], r["7c"]["f"]),
                         (D("20000.00"), D("20000.00"), D("51000.00")))
        # Line 8 (f) = 580,000 - 51,000 = 529,000; line 13 (f) 680,000.
        # 529,000 / 680,000 = 77.794...% -> 77.79; 100,000 / 680,000 = 14.7% -> 15.
        self.assertEqual((r["8"]["f"], r["13"]["f"], r["15"], r["17"], r["result"]),
                         (D("529000.00"), D("680000.00"), D("77.79"), D("15"), "19a"))

    def test_investment_income_too_high(self):
        # Support 50% but investment income 40%: fails 19a; 2024 figures pass 19b.
        entries = {"1": ["5000"] * 5, "10a": ["4000"] * 5, "12": ["1000"] * 5}
        r = part3(entries)
        self.assertEqual((r["15"], r["17"], r["result"]), (D("50.00"), D("40"), "20"))
        self.assertEqual(part3(entries, prior_year_pct="60", prior_year_investment_pct="30")
                         ["result"], "19b")

    def test_payer_more_than_receipts_refused(self):
        with self.assertRaises(ValueError):
            part3({"2": ["1000"] * 5}, payers=[{"name": "X", "amounts": ["2000"] * 5}])


if __name__ == "__main__":
    unittest.main()
