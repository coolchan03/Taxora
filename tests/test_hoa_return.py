"""HOA return text path: the same checks as the review PDF, with no PDF template needed.

Lines and captions: references/federal/irs/2025/f1120h--2025.pdf; definitions and the
section 528 election: i1120h--2025.pdf p. 2. All data is synthetic.
"""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from taxora.__main__ import main
from taxora.hoa_pdf import review_text
from tests.test_hoa_pdf import sample


class HoaTextReturn(unittest.TestCase):
    def test_simple_hoa_prints_every_line_with_gates(self):
        result = review_text(**sample())
        self.assertTrue(result["complete"])
        self.assertTrue(result["ready_for_review"])
        self.assertFalse(result["can_file"])
        lines = result["lines"]
        # 1000 interest - 100 repairs = 900; less the $100 specific deduction = 800; 30% = 240.
        self.assertEqual(lines["2"], "1000.00")
        self.assertEqual(lines["8"], "1000.00")
        self.assertEqual(lines["10"], "100.00")
        self.assertEqual(lines["16"], "100.00")
        self.assertEqual(lines["17"], "900.00")
        self.assertEqual(lines["18"], "100.00")
        self.assertEqual(lines["19"], "800.00")
        self.assertEqual(lines["20"], "240.00")
        self.assertEqual(lines["22"], "240.00")
        self.assertEqual(lines["23g"], "200.00")
        self.assertEqual(lines["24"], "40.00")
        self.assertEqual(lines["25"], "0.00")
        self.assertIn("DRAFT - NOT FOR FILING", result["text"])
        self.assertNotIn("MISSING", result["text"])

    def test_same_checks_as_the_pdf(self):
        data = sample()
        data["eligibility"] = dict(data["eligibility"], no_private_profit=False)
        with self.assertRaisesRegex(ValueError, "eligibility"):
            review_text(**data)
        data = sample()
        data["inputs"]["interest"] = "999"
        with self.assertRaisesRegex(ValueError, "line 8"):
            review_text(**data)
        data = sample()
        data["qualifying_expenditures"] = "800"  # 80% of expenditures fails the 90% test
        with self.assertRaisesRegex(ValueError, "qualification"):
            review_text(**data)
        data = sample()
        data["identity"] = dict(data["identity"], name=" ")
        with self.assertRaisesRegex(ValueError, "identity"):
            review_text(**data)

    def test_overpayment(self):
        base = sample()
        base["inputs"]["estimated_payments"] = "300"
        result = review_text(**base)
        self.assertEqual(result["lines"]["24"], "0.00")
        self.assertEqual(result["lines"]["25"], "60.00")
        self.assertIn("Line 26", result["open_items"][0])
        self.assertFalse(result["ready_for_review"])
        result = review_text(**dict(base, overpayment=dict(credit="10", refund="50")))
        self.assertEqual(result["open_items"], [])
        self.assertTrue(result["ready_for_review"])
        self.assertRegex(result["text"], r"26a .*10\.00")
        self.assertRegex(result["text"], r"26b .*50\.00")
        self.assertIn("Direct deposit requested: no", result["text"])
        with self.assertRaisesRegex(ValueError, "26a and 26b"):
            review_text(**dict(base, overpayment=dict(credit="10", refund="10")))

    def test_payments_print(self):
        text = review_text(**sample())["text"]
        self.assertRegex(text, r"23b  Estimated tax payments .*200\.00")
        self.assertIn("Backup Withholding", text)


class HoaReturnCommand(unittest.TestCase):
    def test_command_prints_text_and_gates(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "hoa.json"
            path.write_text(json.dumps(sample()), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--hoa-return", str(path)]), 0)
        text = out.getvalue()
        self.assertIn("Name: Synthetic HOA", text)
        self.assertIn("  complete: yes", text)
        self.assertIn("can file: no", text)

    def test_example_file_runs(self):
        example = Path(__file__).resolve().parent.parent / "examples" / "1120h-return-2025-synthetic.json"
        result = review_text(**json.loads(example.read_text(encoding="utf-8")))
        self.assertTrue(result["complete"])
