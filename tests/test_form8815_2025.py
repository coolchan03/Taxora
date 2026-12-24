"""Form 8815 (2025), hand-checked against f8815--2025.pdf lines 2-14 and its Line 6 and Line 9 Worksheets."""
import unittest
from decimal import Decimal as D

from taxora.form1040_from_data import FromDataError, form1040_from_data
from taxora.form8815_2025 import form8815, line6_worksheet

ZERO = {k: "0" for k in ("1z", "2b", "3a", "3b", "4b", "5b", "6b", "13b", "25d", "26", "30")}


def run(**kw):
    base = dict(filing_status="single", qualified_expenses_line2="10000", nontaxable_benefits_line3="2000",
                proceeds_line5="10000", interest_line6="4000", modified_agi_line9="104500", reviewed=True)
    base.update(kw)
    return form8815(**base)


class Form8815(unittest.TestCase):
    def test_phase_out(self):
        # 4 = 8,000; 7 = 8,000 / 10,000 = 0.800; 8 = 3,200; 11 = 104,500 - 99,500 = 5,000; 12 = 5,000 / 15,000 = 0.333;
        # 13 = 1,065.60; 14 = 2,134.40.
        r = run()
        self.assertEqual((r["lines"]["7"], r["lines"]["12"], r["14"]), (D("0.800"), D("0.333"), D("2134.40")))

    def test_limits_and_stops(self):
        self.assertEqual(run(modified_agi_line9="90000")["14"], D("3200.00"))       # under line 10: no reduction
        self.assertEqual(run(modified_agi_line9="114500")["14"], D("0.00"))         # the single stop amount
        self.assertEqual(run(filing_status="mfj", modified_agi_line9="164250")["14"], D("1600.00"))  # 0.500 x 3,200
        self.assertEqual(run(nontaxable_benefits_line3="10000")["stopped"], "line 4 is zero or less")
        for bad in (dict(filing_status="mfs"), dict(reviewed=False), dict(interest_line6="11000")):
            with self.assertRaises(ValueError):
                run(**bad)

    def test_line6_worksheet(self):
        # Proceeds 10,000; paper EE face 8,000 (50% = 4,000); I bonds face 2,000: line 6 = 4,000; 500 reported before.
        w = line6_worksheet(proceeds_line5="10000", paper_ee_face_value="8000", electronic_ee_and_i_face_value="2000",
                            interest_reported_before="500")
        self.assertEqual((w["6"], w["8"]), (D("4000.00"), D("3500.00")))


class Form8815OnTheReturn(unittest.TestCase):
    def test_line_9_worksheet_and_schedule_b_line_3(self):
        # Wages 100,000 and 4,000 of bond interest: Schedule B line 2 = 4,000; modified AGI = 104,000 (line 9).
        # 11 = 4,500, 12 = 0.300, 13 = 960, 14 = 3,200 - 960 = 2,240 -> line 2b = 1,760, AGI 101,760.
        sb = {"qualified_expenses_line2": "10000", "nontaxable_benefits_line3": "2000", "proceeds_line5": "10000",
              "interest_line6": "4000", "reviewed": True}
        r = form1040_from_data(filing_status="single", itemized=False, savings_bond_exclusion=sb,
                               lines=dict(ZERO, **{"1z": "100000", "2b": "4000", "12e": "15750"}))
        t = r["trace"]["form8815"]
        self.assertEqual((t["lines"]["9"], t["14"], t["schedule_b"]["3"]), (D("104000.00"), D("2240.00"), "2240.00"))
        self.assertEqual((r["form1040"]["2b"], r["form1040"]["11a"]), ("1760.00", "101760.00"))
        with self.assertRaises(FromDataError):
            form1040_from_data(filing_status="single", itemized=False, savings_bond_exclusion=dict(sb, interest_line6="4000",
                                                                                                 line6_worksheet={}),
                               lines=dict(ZERO, **{"1z": "100000", "2b": "4000", "12e": "15750"}))


if __name__ == "__main__":
    unittest.main()
