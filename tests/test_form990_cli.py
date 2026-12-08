import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from taxora import __main__ as cli


class Form990CliTests(unittest.TestCase):
    def test_form990n_route(self):
        out = io.StringIO()
        with patch.object(cli, "_json_file", return_value={
            "tax_year": 2025,
            "organization_type": "other_exempt_organization",
            "gross_receipts": "50000",
        }), redirect_stdout(out):
            self.assertEqual(cli.main(["--form990n", "review.json"]), 0)
        result = json.loads(out.getvalue())
        self.assertTrue(result["eligible"])
        self.assertEqual(result["filing_form"], "990-N")

    def test_form990n_print_route(self):
        out = io.StringIO()
        result = {
            "tax_year": 2025,
            "organization_type": "other_exempt_organization",
            "gross_receipts": "50000.00",
            "threshold": "50000.00",
            "eligible": True,
            "filing_form": "990-N",
        }
        with patch.object(cli, "_json_file", return_value={"result": result}), redirect_stdout(out):
            self.assertEqual(cli.main(["--form990n-print", "review.json"]), 0)
        self.assertIn("DRAFT - NOT FOR FILING", out.getvalue())
