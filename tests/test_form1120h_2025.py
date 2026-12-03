"""2025 Form 1120-H arithmetic, with hand-computed expected values.

Synthetic association only. Expected values are computed from the printed 2025
lines 8-25 (Form 1120-H 2025, https://www.irs.gov/pub/irs-pdf/f1120h.pdf):
  line 19 = line 8 - line 16 - $100; line 20 = 30% (32% timeshare) of line 19.
The package must never allow filing: Section 528 qualification is unvalidated.
"""
import unittest
from decimal import Decimal

from taxora.rules import calculate, package_1120h


def inputs(**changes):
    package = package_1120h(2025)
    values = {item.name: "0.00" for item in package.inputs if item.kind == "money"}
    values["association_type"] = "residential"
    values.update(changes)
    return values


def line(result, name):
    return result.lines[name]


class Form1120H2025Tests(unittest.TestCase):
    def test_residential_tax_at_thirty_percent(self):
        # Taxable income = 1000.10 - 90.25 - 100.00 = 809.85; tax = 30% = 242.955 -> 242.96.
        result = calculate(2025, "1120-H", inputs(interest="1000.10", other_deductions="90.25"))
        self.assertEqual(Decimal(str(line(result, "line19"))), Decimal("809.85"))
        self.assertEqual(Decimal(str(line(result, "line22"))), Decimal("242.96"))
        self.assertEqual(Decimal(str(line(result, "line24"))), Decimal("242.96"))

    def test_timeshare_uses_thirty_two_percent(self):
        # Taxable income = 1000.00 - 100.00 = 900.00; 32% = 288.00.
        result = calculate(2025, "1120-H", inputs(interest="1000.00", association_type="timeshare"))
        self.assertEqual(Decimal(str(line(result, "line22"))), Decimal("288.00"))

    def test_overpayment_when_estimates_exceed_tax(self):
        # Tax 288.00 on timeshare income; estimated payments 300.00 -> overpayment 12.00.
        result = calculate(2025, "1120-H", inputs(interest="1000.00", association_type="timeshare",
                                                  estimated_payments="300.00"))
        self.assertEqual(Decimal(str(line(result, "line25"))), Decimal("12.00"))
        self.assertEqual(Decimal(str(line(result, "line24"))), Decimal("0.00"))

    def test_package_cites_2025_pinned_sources(self):
        names = {source.id for source in package_1120h(2025).sources}
        digests = {source.id: source.sha256 for source in package_1120h(2025).sources}
        self.assertEqual(digests["irs-1120h-2025-form"],
                         "dffaa4d3079cc0ba14e7f50c823bf19ff9595c54c274d03ffe859c60382eab6f")
        self.assertEqual(names, {"irs-1120h-2025-form", "irs-1120h-2025-instructions"})
        self.assertNotIn("irs-1120h-2024-form", names)

    def test_2025_result_is_never_fileable_until_qualification_is_validated(self):
        result = calculate(2025, "1120-H", inputs(interest="1000.00"))
        self.assertFalse(result.can_file)
        self.assertIn("QUALIFICATION_NOT_VALIDATED", [d.code for d in result.diagnostics])

    def test_2024_package_is_unchanged(self):
        result = calculate(2024, "1120-H", inputs(interest="1000.00"))
        self.assertIn("irs-1120h-2024-instructions", result.trace["line20"]["sources"])


if __name__ == "__main__":
    unittest.main()
