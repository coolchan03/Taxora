"""Association-type rates for Form 1120-H (2025), line 20. Synthetic values only.

Form 1120-H 2025, line 20: 30% of line 19; timeshare associations 32%.
"""
import unittest
from decimal import Decimal

from taxora.rules import calculate, package_1120h


def inputs(association_type, interest="1000.00"):
    package = package_1120h(2025)
    values = {item.name: "0.00" for item in package.inputs if item.kind == "money"}
    values["association_type"] = association_type
    values["interest"] = interest
    return values


class AssociationTypeTests(unittest.TestCase):
    def test_condominium_pays_thirty_percent(self):
        result = calculate(2025, "1120-H", inputs("condominium"))
        self.assertEqual(Decimal(str(result.lines["line20"])), Decimal("270.00"))

    def test_residential_pays_thirty_percent(self):
        result = calculate(2025, "1120-H", inputs("residential"))
        self.assertEqual(Decimal(str(result.lines["line20"])), Decimal("270.00"))

    def test_timeshare_pays_thirty_two_percent(self):
        result = calculate(2025, "1120-H", inputs("timeshare"))
        self.assertEqual(Decimal(str(result.lines["line20"])), Decimal("288.00"))

    def test_unknown_type_is_not_silently_defaulted(self):
        result = calculate(2025, "1120-H", inputs("cooperative"))
        codes = [d.code for d in result.diagnostics]
        self.assertTrue(any(code in ("INVALID_INPUT", "UNSUPPORTED_INPUT") for code in codes))
        self.assertFalse(result.can_file)

    def test_type_changes_tax_but_not_income_lines(self):
        residential = calculate(2025, "1120-H", inputs("residential"))
        timeshare = calculate(2025, "1120-H", inputs("timeshare"))
        self.assertEqual(residential.lines["line19"], timeshare.lines["line19"])
        self.assertNotEqual(residential.lines["line20"], timeshare.lines["line20"])


if __name__ == "__main__":
    unittest.main()
