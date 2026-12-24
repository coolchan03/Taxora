"""Schedule D (taxora/form990_schedule_d.py), hand-checked."""
import unittest
from decimal import Decimal as D

from taxora.form990_schedule_d import part5, part6, part11, part12

Z = {"a": "0", "b": "0", "c": "0", "d": "0", "e": "0", "f": "0"}


class DTests(unittest.TestCase):
    def test_part5(self):
        cur = {"a": "1000000", "b": "50000", "c": "-20000", "d": "30000", "e": "10000", "f": "5000"}
        r = part5(columns=[cur, Z, Z, Z, Z], percentages={"a": "10", "b": "70", "c": "20"}, reviewed=True)
        self.assertEqual(r["1g"][0], D("985000.00"))  # 1,000,000 + 50,000 - 20,000 - 30,000 - 10,000 - 5,000
        with self.assertRaisesRegex(ValueError, "total 100"):
            part5(columns=[cur, Z, Z, Z, Z], percentages={"a": "10", "b": "70", "c": "10"}, reviewed=True)

    def test_part6_ties(self):
        rows = {"1a": {"a": "100000", "b": "400000", "c": "0"}, "1b": {"a": "0", "b": "900000", "c": "300000"},
                "1c": {"a": "0", "b": "0", "c": "0"}, "1d": {"a": "50000", "b": "250000", "c": "100000"},
                "1e": {"a": "0", "b": "0", "c": "0"}}
        # (a)+(b) = 1,700,000; (c) = 400,000; (d) = 1,300,000.
        r = part6(rows=rows, form990_10a="1700000", form990_10b="400000", form990_10c_b="1300000", reviewed=True)
        self.assertEqual((r["total_d"], r["column_d"]["1b"]), (D("1300000.00"), D("600000.00")))
        for kw in (dict(form990_10a="1700001"), dict(form990_10b="1"), dict(form990_10c_b="1299999")):
            args = dict(form990_10a="1700000", form990_10b="400000", form990_10c_b="1300000")
            args.update(kw)
            with self.assertRaises(ValueError):
                part6(rows=rows, reviewed=True, **args)
        bad = dict(rows, **{"1a": {"a": "1", "b": "0", "c": "1"}})
        with self.assertRaisesRegex(ValueError, "Land"):
            part6(rows=bad, form990_10a="1", form990_10b="1", form990_10c_b="0", reviewed=True)

    def test_part11_and_12(self):
        r = part11(line1="5000000", lines2={"a": "100000", "b": "50000", "c": "0", "d": "0"},
                   lines4={"a": "20000", "b": "0"}, form990_part1_line12="4870000", reviewed=True)
        self.assertEqual((r["2e"], r["3"], r["4c"], r["5"]), (D("150000.00"), D("4850000.00"), D("20000.00"),
                                                              D("4870000.00")))
        with self.assertRaisesRegex(ValueError, "line 5 must equal"):
            part11(line1="5000000", lines2={"a": "0", "b": "0", "c": "0", "d": "0"}, lines4={"a": "0", "b": "0"},
                   form990_part1_line12="4999999", reviewed=True)
        r = part12(line1="4000000", lines2={"a": "10000", "b": "0", "c": "0", "d": "0"},
                   lines4={"a": "0", "b": "5000"}, form990_part1_line18="3995000", reviewed=True)
        self.assertEqual(r["5"], D("3995000.00"))

    def test_missing_and_unreviewed(self):
        with self.assertRaises(ValueError):
            part11(line1="1", lines2={"a": None, "b": "0", "c": "0", "d": "0"}, lines4={"a": "0", "b": "0"},
                   form990_part1_line12="1", reviewed=True)
        with self.assertRaises(ValueError):
            part12(line1="1", lines2={"a": "0", "b": "0", "c": "0", "d": "0"}, lines4={"a": "0", "b": "0"},
                   form990_part1_line18="1", reviewed=False)


if __name__ == "__main__":
    unittest.main()
