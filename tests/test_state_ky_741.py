"""Kentucky 2025 Form 741 (fiduciary): hand-worked lines, refusals and official source."""
import os
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import entry_states
from taxora.state_ky_741 import compute_741

ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})


class Kentucky741Tests(unittest.TestCase):
    def test_income_and_tax_due(self):
        # 100,000 income, 20,000 distribution deduction: line 14 = 80,000, 4% = 3,200; credits 200 -> 3,000;
        # payments 1,500; penalties 60 -> line 24 = 1,560.
        r = compute_741(federal_adjusted_total_income="100000", income_distribution_deduction="20000",
                        nonrefundable_credits="200", estimated_payments="1000", withholding="500",
                        estimated_tax_penalty="50", interest="10", reviewed=True)
        self.assertEqual((r["9"], r["13"], r["14"], r["16"], r["17a"], r["17c"], r["19"]),
                         (100000, 20000, 80000, 80000, 3200, 3200, 3000))
        self.assertEqual((r["20d"], r["21"], r["23"], r["24"], r["25"], r["27"]), (1500, 1500, 60, 1560, 0, 0))
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Kentucky Form 741"))

    def test_additions_subtractions_and_pension(self):
        # Additions 500 less allocable deductions 100 -> +400; subtractions 300 less 50 -> -250;
        # line 9 = 10,000 + 400 - 250 = 10,150; pension 1,000; nonresident intangible 2,000.
        r = compute_741(federal_adjusted_total_income="10000", additions="500", deductions_allocable_additions="100",
                        subtractions="300", deductions_allocable_subtractions="50", pension_income_exclusion="1000",
                        intangible_income_nonresidents="2000", reviewed=True)
        self.assertEqual((r["4"], r["5"], r["8"], r["9"], r["14"], r["16"]), (400, 10400, 250, 10150, 9150, 7150))
        self.assertEqual(r["17a"], 286)

    def test_overpayment_credit_and_refund(self):
        r = compute_741(federal_adjusted_total_income="100000", estimated_payments="5200", credit_to_next_year="200", reviewed=True)
        self.assertEqual((r["19"], r["25"], r["26"], r["27"]), (4000, 1200, 200, 1000))

    def test_refusals(self):
        for kw, words in ((dict(reviewed=False), "reviewed"), (dict(federal_adjusted_total_income="-1", reviewed=True), "negative"),
                          (dict(federal_adjusted_total_income="1000", intangible_income_nonresidents="2000", reviewed=True), "line 15"),
                          (dict(federal_adjusted_total_income="100000", estimated_payments="5000", credit_to_next_year="2000", reviewed=True), "line 26")):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                compute_741(**kw)
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_741(federal_adjusted_total_income="0", reviewed=True)

    def test_entry_screen(self):
        with ON:
            self.assertIn("KY Form 741", entry_states.FORMS)
            self.assertTrue(entry_states.fields("KY Form 741"))
            result = entry_states.compute("KY Form 741", {"federal_adjusted_total_income": "100000", "reviewed": "1"})
        self.assertEqual((int(result["19"]), int(result["21"])), (4000, 4000))


if __name__ == "__main__":
    unittest.main()
