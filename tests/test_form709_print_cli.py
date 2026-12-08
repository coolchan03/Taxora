import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from taxora import __main__ as cli
from taxora.form709_print import render


class Form709PrintCliTests(unittest.TestCase):
    def test_form709_print_route(self):
        result = {"tax_year": 2025, "annual_exclusion": "19000.00", "donees": [],
                  "total_gifts": "0.00", "total_taxable_gifts_after_exclusion": "0.00"}
        out = io.StringIO()
        with patch.object(cli, "_json_file", return_value={"result": result}), redirect_stdout(out):
            self.assertEqual(cli.main(["--form709-print", "review.json"]), 0)
        self.assertIn("Form 709 (2025)", out.getvalue())


if __name__ == "__main__":
    unittest.main()
