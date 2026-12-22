"""2024 Form 8889, hand-checked against f8889--2024.pdf and i8889--2024.pdf."""
import unittest

from taxora.form1040_from_data import form1040_from_data
from taxora.form8889 import form8889


class Form8889Y2024(unittest.TestCase):
    def test_full_year_limits(self):
        self.assertEqual(form8889(months=["self"] * 12, tax_year=2024)["lines"]["3"], "4150.00")
        self.assertEqual(form8889(months=["family"] * 12, tax_year=2024)["lines"]["3"], "8300.00")

    def test_chart_and_catch_up(self):
        # Self-only January-June, then not eligible: 4,150 x 6/12 = 2,075; at 55: 5,150 x 6/12 = 2,575.
        months = ["self"] * 6 + ["none"] * 6
        self.assertEqual(form8889(months=months, tax_year=2024)["lines"]["3"], "2075.00")
        self.assertEqual(form8889(months=months, age_55_or_older=True, tax_year=2024)["lines"]["3"], "2575.00")

    def test_into_2024_return(self):
        lines = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "25d", "26", "30")}
        lines.update({"1z": "50000", "12e": "14600"})
        out = form1040_from_data(filing_status="single", lines=lines, itemized=False, tax_year=2024,
                                 hsa=[{"months": ["self"] * 12, "line2": "5000", "line14a": "1000"}])
        self.assertEqual(out["form1040"]["10"], "4150.00")
        self.assertEqual(out["schedule1"]["8f"], "1000.00")
        self.assertEqual(out["schedule2"]["17c"], "200.00")
