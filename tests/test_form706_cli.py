import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from taxora import __main__ as cli
from test_form706 import GROSS, DEDUCTIONS, TAX_REVIEW


class Form706CliTests(unittest.TestCase):
    def test_form706_route(self):
        out = io.StringIO()
        with patch.object(cli, "_json_file", return_value={
            "tax_year": 2025, "gross_estate": dict(GROSS, cash="1000"),
            "deductions": DEDUCTIONS, "adjusted_taxable_gifts": "0",
            "tax_review": TAX_REVIEW,
        }), redirect_stdout(out):
            self.assertEqual(cli.main(["--form706", "review.json"]), 0)
        result = json.loads(out.getvalue())
        self.assertEqual(result["taxable_estate"], "1000.00")
        self.assertEqual(result["estate_tax"]["22"], "0.00")
