import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from taxora import __main__ as cli


class Form709CliTests(unittest.TestCase):
    def test_form709_route(self):
        out = io.StringIO()
        with patch.object(cli, "_json_file", return_value={
            "tax_year": 2025, "gifts": {"child": "20000"}
        }), redirect_stdout(out):
            self.assertEqual(cli.main(["--form709", "review.json"]), 0)
        result = json.loads(out.getvalue())
        self.assertEqual(result["total_taxable_gifts_after_exclusion"], "1000.00")

    def test_form709_route_accepts_repeatable_donee_rows(self):
        out = io.StringIO()
        with patch.object(cli, "_json_file", return_value={
            "tax_year": 2025,
            "donee_rows": [{"donee": "child", "gift": "10000"},
                           {"donee": "child", "gift": "10000"}],
        }), redirect_stdout(out):
            self.assertEqual(cli.main(["--form709", "review.json"]), 0)
        result = json.loads(out.getvalue())
        self.assertEqual(result["total_taxable_gifts_after_exclusion"], "1000.00")

    def test_form709_route_computes_tax_from_explicit_review(self):
        out = io.StringIO()
        with patch.object(cli, "_json_file", return_value={
            "tax_year": 2025, "gifts": {"child": "15000000.00"},
            "tax_review": {
                "prior_taxable_gifts": "0", "prior_period_credit": "0",
                "specific_exemption_adjustment": "0", "dsue_amount": "0",
                "restored_exclusion_amount": "0", "foreign_gift_tax_credit": "0",
                "extension_payments": "0",
            },
        }), redirect_stdout(out):
            self.assertEqual(cli.main(["--form709", "review.json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["gift_tax"]["19"], "396400.00")
