"""Utah 2025 Form TC-40W Part 1 (withholding schedule): official pinned source, printed example and refusals."""
import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_ut_tc40w import compute_tc40w

ROOT = Path(__file__).resolve().parents[1]
ROW = {"kind": "W-2", "ein": "87-1234567", "utah_id": "12345678002WTH", "ssn": "567-89-0123",
       "wages": "32519.85", "withholding": "767.99"}


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_tc40w(rows=[ROW], reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class UtahTc40wTests(unittest.TestCase):
    def test_pin_names_the_official_form(self):
        pins = json.loads((ROOT / "data" / "ut-2025-sources-sha256.json").read_text(encoding="utf-8"))["files"]
        row = {r["file"]: r for r in pins}["tc-40w.pdf"]
        self.assertTrue(row["url"].startswith("https://files.tax.utah.gov/"))

    def test_printed_instructions_example(self):
        # TC-40W example: W-2 wages 32,519.85 -> 32,520; withholding 767.99 -> 768.
        r = compute_tc40w(rows=[ROW], reviewed=True)
        self.assertEqual((r["1_6"], r["1_7"], r["total"]), (D(32520), D(768), D(768)))
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Utah"))

    def test_four_rows_and_1099(self):
        rows = [dict(ROW, kind="1099", withholding="100.40"), dict(ROW, withholding="200.50"),
                dict(ROW, withholding="0"), dict(ROW, kind="w-2", withholding="1.00")]
        r = compute_tc40w(rows=rows, reviewed=True)
        self.assertEqual([r[f"{i}_7"] for i in range(1, 5)], [D(100), D(201), D(0), D(1)])
        self.assertEqual(r["total"], D(302))

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(rows=[]), dict(rows=[ROW] * 5),
                    dict(rows=[dict(ROW, kind="1098")]), dict(rows=[dict(ROW, ein="12345")]),
                    dict(rows=[dict(ROW, utah_id="12345678002WTH-")]), dict(rows=[dict(ROW, utah_id="12345678002wth")]),
                    dict(rows=[dict(ROW, ssn="12-345")]), dict(rows=[dict(ROW, wages="-1")]),
                    dict(rows=[{**ROW, "extra": "1"}])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compute_tc40w(**{"rows": [ROW], "reviewed": True, **bad})


if __name__ == "__main__":
    unittest.main()
