"""Form 706 (2025) Worksheet TG and the Line 4 and Line 7 Worksheets (taxora/form706_prior_gifts.py),
worked by hand from i706--2025.pdf (Rev. 9-2025) Table A, the Taxable Gift Amount Table and the Table
of Basic Exclusion Amounts."""
import unittest
from decimal import Decimal as D

from taxora.form706_prior_gifts import basic_exclusion, gift_amount, prior_gifts


def period(p, b, c="0", d="0", e="0", f="0", h="0"):
    return {"period": p, "b": b, "c": c, "d": d, "e": e, "f": f, "h": h}


class PriorGiftTests(unittest.TestCase):
    def test_two_periods(self):
        # 2015: gifts 6,000,000; Table A tax 2,345,800; credit on 5,430,000 = 2,117,800; tax payable
        # 228,000; (q) = 5,430,000 so (r) = 570,000. 2020: cumulative 13,000,000, tax 5,145,800, the
        # period's tax 2,800,000; credit on 11,580,000 = 4,577,800 less 2,117,800 used = 2,460,000;
        # tax payable 340,000; (p) 4,805,800 gives (q) 12,150,000 and (r) 850,000.
        r = prior_gifts(pre_1977="0", periods=[period("2015", "6000000"), period("2020", "7000000")],
                        reviewed=True)
        a = r["line7_part_a"]
        self.assertEqual([(c["f"], c["k"], c["n"], c["o"], c["q"], c["r"]) for c in a],
                         [(D("2345800.00"), D("2117800.00"), D("2117800.00"), D("228000.00"),
                           D("5430000.00"), D("570000.00")),
                          (D("5145800.00"), D("4577800.00"), D("2460000.00"), D("340000.00"),
                           D("12150000.00"), D("850000.00"))])
        self.assertEqual((r["part2_line4"], r["part2_line7"], r["section_c_line2"]),
                         (D("13000000.00"), D("568000.00"), D("1420000.00")))

    def test_quarter_specific_exemption_and_special_treatment(self):
        # 1978-2: gifts 200,000 (10,000 of them special-treatment split gifts, 3,000 tax paid on them);
        # tax 54,800; credit on 134,000 = 34,000 less 20% of a 30,000 specific exemption = 28,000; tax
        # payable 26,800; (q) = 100,000 + 4,200 / 30% = 114,000; (r) 86,000. Line 4 = 200,000 - 10,000;
        # line 7 = 26,800 - 3,000.
        r = prior_gifts(pre_1977="0", specific_exemption_1976="30000",
                        periods=[period("1978-2", "200000", d="10000", e="3000")], reviewed=True)
        c = r["line7_part_a"][0]
        self.assertEqual((c["f"], c["i"], c["k"], c["o"], c["q"], c["r"]),
                         (D("54800.00"), D("134000.00"), D("28000.00"), D("26800.00"), D("114000.00"),
                          D("86000.00")))
        self.assertEqual((r["part2_line4"], r["line7_part_b"]["3"], r["part2_line7"]),
                         (D("190000.00"), D("23800.00"), D("23800.00")))

    def test_pre_1977_gifts_raise_the_later_rates(self):
        # 1,000,000 of pre-1977 gifts: the 2010 column starts at (c) 1,000,000 and (e) 345,800.
        r = prior_gifts(pre_1977="1000000", periods=[period("2010", "500000")], reviewed=True)
        c = r["line7_part_a"][0]
        self.assertEqual((c["c"], c["e"], c["g"], c["o"]), (D("1000000.00"), D("345800.00"), D("200000.00"),
                                                            D("0.00")))
        self.assertEqual(r["part2_line4"], D("500000.00"))

    def test_tables_and_refusals(self):
        self.assertEqual((basic_exclusion("1977-2"), basic_exclusion("1977-3"), basic_exclusion("1990")),
                         (D("30000"), D("120667"), D("600000")))
        self.assertEqual(gift_amount(D("345800")), D("1000000.00"))
        for periods in ([period("2020", "1"), period("2015", "1")], [period("1990-2", "1")],
                        [period("1976", "1")], [period("2015", "10", c="6", d="5")],
                        [period("1980", "1")],  # 1977-1981 gifts go by quarter
                        [period("2015", "1000", d="1000", e="10")]):  # column e over Part B line 1 (0)
            with self.subTest(periods=periods), self.assertRaises(ValueError):
                prior_gifts(pre_1977="0", periods=periods, reviewed=True)


if __name__ == "__main__":
    unittest.main()
