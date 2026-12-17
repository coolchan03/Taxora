"""Form 990-EZ (2025) whole-return core (taxora/form990ez_return.py), hand-checked.

Source: f990ez--2025.pdf line L (gross receipts = line 9 + 5b + 6c + 7b; $200,000 receipts and
$500,000 assets limits), Part I lines 19-21, Part II lines 22-27 columns (A) and (B), Part III
line 32.
"""
import unittest
from decimal import Decimal as D

from taxora.form990ez_return import form990ez

PART1 = {"1": "60000", "2": "30000", "3": "5000", "4": "1000", "5a": "10000", "5b": "8000",
         "6a": "0", "6b": "12000", "6c": "4000", "7a": "6000", "7b": "3500", "8": "500",
         "10": "20000", "11": "0", "12": "50000", "13": "0", "14": "15000", "15": "0",
         "16": "10000", "20": "0"}
BEGIN = {"22": "40000", "23": "0", "24": "5000", "26": "3000"}
END = {"22": "55000", "23": "0", "24": "6000", "26": "5000"}


class Form990EZ(unittest.TestCase):
    def test_return(self):
        r = form990ez(part1_inputs=PART1, beginning=BEGIN, end=END,
                      program_expenses={"28a": "40000", "29a": "25000"})
        p1 = r["part1"]
        # Line 9 = 60,000 + 30,000 + 5,000 + 1,000 + 2,000 + 8,000 + 2,500 + 500 = 109,000;
        # 17 = 95,000; 18 = 14,000; 19 = Part II line 27 (A) 42,000; 21 = 56,000.
        self.assertEqual((p1["9"], p1["17"], p1["18"], p1["19"], p1["21"]),
                         (D("109000.00"), D("95000.00"), D("14000.00"), D("42000.00"),
                          D("56000.00")))
        self.assertEqual((r["part2"]["A"]["25"], r["part2"]["B"]["25"], r["part2"]["B"]["27"]),
                         (D("45000.00"), D("61000.00"), D("56000.00")))
        # Line L = 109,000 + 8,000 + 4,000 + 3,500 = 124,500; line 32 = 65,000.
        self.assertEqual((r["L"], r["part3"]["32"]), (D("124500.00"), D("65000.00")))

    def test_refusals(self):
        cases = (
            dict(part1_inputs=dict(PART1, **{"1": "160000"}),
                 end=dict(END, **{"22": "155000"})),  # line L 224,500: file Form 990
            dict(end=dict(END, **{"22": "55001"})),  # line 27 (B) doesn't agree with 21
            dict(program_expenses={"28a": "95001"}),  # more than line 17
            dict(part1_inputs=dict(PART1, **{"19": "1"})),
            dict(program_expenses={"33": "1"}),
        )
        for kw in cases:
            args = dict(part1_inputs=PART1, beginning=BEGIN, end=END)
            args.update(kw)
            with self.assertRaises(ValueError):
                form990ez(**args)


if __name__ == "__main__":
    unittest.main()
