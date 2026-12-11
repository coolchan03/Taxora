import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from taxora.__main__ import main


class LouisianaCreditCliTests(unittest.TestCase):
    def invoke(self, payload):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["--la-credits", str(path)])
            return code, json.loads(output.getvalue()) if output.getvalue() else None

    def test_eic_mode_returns_pinned_nonfileable_workpaper(self):
        code, result = self.invoke({"tax_year": 2025, "mode": "earned_income_credit",
                                    "inputs": {"federal_eic": "100.00", "federal_eic_received": True}})
        self.assertEqual(code, 0)
        self.assertEqual(result["schedule_f_line_8"], "5")
        self.assertFalse(result["can_file"])
        self.assertEqual(len(result["source_hashes"]), 2)

    def test_wrong_year_and_unknown_fields_refused(self):
        code, _ = self.invoke({"tax_year": 2024, "mode": "earned_income_credit",
                               "inputs": {"federal_eic": "100", "federal_eic_received": True}})
        self.assertEqual(code, 1)
        code, _ = self.invoke({"tax_year": 2025, "mode": "earned_income_credit", "extra": 1,
                               "inputs": {"federal_eic": "100", "federal_eic_received": True}})
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
