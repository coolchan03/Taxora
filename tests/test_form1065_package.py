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

    def test_schedule_k_analysis_and_m1_tie(self):
        from taxora.form1065_schedule_k_print import CAPTIONS, analysis, schedule_k
        from taxora.form1065_schedule_print import schedule_m1_print
        k = schedule_k({**{x: "0.00" for x in CAPTIONS}, "1": "1000.00"})
        cols = {c: "0.00" for c in ("corporate", "individual_active", "individual_passive", "partnership",
                                    "exempt_organization", "nominee_other")}
        a = analysis(k, {"general": dict(cols, individual_active="1000.00"), "limited": cols})
        b = base()
        b["4"] = True
        args = dict(header=hdr(["P1", "P2"]), page1=PAGE1,
                    schedule_b=schedule_b(b, question_10(section_754_election=False, effective_date=None)),
                    k1s={"P1": k1("500.00"), "P2": k1("500.00")}, schedule_k=k, net_income_analysis=a)
        out = assemble(**args)
        self.assertTrue(out["complete"])
        self.assertIn("Analysis of Net Income (Loss) per Return", out["text"])
        m1 = schedule_m1_print(net_income_per_books="900.00", income_on_k_not_books="0", guaranteed_payments="0",
                               expenses_on_books_not_on_k="0", tax_exempt_interest="0", deductions_on_k_not_books="0")
        with self.assertRaises(ValueError):
            assemble(**args, schedule_m1=m1)

    def test_k1_count_must_match_item_i(self):
        with self.assertRaises(ValueError):
            assemble(header=hdr(["P1", "P2", "P3"]), page1=PAGE1,
                     schedule_b=schedule_b(base(), question_10(section_754_election=False, effective_date=None)),
                     k1s={"P1": k1("1.00"), "P2": k1("1.00")})
        with self.assertRaises(ValueError):
            assemble(header=hdr(["P1", "P2"]), page1=PAGE1,
                     schedule_b=schedule_b(base(), question_10(section_754_election=False, effective_date=None)),
                     k1s={"P1": k1("1.00"), "P9": k1("1.00")})


class PackageScheduleB1(unittest.TestCase):
    def test_b1_required_after_question_2b(self):
        from taxora.form1065_schedule_b1 import schedule_b1
        a = base()
        a.update({"4": True, "2b": True})
        sb = schedule_b(a, question_10(section_754_election=False, effective_date=None))
        kw = dict(header=hdr(["P1", "P2"]), page1=PAGE1, schedule_b=sb,
                  k1s={"P1": k1("500.00"), "P2": k1("500.00")})
        self.assertIn("Schedule B-1 (Information on Partners Owning 50% or More of the Partnership)",
                      assemble(**kw)["open_parts"])
        b1 = schedule_b1(schedule_b=sb, entities=[], individuals_or_estates=[
            {"name": "P1", "owner_type": "individual", "identifying_number": None,
             "country_of_citizenship": "United States", "max_percent": "50"}])
        out = assemble(schedule_b1=b1, **kw)
        self.assertFalse(any("B-1" in p for p in out["open_parts"]))
        self.assertIn("SCHEDULE B-1 (Form 1065)", out["text"])

    def test_b2_line_1_matches_item_i(self):
        from taxora.form1065_schedule_b2 import schedule_b2
        a = base()
        a.update({"4": True, "33": True, "33_schedule_b2_total": 2})
        sb = schedule_b(a, question_10(section_754_election=False, effective_date=None))
        kw = dict(header=hdr(["P1", "P2"]), page1=PAGE1, schedule_b=sb,
                  k1s={"P1": k1("500.00"), "P2": k1("500.00")})
        self.assertIn("Schedule B-2 (Election Out of the Centralized Partnership Audit Regime)",
                      assemble(**kw)["open_parts"])
        b2 = schedule_b2(schedule_b=sb, partners=[{"name": "P1", "tin": "000-00-0001", "type": "I"},
                                                   {"name": "P2", "tin": "000-00-0002", "type": "I"}],
                         s_corporation_shareholders={}, return_filed_on="2026-03-16")
        out = assemble(schedule_b2=b2, **kw)
        self.assertFalse(any("B-2" in p for p in out["open_parts"]))
        self.assertIn("Notify each partner of the election by 2026-04-15.", out["text"])


    def test_schedule_k_line_2_ties_to_form_8825(self):
        from taxora.form1065_schedule_k_print import schedule_k
        from taxora.form8825 import calculate
        from taxora.individual_payroll import digest
        from tests.test_form1065_schedule_k_print import full
        from tests.test_form8825 import prop, q
        a = base()
        a["4"] = True
        kw = dict(header=hdr(["P1", "P2"]), page1=PAGE1,
                  schedule_b=schedule_b(a, question_10(section_754_election=False, effective_date=None)),
                  k1s={"P1": k1("500.00"), "P2": k1("500.00")})
        sk = schedule_k(full(**{"2": "12000.00"}))
        self.assertIn("Form 8825 (Rental Real Estate Income and Expenses)", assemble(schedule_k=sk, **kw)["open_parts"])
        x = q([prop("P1")])
        f = calculate(x, digest(x))
        out = assemble(schedule_k=sk, form8825=f, **kw)
        self.assertFalse(any("8825" in p for p in out["open_parts"]))
        with self.assertRaises(ValueError):
            assemble(schedule_k=schedule_k(full(**{"2": "1.00"})), form8825=f, **kw)


    def test_schedule_k_lines_8_and_9a_tie_to_schedule_d(self):
        from taxora.form1065_schedule_d import calculate
        from taxora.form1065_schedule_k_print import schedule_k
        from taxora.individual_payroll import digest
        from tests.test_form1065_schedule_d import ZERO, q as dq
        from tests.test_form1065_schedule_k_print import full
        a = base()
        a["4"] = True
        kw = dict(header=hdr(["P1", "P2"]), page1=PAGE1,
                  schedule_b=schedule_b(a, question_10(section_754_election=False, effective_date=None)),
                  k1s={"P1": k1("500.00"), "P2": k1("500.00")})
        sk = schedule_k(full(**{"8": "100.00", "9a": "25.00"}))
        self.assertIn("Schedule D (Form 1065) (Capital Gains and Losses)", assemble(schedule_k=sk, **kw)["open_parts"])
        x = dq(amounts=dict(ZERO, **{"5": "100.00", "14": "25.00"}))
        d = calculate(x, digest(x))
        self.assertFalse(any("Schedule D" in p for p in assemble(schedule_k=sk, schedule_d=d, **kw)["open_parts"]))
        with self.assertRaises(ValueError):
            assemble(schedule_k=schedule_k(full(**{"8": "100.00", "9a": "20.00"})), schedule_d=d, **kw)


if __name__ == "__main__":
    unittest.main()
