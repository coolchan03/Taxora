"""Schedule M-3 (Form 1065) Parts II and III (synthetic amounts)."""
import unittest
from decimal import Decimal

from taxora.form1065_m3_part23 import (PART2_INPUT_ROWS, PART3_INPUT_ROWS,
                                       PART2_CAPTIONS, PART3_CAPTIONS, reconcile_parts2_3)

Z = {"a": "0", "b": "0", "c": "0", "d": "0"}


def rows():
    p2 = {k: dict(Z) for k in PART2_INPUT_ROWS}
    p3 = {k: dict(Z) for k in PART3_INPUT_ROWS}
    # Income: interest 1,000 book = tax; deferred revenue 500 temporary.
    p2["11"] = {"a": "1000", "b": "0", "c": "0", "d": "1000"}
    p2["18"] = {"a": "2000", "b": "500", "c": "0", "d": "2500"}
    p2["25"] = {"a": "50000", "b": "0", "c": "0", "d": "50000"}
    # Expenses: depreciation book 4,000 tax 6,000; meals 1,000 half disallowed; fines 200.
    p3["25"] = {"a": "4000", "b": "2000", "c": "0", "d": "6000"}
    p3["6"] = {"a": "1000", "b": "0", "c": "-500", "d": "500"}
    p3["7"] = {"a": "200", "b": "0", "c": "-200", "d": "0"}
    return p2, p3


class M3Part23Tests(unittest.TestCase):
    def test_hand_computed_totals_and_ties(self):
        p2, p3 = rows()
        # Book: 1000 + 2000 + 50000 - (4000+1000+200) = 47800
        # Tax:  1000 + 2500 + 50000 - (6000+500+0)     = 47000
        r = reconcile_parts2_3(part2_rows=p2, part3_rows=p3, part1_line11="47800", analysis_line1="47000")
        self.assertTrue(r["reconciled"], r["diagnostics"])
        self.assertEqual(r["part3"]["31"], {"a": Decimal("5200.00"), "b": Decimal("2000.00"),
                                             "c": Decimal("-700.00"), "d": Decimal("6500.00")})
        self.assertEqual(r["part2"]["24"]["b"], Decimal("-2000.00"))
        self.assertEqual(r["part2"]["24"]["c"], Decimal("700.00"))
        self.assertEqual(r["part2"]["23"]["d"], Decimal("3500.00"))
        self.assertEqual(r["part2"]["26"]["a"], Decimal("47800.00"))
        self.assertEqual(r["part2"]["26"]["d"], Decimal("47000.00"))
        self.assertEqual(r["part2"]["26"]["b"] + r["part2"]["26"]["c"], Decimal("-800.00"))

    def test_mismatched_ties_and_row_identity_are_blockers(self):
        p2, p3 = rows()
        p3["25"]["d"] = "6100"
        r = reconcile_parts2_3(part2_rows=p2, part3_rows=p3, part1_line11="1", analysis_line1="2")
        self.assertFalse(r["reconciled"])
        locs = [d.location if hasattr(d, "location") else str(d) for d in r["diagnostics"]]
        self.assertEqual(len(r["diagnostics"]), 3)
        self.assertTrue(any("Part III line 25" in str(x) for x in locs))

    def test_disposition_lines_21a_to_21g(self):
        p2, p3 = rows()
        # Book gain 3,000 on 21a reversed in (b); tax: 2,500 Schedule D gain and 1,000 Form 4797 gain.
        p2["21a"] = {"a": "3000", "b": "-3000", "c": "0", "d": "0"}
        p2["21b"] = {"a": "0", "b": "2500", "c": "0", "d": "2500"}
        p2["21d"] = {"a": "0", "b": "1000", "c": "0", "d": "1000"}
        r = reconcile_parts2_3(part2_rows=p2, part3_rows=p3, part1_line11="50800", analysis_line1="50500")
        self.assertTrue(r["reconciled"], r["diagnostics"])
        p2["21a"] = {"a": "3000", "b": "0", "c": "0", "d": "3000"}
        p2["21b"] = {"a": "100", "b": "2400", "c": "0", "d": "2500"}
        r = reconcile_parts2_3(part2_rows=p2, part3_rows=p3, part1_line11="50900", analysis_line1="53500")
        self.assertEqual(len(r["diagnostics"]), 2, r["diagnostics"])
        self.assertTrue(any("21a column (d)" in str(d) for d in r["diagnostics"]))
        self.assertTrue(any("21b column (a)" in str(d) for d in r["diagnostics"]))

    def test_missing_unknown_and_reserved_rows_refused(self):
        p2, p3 = rows()
        del p2["7"]
        with self.assertRaisesRegex(ValueError, "line 7 is missing"):
            reconcile_parts2_3(part2_rows=p2, part3_rows=p3, part1_line11="0", analysis_line1="0")
        p2, p3 = rows()
        p2["23"] = dict(Z)
        with self.assertRaisesRegex(ValueError, "not an input line"):
            reconcile_parts2_3(part2_rows=p2, part3_rows=p3, part1_line11="0", analysis_line1="0")
        p2, p3 = rows()
        p3["22"] = {"a": "1", "b": "0", "c": "0", "d": "1"}
        with self.assertRaisesRegex(ValueError, "reserved"):
            reconcile_parts2_3(part2_rows=p2, part3_rows=p3, part1_line11="0", analysis_line1="0")
        p2, p3 = rows()
        p2["25"] = {"a": "1", "b": "1", "c": "0", "d": "2"}
        with self.assertRaisesRegex(ValueError, "no differences"):
            reconcile_parts2_3(part2_rows=p2, part3_rows=p3, part1_line11="0", analysis_line1="0")
        p2, p3 = rows()
        p3["1"] = {"a": "1", "b": "0", "c": "0"}
        with self.assertRaisesRegex(ValueError, "columns a, b, c and d"):
            reconcile_parts2_3(part2_rows=p2, part3_rows=p3, part1_line11="0", analysis_line1="0")

    def test_caption_tables_cover_every_printed_line(self):
        self.assertEqual(len(PART2_CAPTIONS), 32)
        self.assertEqual(len(PART3_CAPTIONS), 32)
        self.assertIn("reporting positive amounts as negative", PART3_CAPTIONS["31"])
        self.assertEqual(PART2_CAPTIONS["26"], "Reconciliation totals. Combine lines 23 through 25")


if __name__ == "__main__":
    unittest.main()
