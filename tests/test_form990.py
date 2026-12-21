"""Form 990 (2025) Parts VIII, IX, X, XI and I (taxora/form990.py), hand-checked.

Sources: f990--2025.pdf (Part I lines 7a-22, Part VIII lines 1a-12, Part IX lines 1-26,
Part X lines 1-33, Part XI lines 1-10); i990--2025.pdf (Part VIII line 12 columns, Part IX
line 25 for 501(c)(3)/(c)(4) and other organizations).
"""
import unittest
from decimal import Decimal as D

from taxora.form990 import form990, part8, part9, part10

REVENUE = {
    "1b": "5000", "1f": "40000", "1g": "3000",
    "2a": {"B": "20000"}, "2f": {"B": "1000", "C": "500"},
    "3": {"D": "1200"},
    "6": {"a_i": "12000", "b_i": "4000"}, "6d": {"C": "8000"},
    "7": {"a_i": "10000", "b_i": "9000", "a_ii": "2000", "b_ii": "3000"},
    "8": {"a": "6000", "b": "2500"},
    "10": {"a": "3000", "b": "1800"}, "10c": {"C": "1200"},
    "11a": {"B": "300"},
}
EXPENSES = {
    "1": {"B": "10000"}, "5": {"B": "15000", "C": "10000", "D": "5000"},
    "7": {"B": "12000", "C": "3000"}, "10": {"B": "2000", "C": "1000"},
    "11c": {"C": "2500"}, "11e": {"D": "4000"}, "16": {"B": "6000", "C": "1500", "D": "500"},
    "22": {"C": "1500"}, "24e": {"C": "700"},
}
BEGIN = {"1": "20000", "10a": "50000", "10b": "10000", "17": "5000", "27": "45000",
         "28": "10000"}
END = {"1": "29000", "11": "4000", "10a": "50000", "10b": "11500", "17": "6000",
       "27": "52000", "28": "13500"}


def full():
    return form990(revenue=REVENUE, expenses=EXPENSES, beginning=BEGIN, end=END,
                   net_assets_style="fasb", all_columns=True,
                   part11_entries={"5": "500", "9": "4000"}, ubti_990t="2100")


class Revenue(unittest.TestCase):
    def test_part8_lines(self):
        p = part8(REVENUE)
        # 1h 45,000; 2g 21,500; 6d 8,000; 7d 1,000 - 1,000 = 0; 8c 3,500; 10c 1,200.
        self.assertEqual((p["1h"], p["2g"]["A"], p["6"]["d"], p["7"]["d"], p["8"]["c"],
                          p["10"]["c"]),
                         (D("45000.00"), D("21500.00"), D("8000.00"), D("0.00"),
                          D("3500.00"), D("1200.00")))
        # Line 12: A = 45,000 + 21,500 + 1,200 + 8,000 + 0 + 3,500 + 1,200 + 300 = 80,700;
        # B 24,800; C 9,700; D 1,200; B + C + D + 1h = 80,700.
        self.assertEqual((p["12"]["A"], p["12"]["B"], p["12"]["C"], p["12"]["D"]),
                         (D("80700.00"), D("24800.00"), D("9700.00"), D("1200.00")))


class Expenses(unittest.TestCase):
    def test_part9_all_columns(self):
        p = part9(EXPENSES, all_columns=True)
        self.assertEqual((p["25"]["A"], p["25"]["B"], p["25"]["C"], p["25"]["D"]),
                         (D("74700.00"), D("45000.00"), D("20200.00"), D("9500.00")))

    def test_part9_column_a_only(self):
        p = part9({"5": {"A": "1000"}, "24e": {"A": "250"}}, all_columns=False)
        self.assertEqual(p["25"], {"A": D("1250.00")})


class Whole(unittest.TestCase):
    def test_summary_and_reconciliation(self):
        r = full()
        p1 = r["part1"]
        # 7a = column (C) line 12 = 9,700; 10 = 1,200 + 0 + 0; 11 = 8,000 + 3,500 + 1,200 + 300.
        self.assertEqual((p1["7a"], p1["7b"], p1["8"], p1["9"], p1["10"], p1["11"], p1["12"]),
                         (D("9700.00"), D("2100.00"), D("45000.00"), D("21500.00"),
                          D("1200.00"), D("13000.00"), D("80700.00")))
        # 15 = 30,000 + 15,000 + 3,000; 17 = 2,500 + 8,000 + 1,500 + 700.
        self.assertEqual((p1["13"], p1["14"], p1["15"], p1["16a"], p1["16b"], p1["17"],
                          p1["18"], p1["19"]),
                         (D("10000.00"), D("0.00"), D("48000.00"), D("4000.00"),
                          D("9500.00"), D("12700.00"), D("74700.00"), D("6000.00")))
        self.assertEqual((p1["20"]["end"], p1["21"]["end"], p1["22"]["beginning"],
                          p1["22"]["end"]),
                         (D("71500.00"), D("6000.00"), D("55000.00"), D("65500.00")))
        p11 = r["part11"]
        # 6,000 + 55,000 + 500 + 4,000 = 65,500 = Part X line 32 (B).
        self.assertEqual((p11["3"], p11["4"], p11["10"]),
                         (D("6000.00"), D("55000.00"), D("65500.00")))
        self.assertEqual((r["part10"]["B"]["10c"], r["part10"]["B"]["16"]),
                         (D("38500.00"), D("71500.00")))

    def test_prior_year_column(self):
        r = form990(revenue=REVENUE, expenses=EXPENSES, beginning=BEGIN, end=END,
                    net_assets_style="fasb", all_columns=True,
                    part11_entries={"5": "500", "9": "4000"},
                    prior_year={"8": "40000", "9": "20000", "15": "50000", "17": "6000"})
        py = r["part1"]["prior_year"]
        self.assertEqual((py["12"], py["18"], py["19"]),
                         (D("60000.00"), D("56000.00"), D("4000.00")))

    def test_refusals(self):
        bad_revenue = (dict(REVENUE, **{"1g": "50000"}), dict(REVENUE, **{"6d": {"C": "7000"}}),
                       dict(REVENUE, **{"12": {"B": "1"}}))
        for rev in bad_revenue:
            with self.assertRaises(ValueError):
                part8(rev)
        for exp in ({"1": {"D": "5"}}, {"5": {"A": "5"}}, {"99": {"B": "1"}}):
            with self.assertRaises(ValueError):
                part9(exp, all_columns=True)
        with self.assertRaises(ValueError):  # 16 must equal 33
            part10(beginning=BEGIN, end=dict(END, **{"1": "29001"}), net_assets_style="fasb")
        with self.assertRaises(ValueError):  # FASB organizations don't use 29-31
            part10(beginning=BEGIN, end=dict(END, **{"29": "1", "1": "29001"}),
                   net_assets_style="fasb")
        with self.assertRaises(ValueError):  # Part XI line 10 must equal Part X line 32 (B)
            form990(revenue=REVENUE, expenses=EXPENSES, beginning=BEGIN, end=END,
                    net_assets_style="fasb", all_columns=True, part11_entries={"5": "500"})


if __name__ == "__main__":
    unittest.main()
