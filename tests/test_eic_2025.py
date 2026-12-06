"""Earned Income Credit (2025) from the printed EIC Table and Worksheets A and B (i1040gi--2025.pdf).

Table anchors are printed rows and footnote values from the 2025 instructions. Worksheet results
are worked by hand from the printed worksheet lines. Synthetic inputs only.
"""
import unittest

from taxora.eic_2025 import EicError, credit, table_credit
from taxora.eic_2025_table import BANDS


class PrintedTableAnchors(unittest.TestCase):
    def test_printed_rows(self):
        # Printed rows: 2,400 (186 825 970 1,091 / same for joint with no children); 2,450 (189 842 990);
        # 8,750 (649 2,984 3,510 3,949); 15,000 (312 4,328 6,010 6,761); 23,400 (0 4,316 7,136 8,030).
        self.assertEqual(BANDS[2400], (186, 825, 970, 1091, 186, 825, 970, 1091))
        self.assertEqual(BANDS[2450], (189, 842, 990, 1114, 189, 842, 990, 1114))
        self.assertEqual(BANDS[8750], (649, 2984, 3510, 3949, 649, 2984, 3510, 3949))
        self.assertEqual(BANDS[15000], (312, 4328, 6010, 6761, 649, 4328, 6010, 6761))
        self.assertEqual(BANDS[23400], (0, 4316, 7136, 8030, 213, 4328, 7152, 8046))

    def test_footnote_bands_use_printed_credits(self):
        # Asterisk cells: footnote credits for the printed narrow bands.
        self.assertEqual(BANDS[19100][0], 0)       # no children, $0
        self.assertEqual(BANDS[26200][4], 1)       # no children, joint, $1
        self.assertEqual(BANDS[50400][1], 3)       # one child, $3
        self.assertEqual(BANDS[57300][2], 1)       # two children, $1
        self.assertEqual(BANDS[57550][1], 0)       # one child, $0
        self.assertEqual(BANDS[61550][3], 1)       # three children, $1
        self.assertEqual(BANDS[64400][6], 3)       # joint, two children, $3
        self.assertEqual(BANDS[68650][3], 0)       # single/HOH, three children, printed 0
        self.assertEqual(BANDS[68650][7], 3)       # joint, three children, printed $3

    def test_table_is_contiguous_50_dollar_bands(self):
        los = sorted(BANDS)
        self.assertEqual(los[0], 50)
        self.assertEqual(los[-1], 68650)
        self.assertEqual({b - a for a, b in zip(los, los[1:])}, {50})

    def test_printed_maximum_credits(self):
        for col, maximum in ((1, 4328), (2, 7152), (3, 8046), (5, 4328), (6, 7152), (7, 8046)):
            with self.subTest(col=col):
                self.assertEqual(max(v[col] for v in BANDS.values()), maximum)


class WorksheetA(unittest.TestCase):
    def test_one_child_plateau(self):
        r = credit(status="hoh", children=1, agi="15000", wages="15000")
        self.assertEqual(r["credit"], "4328.00")
        self.assertEqual(r["worksheet"], "A")

    def test_no_child_single_age_confirmed(self):
        r = credit(status="single", children=0, agi="8750", wages="8750", age_25_to_64=True)
        self.assertEqual(r["credit"], "649.00")

    def test_no_child_needs_age_confirmed(self):
        self.assertEqual(credit(status="single", children=0, agi="8750", wages="8750")["credit"], "0.00")

    def test_phase_out_uses_agi_band_when_lower(self):
        # AGI 23,400 is at or over the 23,350 threshold, so line 5 (band 23,400: 4,316) is the smaller.
        self.assertEqual(credit(status="hoh", children=1, agi="23400", wages="15000")["credit"], "4316.00")

    def test_agi_under_threshold_keeps_line2(self):
        self.assertEqual(credit(status="hoh", children=1, agi="23300", wages="15000")["credit"], "4328.00")

    def test_joint_two_children_lookup(self):
        r = credit(status="mfj", children=2, agi="40000", wages="40000")
        self.assertEqual(r["credit"], format(table_credit("40000", "mfj", 2), ".2f"))


class WorksheetB(unittest.TestCase):
    def test_schedule_c_income_uses_worksheet_b(self):
        r = credit(status="hoh", children=1, agi="20000", wages="0", sch_c_line31="20000")
        self.assertEqual(r["credit"], "4328.00")
        self.assertEqual(r["worksheet"], "B")

    def test_step5_limit_stops_credit(self):
        r = credit(status="hoh", children=1, agi="60000", wages="0", sch_c_line31="60000")
        self.assertEqual(r["credit"], "0.00")

    def test_se_tax_deduction_reduces_line_1e(self):
        # SE line 3 18,000 less SE line 13 1,000 = 17,000 earned; AGI matches, so line 7 is the credit.
        r = credit(status="hoh", children=1, agi="17000", wages="0", se_line3="18000", se_line13="1000")
        self.assertEqual(r["credit"], format(table_credit("17000", "hoh", 1), ".2f"))


class Refusals(unittest.TestCase):
    def test_married_filing_separately_refused(self):
        with self.assertRaises(EicError):
            credit(status="mfs", children=1, agi="15000", wages="15000")

    def test_investment_income_over_limit_stops_credit(self):
        r = credit(status="hoh", children=1, agi="15000", wages="15000", investment_income="12000")
        self.assertEqual(r["credit"], "0.00")

    def test_negative_wages_refused(self):
        with self.assertRaises(EicError):
            credit(status="hoh", children=1, agi="15000", wages="-1")


if __name__ == "__main__":
    unittest.main()
