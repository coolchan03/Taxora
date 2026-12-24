"""K-3 Part III Sections 1 and 5 (taxora/k2k3_part3_sections_1_5.py). Synthetic values, hand-checked.
Source: f1065sk3--2025.pdf Part III; i1065sk3--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.k2k3_part3_sections_1_5 import section1, section5

C0 = {c: "0" for c in "abcdef"}


def row(sic, **kw):
    return {"sic": sic, "columns": {**C0, **kw}}


G0 = {c: "0" for c in "abcdefg"}


class Section1Tests(unittest.TestCase):
    def test_hand_case_and_line_32_tie(self):
        # Receipts: 3571 a 500,000 c 100,000; 7372 a 50,000. R&E in US: 3571 a 40,000 d 10,000;
        # outside: 3571 b 5,000. Line 2 total = 55,000 = Part II line 32.
        r = section1(gross_receipts=[row("3571", a="500000.00", c="100000.00"),
                                     row("7372", a="50000.00")],
                     rd_us=[row("3571", a="40000.00", d="10000.00")],
                     rd_foreign=[row("3571", b="5000.00")], part2_line32_total="55000.00",
                     reviewed=True)
        self.assertEqual(r["line1_by_column"]["a"], D("550000.00"))
        self.assertEqual(r["line1_by_column"]["g"], D("650000.00"))
        self.assertEqual(r["line2A_by_column"]["d"], D("10000.00"))
        self.assertEqual(r["line2A_by_column"]["g"], D("50000.00"))
        self.assertEqual(r["line2B_by_column"]["g"], D("5000.00"))
        self.assertEqual(r["line2_total"], D("55000.00"))

    def test_refusals(self):
        ok = dict(gross_receipts=[], rd_us=[], rd_foreign=[], part2_line32_total="0",
                  reviewed=True)
        with self.assertRaisesRegex(ValueError, "line 32"):
            section1(**{**ok, "rd_us": [row("3571", a="1.00")]})
        with self.assertRaisesRegex(ValueError, "four digits"):
            section1(**{**ok, "gross_receipts": [row("35")]})
        with self.assertRaisesRegex(ValueError, "twice"):
            section1(**{**ok, "gross_receipts": [row("3571"), row("3571")]})
        with self.assertRaisesRegex(ValueError, "at most 3"):
            section1(**{**ok, "rd_us": [row(str(1000 + i)) for i in range(4)]})
        with self.assertRaises(ValueError):
            section1(**{**ok, "gross_receipts": [{"sic": "3571", "columns": {"a": "0"}}]})
        with self.assertRaises(ValueError):
            section1(**{**ok, "reviewed": False})


class Section5Tests(unittest.TestCase):
    def test_hand_case(self):
        r = section5(positive={**G0, "a": "1000.00", "d": "250.00", "g": "50.00"},
                     negative={**G0, "b": "300.00"}, reviewed=True)
        self.assertEqual(r["1"]["h"], D("1300.00"))
        self.assertEqual(r["2"]["h"], D("300.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "reserved"):
            section5(positive=G0, negative=G0, reserved_3="1.00", reviewed=True)
        with self.assertRaises(ValueError):
            section5(positive={**G0, "a": "-1.00"}, negative=G0, reviewed=True)
        with self.assertRaisesRegex(ValueError, "columns"):
            section5(positive={"a": "0"}, negative=G0, reviewed=True)
        with self.assertRaises(ValueError):
            section5(positive=G0, negative=G0, reviewed=False)


if __name__ == "__main__":
    unittest.main()
