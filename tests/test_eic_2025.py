"""2025 earned income credit, Form 1040 line 27a.

Hand-checked against the 2025 EIC Table and Worksheets A and B in the 2025 Instructions for
Form 1040 (i1040gi--2025.pdf, sha256 482e9c48..., pages 46-59). Each expected credit below is the
printed table cell named in the comment.
"""
import hashlib
import json
import unittest
from decimal import Decimal as D, ROUND_HALF_UP

from taxora.eic_2025 import EICError, earned_income_credit, earned_income_worksheet_b, table_credit
from taxora.eic_table_2025 import FOOTNOTES, TABLE, TABLE_SHA256
from taxora.schedule_se import schedule_se

OK = {"filer_valid_ssns": True, "us_resident_all_year": True, "not_qualifying_child_of_another": True,
      "no_form_2555": True, "no_disallowance_requiring_8862": True}


def eic(**kw):
    base = {"investment_income": "0", "attestations": OK}
    base.update(kw)
    return earned_income_credit(**base)


class Table(unittest.TestCase):
    def test_digest_and_shape(self):
        sha = hashlib.sha256(json.dumps([TABLE, FOOTNOTES], separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(sha, TABLE_SHA256)
        self.assertEqual(TABLE[0][:2], (1, 50))
        self.assertEqual(TABLE[-1][:2], (68650, 68700))
        for a, b in zip(TABLE, TABLE[1:]):
            self.assertEqual(a[1], b[0])

    def test_printed_cells(self):
        # Page 49 example: single, one child, $2,455 -> $842.
        self.assertEqual(table_credit("2455", 1, False), 842)
        self.assertEqual(table_credit("15000", 0, False), 312)    # 15,000-15,050 single, 0
        self.assertEqual(table_credit("41975", 2, True), 4729)    # 41,950-42,000 MFJ, 2
        self.assertEqual(table_credit("0.99", 3, True), 0)        # below the first $1 row
        self.assertEqual(table_credit("30000", 5, True), 8046)    # 3 or more children column

    def test_footnotes(self):
        # Page 58 note *: single, two children, $57,300 up to $57,310 -> $1; $57,310 or more -> none.
        self.assertEqual(table_credit("57309.99", 2, False), 1)
        self.assertEqual(table_credit("57310", 2, False), 0)
        # Page 52 note *: MFJ, no children, $26,200 up to $26,214 -> $1.
        self.assertEqual(table_credit("26213", 0, True), 1)
        self.assertEqual(table_credit("26214", 0, True), 0)
        # Page 53 note **: MFJ, one child, $57,550 up to $57,554 -> $0.
        self.assertEqual(table_credit("57551", 1, True), 0)

    def test_every_cell_matches_the_statutory_formula(self):
        # Independent oracle: Rev. Proc. 2024-40 section 3.07 amounts applied at each band midpoint,
        # with a band that contains the phase-in end or phase-out start taking the maximum credit.
        params = {0: (D("0.0765"), 8490, D("649"), D("0.0765"), 10620, 17730),
                  1: (D("0.34"), 12730, D("4328"), D("0.1598"), 23350, 30470),
                  2: (D("0.40"), 17880, D("7152"), D("0.2106"), 23350, 30470),
                  3: (D("0.45"), 17880, D("8046"), D("0.2106"), 23350, 30470)}
        notes = {(lo, col): cut for lo, col, cut, _ in FOOTNOTES}
        for row in TABLE:
            lo, hi = row[0], row[1]
            for col in range(8):
                pin, base, top, out, ts, tj = params[col % 4]
                start = tj if col >= 4 else ts
                mid = (D(lo) + D(notes.get((lo, col), hi))) / 2
                a = top if lo < base < hi else min(top, pin * mid)
                b = top if lo < start < hi or mid <= start else top - out * (mid - start)
                want = int(max(D(0), min(a, b)).quantize(D(1), ROUND_HALF_UP))
                self.assertEqual(row[2 + col], want, (lo, col))


class WorksheetA(unittest.TestCase):
    def test_same_agi_and_earned(self):
        r = eic(filing_status="single", qualifying_children=1, earned_income="2455", agi="2455")
        self.assertEqual(r["credit"], "842.00")
        self.assertEqual(r["lines"], {"1": "2455.00", "2": "842.00", "3": "2455.00", "6": "842.00"})

    def test_no_child_agi_above_threshold_takes_smaller(self):
        # Line 2: 15,000-15,050 single, 0 = $312. AGI $16,000 is not under $10,620, so line 5 is
        # the 16,000-16,050 cell $236 and line 6 is the smaller, $236.
        r = eic(filing_status="single", qualifying_children=0, earned_income="15000", agi="16000",
                age_25_to_64=True)
        self.assertEqual(r["lines"]["2"], "312.00")
        self.assertEqual(r["lines"]["5"], "236.00")
        self.assertEqual(r["credit"], "236.00")

    def test_hoh_two_children_phase_out_on_agi(self):
        # 21,000-21,050 single/HOH 2 children = $7,152; AGI 24,200-24,250 = $6,968.
        r = eic(filing_status="hoh", qualifying_children=2, earned_income="21000", agi="24200")
        self.assertEqual(r["1040_line_candidates"], {"27a": "6968.00"})

    def test_agi_under_threshold_keeps_line_2(self):
        # AGI $23,000 is under $23,350, so line 5 stays blank.
        r = eic(filing_status="single", qualifying_children=1, earned_income="20000", agi="23000")
        self.assertNotIn("5", r["lines"])
        self.assertEqual(r["credit"], "4328.00")

    def test_mfj_three_children(self):
        r = eic(filing_status="mfj", qualifying_children=4, earned_income="30000", agi="30000")
        self.assertEqual(r["credit"], "8046.00")

    def test_mfj_two_children(self):
        r = eic(filing_status="mfj", qualifying_children=2, earned_income="41975", agi="41975")
        self.assertEqual(r["credit"], "4729.00")

    def test_limits(self):
        r = eic(filing_status="single", qualifying_children=2, earned_income="40000", agi="57310")
        self.assertEqual(r["credit"], "0.00")
        self.assertIn("57,310", r["no_credit_reason"])
        r = eic(filing_status="single", qualifying_children=1, earned_income="10000", agi="10000",
                investment_income="11950.01")
        self.assertEqual(r["credit"], "0.00")
        r = eic(filing_status="single", qualifying_children=1, earned_income="10000", agi="10000",
                investment_income="11950")
        self.assertEqual(r["credit"], "3409.00")   # 10,000-10,050 single, 1 child
        r = eic(filing_status="single", qualifying_children=1, earned_income="0", agi="500")
        self.assertEqual(r["credit"], "0.00")

    def test_mfs_uses_single_column_only_with_separated_rule(self):
        with self.assertRaises(EICError):
            eic(filing_status="mfs", qualifying_children=1, earned_income="2455", agi="2455")
        r = eic(filing_status="mfs", qualifying_children=1, earned_income="2455", agi="2455",
                mfs_separated_rule_met=True)
        self.assertEqual(r["credit"], "842.00")

    def test_refusals(self):
        with self.assertRaises(EICError) as e:
            eic(filing_status="single", qualifying_children=0, earned_income="5000", agi="5000")
        self.assertIn("25", str(e.exception))
        bad = dict(OK, no_form_2555=False)
        with self.assertRaises(EICError):
            eic(filing_status="single", qualifying_children=1, earned_income="5000", agi="5000", attestations=bad)
        with self.assertRaises(EICError):
            eic(filing_status="single", qualifying_children=1, earned_income="5000", agi="5000",
                attestations={k: True for k in list(OK)[:-1]})
        with self.assertRaises(EICError):
            eic(filing_status="widow", qualifying_children=1, earned_income="5000", agi="5000")


class WorksheetB(unittest.TestCase):
    def test_self_employed_one_child(self):
        # Schedule SE: line 3 $22,000; 4a 20,317.00; line 12 3,108.50; line 13 1,554.25.
        se = schedule_se(line_1a="0", line_1b="0", line_2="22000", line_5a="0", line_8a="0",
                         line_8b="0", line_8c="0", optional_method=False)["lines"]
        self.assertEqual(se["13"], "1554.25")
        w = earned_income_worksheet_b(step5_earned_income="0", schedule_se_line3=se["3"],
                                      schedule_se_line13=se["13"])
        self.assertEqual(w["1e"], D("20445.75"))
        self.assertEqual(w["4b"], D("20445.75"))
        # AGI = 22,000 - 1,554.25 = 20,445.75 = line 6; 20,400-20,450 single 1 child = $4,328.
        r = eic(filing_status="single", qualifying_children=1, earned_income=str(w["4b"]),
                agi="20445.75", worksheet="B")
        self.assertEqual(r["lines"], {"6": "20445.75", "7": "4328.00", "8": "20445.75", "11": "4328.00"})


if __name__ == "__main__":
    unittest.main()
