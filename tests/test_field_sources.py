"""Plain-language source labels for entry screens (W-2 box 1, 1099-INT, SSA-1099, ...)."""
import json
import re
import unittest
from pathlib import Path

from taxora import field_sources
from taxora.form_screens import TITLES, available_forms, sections_for

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "field_sources-2025.json"


def _fields(form):
    return {field.line: field for section in sections_for(form) for field in section.fields}


class FieldSourceDataTests(unittest.TestCase):
    def test_data_file_uses_the_reviewed_schema(self):
        raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        self.assertEqual(raw["schema"], field_sources.SCHEMA)
        self.assertEqual(raw["tax_year"], 2025)
        entries = raw["entries"]
        self.assertGreaterEqual(len(entries), 50)
        keys = set()
        for item in entries:
            key = (item["form"], item["line"])
            self.assertNotIn(key, keys, key)
            keys.add(key)
            self.assertTrue(item["plain_name"].strip(), key)
            self.assertTrue(item["source"].strip(), key)
            self.assertIsInstance(item["aliases"], list, key)
            self.assertTrue(item["aliases"], key)
            self.assertTrue(item["source_note"].startswith("references/federal/irs/2025/"), key)
            # A box is a string when the pinned instructions state it, otherwise None.
            self.assertTrue(item["box"] is None or (isinstance(item["box"], str) and item["box"].strip()), key)
        self.assertEqual(len(field_sources.all_entries()), len(entries))

    def test_every_entry_points_at_a_real_entry_screen_line(self):
        forms = set(available_forms())
        for entry in field_sources.all_entries():
            self.assertIn(entry.form, forms, entry)
            self.assertIn(entry.form, TITLES, entry)
            fields = _fields(entry.form)
            self.assertIn(entry.line, fields, entry)
            # The combined label carries the line marker the Tk screen expects at the front.
            self.assertTrue(fields[entry.line].caption.startswith(f"Line {entry.line} "), entry)

    def test_verified_source_boxes(self):
        expected = {
            ("1040", "1a"): ("Form W-2", "box 1"),
            ("1040", "2a"): ("Form 1099-INT", "box 8"),
            ("1040", "3a"): ("Form 1099-DIV", "box 1b"),
            ("1040", "3b"): ("Form 1099-DIV", "box 1a"),
            ("1040", "4a"): ("Form 1099-R", "box 1"),
            ("1040", "5b"): ("Form 1099-R", "box 2a"),
            ("1040", "6a"): ("Form SSA-1099", "box 5"),
            ("1040", "25a"): ("Form W-2", "box 2"),
            ("1040", "25b"): ("Form 1099-R", "box 4"),
            ("1040s1", "7"): ("Form 1099-G", "box 1"),
            ("1040s1", "15"): ("Schedule SE (Form 1040)", "line 13"),
            ("1040sc", "1"): ("Form 1099-NEC", "box 1"),
        }
        for key, (source, box) in expected.items():
            entry = field_sources.source_for(*key)
            self.assertIsNotNone(entry, key)
            self.assertEqual(entry.source, source, key)
            self.assertEqual(entry.box, box, key)

    def test_entries_without_a_stated_box_do_not_invent_one(self):
        # The pinned 2025 instructions name the form but not a box for these lines.
        for key in (("1040", "2b"), ("1040sa", "8a"), ("1040s1", "21")):
            entry = field_sources.source_for(*key)
            self.assertIsNotNone(entry, key)
            self.assertIsNone(entry.box, key)
            self.assertNotRegex(entry.source_text(), r"(?i)\bbox\b", key)
        for entry in field_sources.all_entries():
            if re.search(r"(?i)\bbox\b", entry.source_text()):
                self.assertIsNotNone(entry.box or entry.source, entry)
                self.assertIn(entry.box, {"box 1", "box 2", "box 4", "box 5", "box 8", "box 1a", "box 1b",
                                          "box 2a", "box 12, code II"}, entry)


class FieldSourceLabelTests(unittest.TestCase):
    def test_display_label_combines_line_plain_name_source_and_caption(self):
        printed = "a Total amount from Form(s) W-2, box 1 (see instructions)"
        label = field_sources.display_label("1040", "1a", printed)
        self.assertEqual(
            label,
            "Line 1a · Wages from your employer — Form W-2 box 1 · "
            "Total amount from Form(s) W-2, box 1 (see instructions)",
        )
        self.assertEqual(label.count("Wages from your employer"), 1)
        # Tk screen: a caption starting with "line 1a" is shown without adding the form/line again.
        self.assertTrue(label.lower().startswith("line 1a"))

    def test_display_label_does_not_repeat_the_plain_name(self):
        printed = "1 Gross receipts or sales. See instructions for line 1 and check the box if this income was reported to you on Form W-2"
        label = field_sources.display_label("1040sc", "1", printed)
        self.assertEqual(label.count("Gross receipts or sales"), 1, label)
        self.assertIn("Form 1099-NEC box 1", label)
        self.assertIn("See instructions for line 1", label)

    def test_display_label_skips_a_caption_already_spoken_for(self):
        label = field_sources.display_label("1040", "3a", "3a Qualified dividends")
        self.assertEqual(label, "Line 3a · Qualified dividends — Form 1099-DIV box 1b")

    def test_unknown_form_or_line_fails_closed(self):
        self.assertIsNone(field_sources.source_for("9999", "1"))
        self.assertIsNone(field_sources.source_for("1040", "9"))
        self.assertIsNone(field_sources.source_for("1040", "1i"))
        self.assertIsNone(field_sources.plain_name("1040", "9"))
        self.assertEqual(field_sources.display_label("1040", "9", "Add lines 1z through 8"), "Add lines 1z through 8")
        self.assertEqual(field_sources.display_label("9999", "1", "Whatever"), "Whatever")
        self.assertEqual(field_sources.search(""), ())
        self.assertEqual(field_sources.search("notarealword"), ())

    def test_sections_for_uses_source_labels_and_keeps_other_captions(self):
        fields = {field.name: field for section in sections_for("1040") for field in section.fields}
        self.assertIn("Line 1a · Wages from your employer — Form W-2 box 1", fields["1040:p1:1a"].caption)
        self.assertIn("Form SSA-1099 box 5", fields["1040:p1:6a"].caption)
        # Lines without a reviewed entry keep the printed caption untouched.
        self.assertEqual(fields["1040:p1:w14"].caption, "Your first name and middle initial")
        self.assertEqual(fields["1040:p1:9"].caption,
                         "Add lines 1z, 2b, 3b, 4b, 5b, 6b, 7a, and 8. This is your total income")
        self.assertEqual(_fields("1040sc")["8"].caption, "Advertising")
        self.assertEqual(_fields("6765")["1"].caption,
                         "Certain amounts paid or incurred to energy consortia (see instructions)")

    def test_schedule_a_and_schedule_c_labels(self):
        self.assertIn("Mortgage interest", _fields("1040sa")["8a"].caption)
        self.assertIn("Form 1098", _fields("1040sa")["8a"].caption)
        sc = _fields("1040sc")
        self.assertIn("Line 13 · Depreciation and section 179 expense deduction — Form 4562", sc["13"].caption)
        self.assertIn("Schedule 1 (Form 1040) line 3", sc["31"].caption)


class FieldSourceSearchTests(unittest.TestCase):
    def test_search_ranks_plain_words(self):
        top = field_sources.search("wages")[0]
        self.assertEqual((top.form, top.line), ("1040", "1a"))
        self.assertEqual(top.box, "box 1")

        social = field_sources.search("social security")
        self.assertIn(("1040", "6a"), [(e.form, e.line) for e in social[:3]])
        self.assertEqual(social[0].source, "Form SSA-1099")

        retirement = field_sources.search("retirement")
        found = {(e.form, e.line) for e in retirement}
        self.assertTrue({("1040", "4a"), ("1040", "5a")} & found)

        w2 = field_sources.search("w-2")
        self.assertEqual((w2[0].form, w2[0].line), ("1040", "1a"))

        interest = field_sources.search("1099-int")
        self.assertIn(("1040", "2b"), [(e.form, e.line) for e in interest])

    def test_find_fields_searches_all_entry_screens(self):
        from taxora.form_screens import find_fields

        rows = find_fields("wages")
        self.assertTrue(rows)
        form, title, name, label = rows[0]
        self.assertEqual((form, title, name), ("1040", "Form 1040", "1040:p1:1a"))
        self.assertIn("W-2 box 1", label)

        rows = find_fields("social security")
        self.assertEqual(rows[0][2], "1040:p1:6a")

        rows = find_fields("retirement")
        names = {row[2] for row in rows}
        self.assertTrue({"1040:p1:4a", "1040:p1:5a"} & names)

        rows = find_fields("w-2")
        self.assertEqual(rows[0][2], "1040:p1:1a")

        names = {row[2] for row in find_fields("mortgage interest")}
        self.assertIn("1040sa:p1:8a", names)

        # A plain word that only appears in an official caption still finds the line.
        rows = find_fields("advertising")
        self.assertEqual(rows[0][2], "1040sc:p1:8")

        self.assertEqual(find_fields(""), ())
        self.assertEqual(find_fields("notarealword"), ())
        limited = find_fields("tax", limit=3)
        self.assertLessEqual(len(limited), 3)
        for row in find_fields("interest"):
            self.assertEqual(len(row), 4)
            self.assertTrue(all(isinstance(part, str) and part.strip() for part in row))


if __name__ == "__main__":
    unittest.main()
