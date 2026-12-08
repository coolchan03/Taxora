import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from taxora import __main__ as cli


class Form706PrintCliTests(unittest.TestCase):
    def test_form706_print_route(self):
        result = {"tax_year": 2025, "gross_estate_total": "0.00",
                  "deductions_total": "0.00", "adjusted_taxable_gifts": "0.00",
                  "taxable_estate": "0.00", "taxable_base_before_credits": "0.00"}
        out = io.StringIO()
        with patch.object(cli, "_json_file", return_value={"result": result}), redirect_stdout(out):
            self.assertEqual(cli.main(["--form706-print", "review.json"]), 0)
        self.assertIn("Form 706 (2025)", out.getvalue())


if __name__ == "__main__":
    unittest.main()
