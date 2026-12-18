import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.state_ms_nonbusiness import (
    FORM_SHA256, INSTRUCTIONS_SHA256, LINES, MississippiNonbusinessError,
    compute_83_150,
)
from taxora.reference_files import reference_path

ROOT = reference_path("state-local", "US-MS", "2025")
FORM = "83150258.pdf"
INSTRUCTIONS = "2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf"


def empty_rows():
    return [{"line": line, "everywhere_income_loss": "0", "mississippi_income_loss": "0",
             "everywhere_related_expenses": "0", "mississippi_related_expenses": "0"}
            for line in LINES]


class Mississippi83150Tests(unittest.TestCase):
    def test_total_everywhere_and_mississippi_net_nonbusiness_income(self):
        rows = empty_rows()
        rows[0].update(everywhere_income_loss="10000", mississippi_income_loss="1500",
                       everywhere_related_expenses="2000", mississippi_related_expenses="400")
        rows[1].update(everywhere_income_loss="-3000", mississippi_income_loss="-1000")
        result = compute_83_150(rows=rows)
        self.assertEqual(result["line2"]["E"], Decimal("5000"))
        self.assertEqual(result["line2"]["F"], Decimal("100"))
        self.assertEqual(result["line17_everywhere_net"], Decimal("5000"))
        self.assertEqual(result["line21_mississippi_net"], Decimal("100"))

    def test_all_nine_lines_are_required_once(self):
        rows = empty_rows()
        with self.assertRaisesRegex(MississippiNonbusinessError, "one row for each"):
            compute_83_150(rows=rows[:-1])
        with self.assertRaisesRegex(MississippiNonbusinessError, "unique printed lines"):
            compute_83_150(rows=rows[:-1] + [dict(rows[0])])

    def test_negative_expenses_and_unknown_fields_refused(self):
        rows = empty_rows()
        rows[0]["everywhere_related_expenses"] = "-1"
        with self.assertRaisesRegex(MississippiNonbusinessError, "cannot be negative"):
            compute_83_150(rows=rows)
        rows = empty_rows()
        rows[0]["unsolicited"] = "0"
        with self.assertRaisesRegex(MississippiNonbusinessError, "exactly"):
            compute_83_150(rows=rows)

    def test_sources_match_pinned_2025_form_and_instructions(self):
        if not ROOT.exists():
            self.skipTest("Mississippi 2025 reference directory unavailable")
        self.assertEqual(hashlib.sha256((ROOT / FORM).read_bytes()).hexdigest(), FORM_SHA256)
        self.assertEqual(hashlib.sha256((ROOT / INSTRUCTIONS).read_bytes()).hexdigest(), INSTRUCTIONS_SHA256)


if __name__ == "__main__":
    unittest.main()
