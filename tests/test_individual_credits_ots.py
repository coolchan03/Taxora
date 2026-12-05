"""Schedule 8812 (2025) checked against OpenTaxSolver 2025's Form 8812 example.

Expected values are the numbers printed by OpenTaxSolver's taxsolve_f8812_2025 run on its
synthetic Form_8812_example. Only numbers are used; no OpenTaxSolver files are copied.
Not matched: OpenTaxSolver lines 1 and 3 include 954.00 of foreign-excluded income (2b, 2c);
the Schedule 8812 module refuses foreign/territorial MAGI adjustments, so the reviewed MAGI
(241054.00, OpenTaxSolver line 3) is passed as both AGI and MAGI for this comparison only.
Credit Limit Worksheet A is not in the 2025 form text; OpenTaxSolver's line 13 (100.00) is
entered as the line 18 tax so that tax minus priority credits gives the same limit.
"""
import unittest

from tests.test_individual_credits import dep, fixture, calc


class OpenTaxSolverForm8812(unittest.TestCase):
    def test_example_lines_match(self):
        q = fixture([dep("a", age=10), dep("b", age=8),
                     dep("c", age=20, claim="odc")],
                    agi="241054", tax="100", priority="0", earned="64650", ctc="100", actc="2700")
        q["magi"] = "241054"
        r = calc(q)
        lc = r["line_candidates"]
        self.assertEqual(lc["5"], "4400.00")     # OTS L5
        self.assertEqual(lc["7"], "500.00")      # OTS L7
        self.assertEqual(lc["8"], "4900.00")     # OTS L8
        self.assertEqual(lc["10"], "42000.00")   # OTS L10
        self.assertEqual(lc["11"], "2100.00")    # OTS L11
        self.assertEqual(lc["12"], "2800.00")    # OTS L12
        self.assertEqual(lc["13"], "100.00")     # OTS L13 (Credit Limit Worksheet A input)
        self.assertEqual(lc["14"], "100.00")     # OTS L14
        self.assertEqual(lc["16a"], "2700.00")   # OTS L16a
        self.assertEqual(lc["16b"], "3400.00")   # OTS L16b
        self.assertEqual(lc["17"], "2700.00")    # OTS L17
        self.assertEqual(lc["19"], "62150.00")   # OTS L19
        self.assertEqual(lc["20"], "9322.50")    # OTS L20
        self.assertEqual(lc["27"], "2700.00")    # OTS L27 (additional child tax credit)
        self.assertFalse(r["part_ii_b_used"])     # two qualifying children: Part II-B not used
        self.assertEqual(r["return_line_candidates"]["1040.19"], "100.00")   # OTS L14 to 1040 line 19
        self.assertEqual(r["return_line_candidates"]["1040.28"], "2700.00")  # OTS L27 to 1040 line 28


if __name__ == "__main__":
    unittest.main()
