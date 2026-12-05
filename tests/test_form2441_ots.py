"""Cross-check of Form 2441 (2025) Part I, Part III, and line 10 against OpenTaxSolver 2025's own
example (tax_form_files/Form_2441/Form_2441_example.txt, run with taxsolve_f2441_2025 after its
Form 1040 and Schedule SE example inputs). Only the numbers are used here; OpenTaxSolver files are
not copied into the repository.

OpenTaxSolver output used as expected values: Part I total 5555.00; L12 3000, L15 3000, L17 3000,
L20 3000, L21 5000, L22 0, L23 3000, L24 0, L25 3000, L26 0, L27 6000, L28 3000, L29 3000,
L30 2555 (5555 minus 3000), L31 2555; L8 20 percent, L9a 511.00, L10 56.86, L11 56.86.
"""
import unittest

from taxora.form2441_part1 import part1
from taxora.form2441_part3 import part3
from taxora.form2441 import credit
from taxora.form2441_worksheet import credit_limit


class OpenTaxSolverForm2441Tests(unittest.TestCase):
    def test_part1_total_matches_opentaxsolver(self):
        rows = [{"name": "Happy Kids Preschool and Daycare", "address": "123 Main St. Anytown, ID, 11111",
                 "identifier": "11-1111111", "household": "No", "paid": "5555"}]
        self.assertEqual(part1(rows), "5555.00")

    def test_part3_lines_match_opentaxsolver(self):
        r = part3(benefits_12="3000", qualified_16="5555", earned_18="69280.82", spouse_earned_19="10579",
                  qualifying_persons=2, column_d_total_30="2555")
        expected = {"15": "3000.00", "17": "3000.00", "20": "3000.00", "21": "5000.00", "22": "0.00",
                    "23": "3000.00", "24": "0.00", "25": "3000.00", "26": "0.00", "27": "6000.00",
                    "28": "3000.00", "29": "3000.00", "30": "2555.00", "31": "2555.00"}
        for line, value in expected.items():
            with self.subTest(line=line):
                self.assertEqual(r[line], value)

    def test_part2_credit_matches_opentaxsolver(self):
        out = credit(qualified_expenses="2555", qualifying_persons=2, earned_income="69280.82",
                     spouse_earned_income="10579", agi="57985.65", tax_limit="56.86")
        self.assertEqual(out["3"], "2555.00")
        self.assertEqual(out["6"], "2555.00")
        self.assertEqual(out["8"], "0.20")
        self.assertEqual(out["9a"], "511.00")
        self.assertEqual(out["11"], "56.86")

    def test_line10_matches_opentaxsolver(self):
        r = credit_limit(form1040_line18="71.01", schedule3_line1="14.15", form8978_line14="0")
        self.assertEqual(r["1"], "71.01")
        self.assertEqual(r["2"], "14.15")
        self.assertEqual(r["10"], "56.86")
        self.assertTrue(r["allowed"])


if __name__ == "__main__":
    unittest.main()
