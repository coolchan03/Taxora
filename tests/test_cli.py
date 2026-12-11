import contextlib
import io
import json
import unittest
from unittest.mock import Mock, patch
from taxora.__main__ import main, _json_file

class CommandLineTests(unittest.TestCase):
    def test_coverage_does_not_imply_supported_year(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(["--coverage", "--year", "2023", "--form", "1120-H"])
        data = json.loads(output.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(data["calculation"], "unsupported")
        self.assertFalse(data["return_complete"])

    def test_mississippi_individual_action_prints_reviewed_return(self):
        from test_state_ms_individual import reviewed_inputs
        payload = reviewed_inputs(line38=40000, line24=1000)
        output = io.StringIO()
        with patch("pathlib.Path.open",
                   return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--ms-individual", "synthetic-ms-individual.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["lines"]["line17"], 955)
        self.assertFalse(result["can_file"])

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
