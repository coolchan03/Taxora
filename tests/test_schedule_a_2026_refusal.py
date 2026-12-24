"""2026 Schedule A is fail-closed until the 2026 form and instructions are pinned (synthetic inputs only)."""
import json
import unittest
from pathlib import Path

from taxora.individual_schedule_a import calculate, calculate_with_deductions, SCHEDULE_A_2026_REFUSAL
from taxora.individual_payroll import WorkpaperError
from taxora.form1040_from_data import form1040_from_data, FromDataError

ROOT = Path(__file__).resolve().parents[1]


def _record_2026(extra=None):
    r = {"schema": "taxora/reviewed-schedule-a/1", "tax_year": 2026, "client_id": "SYN-1",
         "revision_id": "R1", "filing_status": "single", "agi": "50000", "magi": "50000"}
    r.update(extra or {})
    return r


class ScheduleA2026RefusalTests(unittest.TestCase):
    def test_calculate_refuses_2026_current_record(self):
        with self.assertRaises(WorkpaperError) as ctx:
            calculate(_record_2026(), {"tax_year": 2026}, {"current": "x", "prior": "y"})
        self.assertIn("2026 Schedule A is not built", str(ctx.exception))
        self.assertIn("f1040sa--2026.pdf", str(ctx.exception))

    def test_calculate_refuses_2026_prior_record(self):
        with self.assertRaises(WorkpaperError) as ctx:
            calculate(_record_2026({"tax_year": 2025}), {"tax_year": 2026}, {"current": "x", "prior": "y"})
        self.assertEqual(str(ctx.exception), SCHEDULE_A_2026_REFUSAL)

    def test_deductions_path_refuses_2026_before_any_work(self):
        with self.assertRaises(WorkpaperError) as ctx:
            calculate_with_deductions(_record_2026(), {"tax_year": 2026}, {"tax_year": 2026},
                                      {"current": "x", "prior": "y", "deductions": "z"})
        self.assertIn("not built", str(ctx.exception))

    def test_form1040_schedule_a_workpaper_refused_for_2026(self):
        with self.assertRaisesRegex(FromDataError, "2026 Schedule A workpaper is not built"):
            form1040_from_data(filing_status="single", lines={}, itemized=True,
                               schedule_a={"itemize": True}, tax_year=2026)

    def test_refusal_names_unblock_steps_and_status_doc(self):
        for needle in ("scripts/acquire_2026_references.py", "data/irs-2026-pdf-sha256.json",
                       "YEAR_2026_STATUS.md", "Do not use 2025"):
            self.assertIn(needle, SCHEDULE_A_2026_REFUSAL)

    def test_2026_schedule_a_form_is_not_pinned(self):
        manifest = json.loads((ROOT / "data" / "irs-2026-pdf-sha256.json").read_text())
        pinned = {f.get("file") for f in manifest["files"] if isinstance(f, dict)}
        self.assertNotIn("f1040sa--2026.pdf", pinned)
        self.assertNotIn("i1040sca--2026.pdf", pinned)


if __name__ == "__main__":
    unittest.main()
