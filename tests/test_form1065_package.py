"""Assembled Form 1065 text preview (synthetic)."""
import unittest

from taxora.form1065_header import header
from taxora.form1065_print import build_k1_print, build_page_print
from taxora.form1065_package import assemble
from taxora.form1065_schedule_b import schedule_b
from taxora.form1065_schedule_b10 import question_10
from tests.test_form1065_schedule_b import base


def hdr(partners):
    return header({"A": "Consulting", "B": "Services", "C": "541600", "D": "00-0000001", "E": "2020-01-15",
                   "F": "1000.00", "G": [], "H": "1", "H_other": None, "partners_during_year": partners, "J": False})


def k1(amount):
    return build_k1_print(("1",), {"1": amount}, {"1": "Ordinary business income (loss)"})


PAGE1 = build_page_print("Form 1065 page 1", ("1a",), {"1a": "1000.00"}, {"1a": "Gross receipts or sales"})


class Package(unittest.TestCase):
    def test_small_partnership_set(self):
        b = base()
        b["4"] = True
        out = assemble(header=hdr(["P1", "P2"]), page1=PAGE1,
                       schedule_b=schedule_b(b, question_10(section_754_election=False, effective_date=None)),
                       k1s={"P1": k1("500.00"), "P2": k1("500.00")})
        self.assertNotIn("Schedule L", out["open_parts"])
        self.assertIn("Schedule K (Partners' Distributive Share Items)", out["open_parts"])
        self.assertFalse(out["complete"])
        self.assertIn("Schedule K-1 for partner P2", out["text"])

    def test_schedules_required_without_question_4(self):
        out = assemble(header=hdr(["P1", "P2"]), page1=PAGE1,
                       schedule_b=schedule_b(base(), question_10(section_754_election=False, effective_date=None)),
                       k1s={"P1": k1("500.00"), "P2": k1(None)})
        self.assertIn("Schedule M-2", out["open_parts"])
        self.assertIn("MISSING", out["text"])

    def test_k1_count_must_match_item_i(self):
        with self.assertRaises(ValueError):
            assemble(header=hdr(["P1", "P2", "P3"]), page1=PAGE1,
                     schedule_b=schedule_b(base(), question_10(section_754_election=False, effective_date=None)),
                     k1s={"P1": k1("1.00"), "P2": k1("1.00")})
        with self.assertRaises(ValueError):
            assemble(header=hdr(["P1", "P2"]), page1=PAGE1,
                     schedule_b=schedule_b(base(), question_10(section_754_election=False, effective_date=None)),
                     k1s={"P1": k1("1.00"), "P9": k1("1.00")})


if __name__ == "__main__":
    unittest.main()
