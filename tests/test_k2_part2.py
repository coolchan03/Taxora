"""Schedule K-2 Part II and the partners' Schedule K-3 Part II (synthetic facts).

Hand checks follow the 2025 Partnership Instructions for Schedules K-2 and K-3 (Form 1065)
(i1065s23--2025.pdf), Examples 9 and 10, pages 13-14, and the 2025 Schedule K-2 lines 24, 54, 55.
"""
from decimal import Decimal as D
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.k2_part2 import build, schedules_k3


def it(line, column, amount, country=None, **kw):
    out = {"line": line, "column": column, "amount": amount}
    if country is not None:
        out["country"] = country
    out.update(kw)
    return out


EXAMPLE_9 = [it("2", "d", "10000.00", "AA"), it("2", "d", "15000.00", "YY")]
EXAMPLE_10 = [it("11", "a", "1000.00", "US"), it("11", "c", "400.00", "FR"),
              it("11", "c", "-300.00", "CA"), it("11", "c", "-200.00", "HA")]


class Section1(unittest.TestCase):
    def test_example_9_services_by_country(self):
        r = build(EXAMPLE_9)
        rows = r["lines"]["2"]["rows"]
        self.assertEqual([(x["country"], x["d"], x["g"]) for x in rows],
                         [("AA", D("10000.00"), D("10000.00")), ("YY", D("15000.00"), D("15000.00"))])
        self.assertEqual(r["lines"]["24"]["total"]["d"], D("25000.00"))

    def test_example_10_short_term_gains_total_900(self):
        r = build(EXAMPLE_10)
        line = r["lines"]["11"]
        self.assertEqual(line["total"]["a"], D("1000.00"))
        self.assertEqual(line["total"]["c"], D("-100.00"))   # 400 - 300 - 200
        self.assertEqual(line["total"]["g"], D("900.00"))    # the example's total
        self.assertEqual([x["country"] for x in line["rows"]], ["CA", "FR", "HA", "US"])
        self.assertTrue(any("rows past C" in n for n in r["review"]))

    def test_line_24_combines_countries_across_lines(self):
        r = build(EXAMPLE_9 + [it("6", "c", "500.00", "AA"), it("6", "a", "200.00", "US"),
                               it("5", "a", "300.00")])
        line24 = r["lines"]["24"]
        aa = next(x for x in line24["rows"] if x["country"] == "AA")
        self.assertEqual((aa["c"], aa["d"], aa["g"]), (D("500.00"), D("10000.00"), D("10500.00")))
        # total: 25,000 + 700 + 300 (line 5 has no country rows)
        self.assertEqual(line24["total"]["g"], D("26000.00"))
        self.assertEqual(sum(x["g"] for x in line24["rows"]), D("25700.00"))
        self.assertTrue(any("Lines 5" in n for n in r["review"]))


class Section2(unittest.TestCase):
    def test_lines_54_and_55(self):
        items = EXAMPLE_9 + [it("1", "a", "40000.00", "US"),
                             it("25", "a", "12000.00"), it("26", "d", "6000.00"),
                             it("32", "a", "1500.00", sic="3571"), it("41", "f", "800.00")]
        r = build(items)
        l54, l55 = r["lines"]["54"]["total"], r["lines"]["55"]["total"]
        self.assertEqual((l54["a"], l54["d"], l54["f"], l54["g"]),
                         (D("13500.00"), D("6000.00"), D("800.00"), D("20300.00")))
        # line 24: a 40,000, d 25,000, g 65,000; line 55 = 24 - 54
        self.assertEqual((l55["a"], l55["d"], l55["f"], l55["g"]),
                         (D("26500.00"), D("19000.00"), D("-800.00"), D("44700.00")))
        self.assertEqual(r["lines"]["32"]["rows"][0]["sic"], "3571")


class Refusals(unittest.TestCase):
    def check(self, items, text, **kw):
        with self.assertRaisesRegex(WorkpaperError, text):
            build(items, **kw)

    def test_rules(self):
        self.check([it("9", "a", "1.00", "US")], "reserved")
        self.check([it("24", "a", "1.00", "US")], "figured")
        self.check([it("6", "a", "1.00", "FR")], "takes the code US")
        self.check([it("6", "c", "1.00", "US")], "foreign country")
        self.check([it("6", "c", "1.00", "XX")], "foreign country")
        self.check([it("6", "a", "1.00", "XX")], "takes the code US")
        self.check([it("6", "c", "1.00", "OC")], "OC")
        self.check([it("6", "c", "1.00")], "two-letter")
        self.check([it("16", "f", "1.00", "FR")], "no country")
        self.check([it("32", "a", "1.00")], "SIC")
        self.check([it("6", "e", "1.00", "IR")], "category code")
        self.check([it("6", "g", "1.00", "US")], "a, b, c")
        self.check([it("6", "a", "1.001", "US")], "cent")

    def test_xx_allowed_in_column_f(self):
        r = build([it("11", "f", "250.00", "XX")])
        self.assertEqual(r["lines"]["11"]["rows"][0]["country"], "XX")
        r = build([it("6", "e", "90.00", "IR")], category_code="901j")
        self.assertEqual(r["category_code"], "901j")


class K3(unittest.TestCase):
    def test_shares_add_up_to_k2(self):
        items = EXAMPLE_10 + [it("25", "a", "100.01")]
        third = {"numerator": 1, "denominator": 3}
        r = schedules_k3(items, {"A": third, "B": third, "C": third})
        k3 = r["k3"]
        # 1,000.00 / 3: 333.34 to the first by ID, 333.33 to the others
        self.assertEqual([k3[p]["lines"]["11"]["total"]["a"] for p in "ABC"],
                         [D("333.34"), D("333.33"), D("333.33")])
        for key in ("24", "54", "55"):
            self.assertEqual(sum(k3[p]["lines"][key]["total"]["g"] for p in "ABC"),
                             r["k2"]["lines"][key]["total"]["g"])

    def test_special_allocation_for_one_line(self):
        half = {"numerator": 1, "denominator": 2}
        r = schedules_k3(EXAMPLE_9 + [it("6", "a", "100.00", "US")], {"A": half, "B": half},
                         special={"6": {"A": {"numerator": 1, "denominator": 1},
                                        "B": {"numerator": 0, "denominator": 1}}})
        self.assertEqual(r["k3"]["A"]["lines"]["6"]["total"]["a"], D("100.00"))
        self.assertEqual(r["k3"]["B"]["lines"]["6"]["total"]["a"], D("0.00"))
        self.assertEqual(r["k3"]["B"]["lines"]["2"]["total"]["d"], D("12500.00"))

    def test_shares_must_total_one(self):
        with self.assertRaisesRegex(WorkpaperError, "add up to 1"):
            schedules_k3(EXAMPLE_9, {"A": {"numerator": 1, "denominator": 3}})


if __name__ == "__main__":
    unittest.main()


class Form1120S(unittest.TestCase):
    """Schedule K-2 (Form 1120-S) 2025 Part II: line 5 reserved, line 19 by country, line 21 total only."""

    def test_line_rules(self):
        with self.assertRaisesRegex(WorkpaperError, "reserved"):
            build([it("5", "a", "1.00")], form="1120s")
        r = build([it("19", "c", "300.00", "DE"), it("21", "c", "200.00")], form="1120s")
        self.assertEqual(r["lines"]["19"]["rows"][0]["country"], "DE")
        self.assertEqual(r["lines"]["24"]["total"]["g"], D("500.00"))
        self.assertEqual(sum(x["g"] for x in r["lines"]["24"]["rows"]), D("300.00"))
        with self.assertRaisesRegex(WorkpaperError, "no country"):
            build([it("21", "c", "1.00", "DE")], form="1120s")
        with self.assertRaisesRegex(WorkpaperError, "reserved"):
            build([it("19", "c", "1.00", "DE")])    # reserved on the 2025 Form 1065 Schedule K-2

    def test_shareholder_weights(self):
        from fractions import Fraction
        r = schedules_k3(EXAMPLE_9, {"S1": Fraction(2, 3), "S2": Fraction(1, 3)}, form="1120s")
        self.assertEqual([r["k3"][p]["lines"]["2"]["total"]["d"] for p in ("S1", "S2")],
                         [D("16666.67"), D("8333.33")])
