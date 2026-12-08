import contextlib
import io
import json
import unittest
from unittest.mock import Mock
from taxora.__main__ import main, _json_file

class CommandLineTests(unittest.TestCase):
    def test_form1040nr_action_prints_income_chain(self):
        payload = {
            "w2_wages": "50000.00", "household_wages": "0.00", "unreported_tips": "0.00",
            "medicaid_waiver": "0.00", "dependent_care": "0.00", "adoption_benefits": "0.00",
            "form_8919_wages": "0.00", "other_earned": "0.00", "treaty_exempt_1k": "0.00",
            "reserved_line_6": "0.00", "taxable_interest": "1000.00", "ordinary_dividends": "0.00",
            "ira_taxable": "0.00", "pensions_taxable": "0.00", "capital_gain": "0.00",
            "schedule1_line8": "0.00", "adjustments_line10": "0.00",
            "eci_split": {"taxable_interest": "1000.00", "ordinary_dividends": "0.00",
                          "ira_taxable": "0.00", "pensions_taxable": "0.00",
                          "capital_gain": "0.00", "schedule1_line8": "0.00"},
        }
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open",
                   return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1040nr", "synthetic-nr.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["9"], "51000.00")
    def test_coverage_does_not_imply_supported_year(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(["--coverage", "--year", "2023", "--form", "1120-H"])
        data = json.loads(output.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(data["calculation"], "unsupported")
        self.assertFalse(data["return_complete"])

    def test_json_duplicate_and_float_values_are_rejected(self):
        for value in ('{"tax_year":2024,"tax_year":2023}',
                      '{"amount":1.10}', '{"amount":NaN}'):
            path = Mock()
            path.open.return_value = contextlib.nullcontext(io.StringIO(value))
            with self.subTest(value=value), self.assertRaises(ValueError):
                _json_file(path)

    def test_prepare_import_requires_selected_entity(self):
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            code = main(["--prepare-import", "not-read.json"])
        self.assertEqual(code, 1)
        self.assertIn("--company-id", error.getvalue())

class MalformedReferenceCLITests(unittest.TestCase):
    def test_malformed_source_references_produce_clean_cli_error(self):
        from unittest.mock import patch
        for value in (1, True, False, "", [], [["interest", "manual:x"]]):
            with self.subTest(value=value):
                raw = json.dumps({"tax_year": 2024, "form": "1120-H", "inputs": {}, "input_sources": value})
                error, output = io.StringIO(), io.StringIO()
                with patch("pathlib.Path.open",
                        return_value=contextlib.nullcontext(io.StringIO(raw))), contextlib.redirect_stderr(error), contextlib.redirect_stdout(output):
                    code = main(["--calculate", "synthetic-input.json"])
                self.assertEqual(code, 1)
                self.assertIn("source", error.getvalue().lower())
