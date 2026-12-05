"""Cross-check of the Form 1040 chain (lines 9-37) against OpenTaxSolver 2025 (US_1040_example).

The inputs and expected outputs are the numbers printed by OpenTaxSolver 2025's own
synthetic example (tax_form_files/US_1040/US_1040_example.txt, run with taxsolve_US_1040_2025).
Only the numbers are used here; the OpenTaxSolver files are not copied into the repository.
Lines OpenTaxSolver computes but this chain takes as inputs (tax on line 16, the credits on
lines 17 and 19 and the Schedule 2 total) are passed in with the same values OpenTaxSolver used.
"""
import unittest

from taxora.form1040_chain import chain


class OpenTaxSolverCrossCheckTests(unittest.TestCase):
    def inputs(self):
        return {"1z": "48736.23", "2b": "67.21", "3b": "253.91", "4b": "41.00", "5b": "43.00",
                "6b": "5.10", "7a": "8882.13", "8": "232.31", "10": "275.24", "12e": "33100.00",
                "13a": "13.00", "13b": "15535.00", "16": "61.00", "17": "10.01", "19": "19.00",
                "20": "190.09", "25d": "3502.59", "26": "460.00", "27a": "207.00", "28": "28.00",
                "29": "29.00", "30": "30.00", "31": "66.10"}

    def test_chain_matches_opentaxsolver_example(self):
        # Schedule 2 total (OpenTaxSolver S2_21 = 114.18) enters line 23 through the wiring.
        r = chain(self.inputs(), schedule2={"21": "114.18"})
        self.assertEqual(r["9"], "58260.89")     # OTS L9
        self.assertEqual(r["11a"], "57985.65")   # OTS L11a (AGI)
        self.assertEqual(r["14"], "48648.00")    # OTS L14
        self.assertEqual(r["15"], "9337.65")     # OTS L15 (taxable income)
        self.assertEqual(r["18"], "71.01")       # OTS L18
        self.assertEqual(r["21"], "209.09")      # OTS L21
        self.assertEqual(r["22"], "0.00")        # OTS L22
        self.assertEqual(r["24"], "114.18")      # OTS L24 (total tax)
        self.assertEqual(r["32"], "360.10")      # OTS L32
        self.assertEqual(r["33"], "4322.69")     # OTS L33 (total payments)
        self.assertEqual(r["34"], "4208.51")     # OTS L34 (overpaid)
        self.assertEqual(r["37"], "0.00")


if __name__ == "__main__":
    unittest.main()
