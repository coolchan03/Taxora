"""2026 Schedule A uses the 2025 Schedule A as a provisional placeholder (owner direction 2026-12-25).

Every 2026 result must say PROVISIONAL 2026, name the 2025 source and stay not filing-ready.
"""
import json
import unittest
from pathlib import Path

from taxora.individual_schedule_a import calculate, SCHEDULE_A_2026_REFUSAL, digest
from taxora.individual_payroll import WorkpaperError
from taxora.form1040_from_data import form1040_from_data, FromDataError
from test_individual_schedule_a import fixture, pins, expense, usd
from test_year_2026_from_data import ZERO

ROOT = Path(__file__).resolve().parents[1]


def fixture_2026(expenses=None):
    current, prior = fixture(expenses=expenses if expenses is not None else [expense("state_income", "3000")])
    current = dict(current, tax_year=2026)
    prior = dict(prior, tax_year=2025)
    return current, prior


class ScheduleA2026ProvisionalTests(unittest.TestCase):
    def test_calculate_uses_2025_rules_and_marks_2026_provisional(self):
        current, prior = fixture_2026()
        r = calculate(current, prior, pins(current, prior))
        self.assertEqual(r["tax_year"], 2026)
        self.assertEqual(r["line_candidates"]["7"], "3000.00")
        self.assertEqual(r["line_candidates"]["17"], "3000.00")
        self.assertTrue(r["provisional_2026"])
        self.assertEqual(r["provisional_sources"], ["f1040sa"])
        self.assertEqual(r["rules_tax_year"], 2025)
        self.assertIn("PROVISIONAL 2026", r["unverified"])
        self.assertIn("CHANGE WHEN FINAL 2026 SOURCES POST", r["unverified"])
        self.assertIn("f1040sa", r["unverified"])
        self.assertEqual(r["version"], "2025.US.Schedule-A.reviewed.1-provisional-2026")
        self.assertFalse(r["can_file"])
        self.assertFalse(r["can_efile"])
        self.assertEqual(r["sources"]["form"], "https://www.irs.gov/pub/irs-prior/f1040sa--2025.pdf")
        self.assertEqual(r["diagnostics"][-1]["code"], "PROVISIONAL_2026")

    def test_2026_requires_a_2025_prior_year_opening(self):
        current, prior = fixture_2026()
        prior = dict(prior, tax_year=2026)
        with self.assertRaisesRegex(WorkpaperError, "Unsupported year"):
            calculate(current, prior, {"current": digest(current), "prior": digest(prior)})

    def test_old_constant_now_carries_the_provisional_warning(self):
        self.assertIn("PROVISIONAL 2026", SCHEDULE_A_2026_REFUSAL)
        self.assertIn("2025 Schedule A", SCHEDULE_A_2026_REFUSAL)
        self.assertIn("CHANGE WHEN FINAL 2026 SOURCES POST", SCHEDULE_A_2026_REFUSAL)
        self.assertNotIn("is not built", SCHEDULE_A_2026_REFUSAL)

    def test_form1040_accepts_provisional_2026_schedule_a(self):
        current, prior = fixture_2026()
        schedule_a = calculate(current, prior, pins(current, prior))
        r = form1040_from_data(filing_status="single",
                               lines=dict(ZERO, **{"1z": "100000", "25d": "0"}), itemized=True,
                               schedule_a=schedule_a, tax_year=2026)
        self.assertEqual(r["form1040"]["12e"], "3000.00")
        self.assertTrue(r["provisional_2026"])
        self.assertIn("f1040sa", r["provisional_sources"])
        self.assertIn("PROVISIONAL 2026", r["unverified"])
        self.assertFalse(r["can_file"])
        self.assertTrue(r["trace"]["schedule_a"]["provisional_2026"])

    def test_form1040_refuses_a_schedule_a_figured_on_another_agi(self):
        current, prior = fixture_2026()
        schedule_a = calculate(current, prior, pins(current, prior))
        with self.assertRaisesRegex(FromDataError, "current AGI"):
            form1040_from_data(filing_status="single",
                               lines=dict(ZERO, **{"1z": "0", "25d": "0"}), itemized=True,
                               schedule_a=schedule_a, tax_year=2026)

    def test_form1040_still_refuses_a_2025_schedule_a_for_2026(self):
        with self.assertRaisesRegex(FromDataError, "schedule_a must be a 2026 Schedule A result"):
            form1040_from_data(filing_status="single", lines={}, itemized=True,
                               schedule_a={"itemize": True, "line_candidates": {"7": "0", "17": "0"}},
                               tax_year=2026)

    def test_2026_schedule_a_form_is_still_not_pinned(self):
        manifest = json.loads((ROOT / "data" / "irs-2026-pdf-sha256.json").read_text())
        pinned = {f.get("file") for f in manifest["files"] if isinstance(f, dict)}
        self.assertNotIn("f1040sa--2026.pdf", pinned)
        self.assertNotIn("i1040sca--2026.pdf", pinned)


if __name__ == "__main__":
    unittest.main()
