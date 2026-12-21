import unittest
from decimal import Decimal as D

from taxora.state_ga_schedule3 import compute_schedule3


def example_lines():
    """2025 IT-511 page 27 worked example (nonresident, single, 48,000 wages + 4,000 interest)."""
    return {
        "1": {"a": "48000", "b": "11453"},
        "2": {"a": "4000", "b": "954"},
        "3": {"a": "0"},
        "4": {"a": "0"},
        "6": {"a": "2000", "b": "2000"},
        "7": {"a": "-500", "b": "0"},
    }


def one_line(columns):
    lines = {"2": {"a": "0"}, "3": {"a": "0"}, "4": {"a": "0"}, "6": {"a": "0"}, "7": {"a": "0"}}
    lines["1"] = columns
    return lines


class GaSchedule3Tests(unittest.TestCase):
    def test_booklet_example_matches_every_printed_line(self):
        # Page 27: A/B/C lines 1-2, totals 52,000 / 12,407 / 39,593; line 8 49,500 / 10,407 / 39,093;
        # line 9 78.98%; line 10 12,000; line 11 4,000; line 12 16,000; line 13 12,637; line 14 26,456.
        r = compute_schedule3(status="single", lines=example_lines(), dependents=1, reviewed=True)
        self.assertEqual(r["line1"], {"a": D("48000.00"), "b": D("11453.00"), "c": D("36547.00")})
        self.assertEqual(r["line2"], {"a": D("4000.00"), "b": D("954.00"), "c": D("3046.00")})
        self.assertEqual(r["line5"], {"a": D("52000.00"), "b": D("12407.00"), "c": D("39593.00")})
        self.assertEqual(r["line6"], {"a": D("2000.00"), "b": D("2000.00"), "c": D("0.00")})
        self.assertEqual(r["line7"], {"a": D("-500.00"), "b": D("0.00"), "c": D("-500.00")})
        self.assertEqual(r["line8"], {"a": D("49500.00"), "b": D("10407.00"), "c": D("39093.00")})
        self.assertEqual(r["line9"], D("78.98"))          # 39,093 / 49,500 = 78.9757...% -> 78.98%
        self.assertEqual(r["itemizing"], False)
        self.assertEqual(r["line10"], D("12000.00"))
        self.assertEqual(r["line11"], D("4000.00"))
        self.assertEqual(r["line12"], D("16000.00"))
        self.assertEqual(r["line13"], D("12637"))         # 16,000 x 78.98% = 12,636.80 -> 12,637
        self.assertEqual(r["line14"], D("26456.00"))      # 39,093 - 12,637
        for col in "abc":
            self.assertEqual(r["line5"][col], r["line1"][col] + r["line2"][col] + r["line3"][col] + r["line4"][col])
            self.assertEqual(r["line8"][col], r["line5"][col] - r["line6"][col] + r["line7"][col])

    def test_any_two_columns_resolve_the_third(self):
        # a and c given -> b = a - c
        r = compute_schedule3(status="single", lines=one_line({"a": "100", "c": "30"}), reviewed=True)
        self.assertEqual(r["line1"], {"a": D("100.00"), "b": D("70.00"), "c": D("30.00")})
        # b and c given -> a = b + c
        r = compute_schedule3(status="single", lines=one_line({"b": "30", "c": "70"}), reviewed=True)
        self.assertEqual(r["line1"], {"a": D("100.00"), "b": D("30.00"), "c": D("70.00")})
        # all three given and equal
        r = compute_schedule3(status="single", lines=one_line({"a": "100", "b": "30", "c": "70"}), reviewed=True)
        self.assertEqual(r["line1"]["c"], D("70.00"))
        # all three given but A is not B + C
        with self.assertRaises(ValueError):
            compute_schedule3(status="single", lines=one_line({"a": "100", "b": "30", "c": "60"}), reviewed=True)

    def test_line_9_printed_edge_rules(self):
        # Federal AGI (column A) zero or negative -> 100% (also when both are zero or negative).
        for columns in ({"a": "-1000", "b": "-1100", "c": "100"}, {"a": "0", "b": "0", "c": "0"},
                        {"a": "-500", "b": "-500", "c": "0"}):
            r = compute_schedule3(status="single", lines=one_line(columns), reviewed=True)
            self.assertEqual(r["line9"], D("100"), columns)
            self.assertEqual(r["line13"], D("12000"))      # 100% of the standard deduction
        # Georgia AGI (column C) zero or negative with positive Federal AGI -> 0%.
        for columns in ({"a": "1000", "b": "1000", "c": "0"}, {"a": "1000", "b": "1200", "c": "-200"}):
            r = compute_schedule3(status="single", lines=one_line(columns), reviewed=True)
            self.assertEqual(r["line9"], D("0"), columns)
            self.assertEqual(r["line13"], D("0"))
            self.assertEqual(r["line14"], D(columns["c"]))
        # Ratio above 100% is capped at 100% (the printed line says it cannot exceed 100%).
        r = compute_schedule3(status="single", lines=one_line({"a": "100", "b": "-50", "c": "150"}), reviewed=True)
        self.assertEqual(r["line9"], D("100"))
        # Rounded half up to two decimals: 200 / 300 = 66.666...% -> 66.67%.
        r = compute_schedule3(status="single", lines=one_line({"a": "300", "b": "100", "c": "200"}), reviewed=True)
        self.assertEqual(r["line9"], D("66.67"))
        self.assertEqual(r["line13"], D("8000"))          # 12,000 x 66.67% = 8,000.40 -> 8,000
        self.assertEqual(r["line14"], D("-7800.00"))

    def test_deductions_itemizing_and_dependents(self):
        # Standard deduction by filing status: $24,000 married filing jointly, $12,000 otherwise.
        for status, amount in (("mfj", D("24000.00")), ("single", D("12000.00")), ("mfs", D("12000.00")),
                               ("hoh", D("12000.00")), ("qss", D("12000.00"))):
            r = compute_schedule3(status=status, lines=example_lines(), reviewed=True)
            self.assertEqual(r["line10"], amount, status)
        # Itemized: Federal Schedule A reduced by other-state income taxes and non-Georgia expenses.
        r = compute_schedule3(status="single", lines=example_lines(), itemizing=True, itemized_deductions="30000",
                              itemized_reduction="2500", dependents=2, reviewed=True)
        self.assertEqual(r["line10"], D("27500.00"))
        self.assertEqual(r["line11"], D("8000.00"))
        self.assertEqual(r["line12"], D("35500.00"))
        self.assertEqual(r["line13"], D("28038"))         # 35,500 x 78.98% = 28,037.90 -> 28,038
        self.assertEqual(r["line14"], D("11055.00"))
        # Itemized with no reduction.
        r = compute_schedule3(status="single", lines=example_lines(), itemizing=True, itemized_deductions="30000",
                              reviewed=True)
        self.assertEqual(r["line10"], D("30000.00"))
        for kw in (dict(itemizing=True),                                      # itemizing without line 10
                   dict(itemizing=True, itemized_deductions="30000", itemized_reduction="30001"),
                   dict(itemizing=True, itemized_deductions="30000", itemized_reduction="-1"),
                   dict(itemized_deductions="30000"),                         # itemized amount while not itemizing
                   dict(itemized_reduction="10")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_schedule3(status="single", lines=example_lines(), reviewed=True, **kw)

    def test_refusals(self):
        good = example_lines()
        cases = []
        missing = dict(good)
        del missing["7"]
        cases.append(dict(lines=missing))
        cases.append(dict(lines={**good, "5": {"a": "1"}}))
        cases.append(dict(lines={**good, "1": "not a mapping"}))
        cases.append(dict(lines={**good, "1": {}}))
        cases.append(dict(lines={**good, "1": {"a": "100"}}))                 # one nonzero column only
        cases.append(dict(lines={**good, "1": {"a": "1", "b": "2", "d": "3"}}))
        cases.append(dict(lines={**good, "1": {"a": "abc", "b": "0"}}))
        cases.append(dict(lines={**good, "1": {"a": "1.234", "b": "0"}}))
        cases.append(dict(lines="not a mapping"))
        cases.append(dict(status="xx"))
        cases.append(dict(dependents=-1))
        cases.append(dict(dependents=True))
        cases.append(dict(dependents="1"))
        cases.append(dict(itemizing="yes"))
        cases.append(dict(reviewed=False))
        cases.append(dict(reviewed=1))
        for kw in cases:
            args = dict(status="single", lines=good, dependents=0, reviewed=True)
            args.update(kw)
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_schedule3(**args)


if __name__ == "__main__":
    unittest.main()
