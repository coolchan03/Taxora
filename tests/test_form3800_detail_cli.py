import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from taxora.__main__ import main
from taxora.individual_payroll import digest


class Form3800DetailCliTests(unittest.TestCase):
    def invoke(self, request, supplied_digest=True):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.json"
            path.write_text(json.dumps(request), encoding="utf-8")
            output = io.StringIO()
            args = ["--form3800-detail", str(path)]
            if supplied_digest:
                args += ["--review-digest", digest(request)]
            with contextlib.redirect_stdout(output):
                code = main(args)
            return code, json.loads(output.getvalue()) if output.getvalue() else None

    def test_digest_bound_2025_part_iii_iv_detail_is_nonfileable(self):
        request = {"schema": "taxora/reviewed-form3800-detail/1", "tax_year": 2025,
                   "source_revision_id": "synthetic-revision-1",
                   "part_iii_items": [], "part_iv_items": []}
        code, result = self.invoke(request)
        self.assertEqual(code, 0)
        self.assertEqual(result["part_iii"]["totals"]["6"]["g"], "0.00")
        self.assertEqual(result["part_iv"]["totals"]["6"]["i"], "0.00")
        self.assertFalse(result["can_file"])
        self.assertEqual(len(result["sources"]), 2)

    def test_digest_and_review_source_are_required(self):
        request = {"schema": "taxora/reviewed-form3800-detail/1", "tax_year": 2025,
                   "source_revision_id": "synthetic-revision-1",
                   "part_iii_items": [], "part_iv_items": []}
        self.assertEqual(self.invoke(request, supplied_digest=False)[0], 1)
        self.assertEqual(self.invoke(dict(request, tax_year=2024))[0], 1)


if __name__ == "__main__":
    unittest.main()
