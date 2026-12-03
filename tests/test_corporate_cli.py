import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from taxora.__main__ import main
from taxora.corporate_workpapers import VERSION
from taxora.individual_payroll import digest
from test_corporate_workpapers import fixture


class CorporateCLI(unittest.TestCase):
    def run_cli(self, args, data=None):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("taxora.__main__._json_file", return_value=data), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(args)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_reviewed_route(self):
        data = fixture()
        code, out, err = self.run_cli(["--corporate-workpaper", "fixture.json",
                                     "--review-digest", digest(data)], data)
        self.assertEqual(code, 0)
        self.assertFalse(err)
        r = json.loads(out)
        self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["schedule_m2"]["8"], "150000.00")
        self.assertIs(r["can_finalize"], False)

    def test_missing_and_stale_digest(self):
        data = fixture()
        for args in (["--corporate-workpaper", "fixture.json"],
                     ["--corporate-workpaper", "fixture.json", "--review-digest", "0"*64]):
            with self.subTest(args=args):
                code, out, err = self.run_cli(args, data)
                self.assertEqual(code, 1)
                self.assertEqual(out, "")
                self.assertIn("digest", err)

    def test_diagnostic_is_not_successful_reconciliation(self):
        data = fixture()
        data["return_line_28"]["amount"] = "0"
        code, out, _ = self.run_cli(["--corporate-workpaper", "fixture.json",
                                    "--review-digest", digest(data)], data)
        self.assertEqual(code, 0)
        self.assertFalse(json.loads(out)["component_reconciled"])
        self.assertFalse(json.loads(out)["can_file"])

    def test_actual_json_input_and_duplicate_keys(self):
        base = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            p = Path(tmp)/"corporate.json"
            data = fixture()
            p.write_text(json.dumps(data), encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            args = ["--corporate-workpaper", str(p), "--review-digest", digest(data)]
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                self.assertEqual(main(args), 0)
            self.assertEqual(json.loads(stdout.getvalue())["schedule_m2"]["8"], "150000.00")
            p.write_text('{"tax_year":2025,"tax_year":2025}', encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                self.assertEqual(main(args), 1)
            self.assertIn("Duplicate JSON key", stderr.getvalue())

    def test_form_specific_coverage(self):
        from taxora.coverage import coverage, registry
        names = (("1120-Schedule-L","schedule"),("1120-Schedule-M-1","schedule"),
                 ("1120-Schedule-M-2","schedule"),("1120-book-reconciliation","worksheet"))
        for name, typ in names:
            r = coverage(2025,"US",name,item_type=typ)
            self.assertEqual(r["package"], VERSION)
            self.assertEqual(r["calculation"],"partial")
            self.assertFalse(r["return_complete"])
            self.assertEqual(coverage(2024,"US",name,item_type=typ)["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US","1120")["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US","Schedule-L",item_type="schedule")["calculation"],"unsupported")
        self.assertEqual(sum(r["package"] == VERSION for r in registry()["entries"]),4)
