import unittest
from decimal import Decimal
from pathlib import Path

from taxora.form1040_pdf import (
    ATTACHMENT_KEYS,
    build_1040_pdf,
    default_template_dir,
    required_from_1040,
)
from taxora.print_set import PrintSetError

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "data" / "form_library"
REF = ROOT / "references" / "federal" / "irs" / "2025"


def templates():
    for folder in (LIB, REF):
        if (folder / "f1040--2025.pdf").is_file() and (folder / "f1040s1--2025.pdf").is_file():
            return folder
    return None


TEMPLATES = templates()


class RequirementTests(unittest.TestCase):
    def base(self, **extra):
        values = {
            "1a": "50000.00", "2b": "100.00", "9": "50100.00", "10": "0.00",
            "11a": "50100.00", "11b": "50100.00", "12e": "0.00", "13a": "0.00",
            "13b": "0.00", "14": "0.00", "15": "50100.00", "16": "0.00", "17": "0.00",
            "18": "0.00", "19": "0.00", "20": "0.00", "21": "0.00", "22": "0.00",
            "23": "0.00", "24": "0.00", "25a": "0.00", "25b": "0.00", "25c": "0.00",
            "25d": "0.00", "26": "0.00", "27a": "0.00", "28": "0.00", "29": "0.00",
            "30": "0.00", "31": "0.00", "32": "0.00", "33": "0.00", "34": "0.00",
            "35a": "0.00", "36": "0.00", "37": "0.00",
        }
        values.update(extra)
        return values

    def test_schedule_1_and_schedule_8812_are_required_when_triggered(self):
        values = self.base(**{"8": "1000.00", "19": "500.00", "28": "500.00"})
        # Adjust the income and payment totals so render_lines reconciliation passes.
        values.update({"9": "51100.00", "11a": "51100.00", "11b": "51100.00",
                       "15": "51100.00", "21": "500.00", "22": "0.00",
                       "24": "0.00", "32": "500.00", "33": "500.00", "34": "500.00"})
        required = required_from_1040(values)
        self.assertEqual(required, ["1040s1", "1040s8"])
        with self.assertRaises(PrintSetError) as caught:
            build_1040_pdf(values, TEMPLATES or LIB)
        self.assertIn("1040s1", str(caught.exception))
        self.assertIn("1040s8", str(caught.exception))

    def test_unknown_or_missing_attachment_refused(self):
        values = self.base()
        with self.assertRaises(Exception) as caught:
            required_from_1040(values, extra=["Schedule 1-A"])
        self.assertIn("Schedule 1-A", str(caught.exception))
        with self.assertRaises(PrintSetError):
            build_1040_pdf(values, LIB, required_attachments=["no_such_form"])

    def test_a_loss_is_not_negative_inside_printed_parentheses(self):
        from taxora.form1040_pdf import _convert
        self.assertEqual(_convert("8995", {"2": "-8000.00", "16": "-8000.00"}, 2025),
                         {(1, "2"): "-8000.00", (1, "16"): "8000.00"})
        self.assertEqual(_convert("1040sd", {(2, "21"): "-3000"}, 2025)[2, "21"].lstrip("-"),
                         _convert("1040sd", {(2, "21"): "-3000"}, 2025)[2, "21"])

    def test_bad_line_and_missing_amount_refused(self):
        with self.assertRaises(Exception):
            build_1040_pdf({**self.base(), "999": "1.00"}, TEMPLATES or LIB)
        with self.assertRaises(Exception):
            build_1040_pdf({"1a": None}, TEMPLATES or LIB)


@unittest.skipUnless(TEMPLATES, "needs the pinned 2025 IRS templates (run scripts/fetch_form_library.py)")
class PdfTests(unittest.TestCase):
    def test_form_1040_and_schedule_1_pdf_set(self):
        values = {
            "1a": "50000.00", "8": "1000.00", "9": "51000.00", "10": "0.00",
            "11a": "51000.00", "11b": "51000.00", "12e": "0.00", "13a": "0.00",
            "13b": "0.00", "14": "0.00", "15": "51000.00", "16": "0.00", "17": "0.00",
            "18": "0.00", "19": "0.00", "20": "0.00", "21": "0.00", "22": "0.00",
            "23": "0.00", "24": "0.00", "25a": "0.00", "25b": "0.00", "25c": "0.00",
            "25d": "0.00", "26": "0.00", "27a": "0.00", "28": "0.00", "29": "0.00",
            "30": "0.00", "31": "0.00", "32": "0.00", "33": "0.00", "34": "0.00",
            "35a": "0.00", "36": "0.00", "37": "0.00",
        }
        pdf, manifest = build_1040_pdf(
            values, TEMPLATES,
            schedules={"Schedule 1": {"1": Decimal("1000.00")}},
            copy="client",
        )
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual([f["form"] for f in manifest["forms"]], ["1040", "1040s1"])
        self.assertEqual(manifest["required_forms"], ["1040s1"])
        self.assertEqual(manifest["forms"][0]["first_page"], 1)
        self.assertEqual(manifest["forms"][-1]["last_page"], manifest["pages"])
        self.assertGreater(manifest["pages"], 2)


if __name__ == "__main__":
    unittest.main()
