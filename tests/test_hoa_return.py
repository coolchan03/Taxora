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
        self.assertRegex(text, r"23b  Current year's estimated tax payments .*200\.00")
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


class AttachmentTextTests(unittest.TestCase):
    """The text copy summarizes each attachment the PDF would carry."""

    def test_statements_print(self):
        data = sample()
        data["inputs"].update(interest="900", other_income="100", other_deductions="50")
        data["statements"] = {
            "7": [{"type": "Pool passes", "amount": "70.01"}, {"type": "Keys (lost)", "amount": "29.99"}],
            "15": [{"type": "Pool supplies", "amount": "50"}],
        }
        text = review_text(**data)["text"]
        for expected in ("Statement for line 7 - Other income", "Pool passes", "70.01",
                         "Keys (lost)", "Statement for line 15 - Other deductions", "Pool supplies"):
            self.assertIn(expected, text)
        self.assertRegex(text, r"Total\s+100\.00")

    def test_forms_4562_4797_and_schedule_d_print(self):
        from tests.test_hoa_4562 import inventory
        from tests.test_hoa_pdf import equipment
        data = sample()
        data["form_4562"] = inventory()
        data["inputs"].update(depreciation="552", estimated_payments="0")
        self.assertIn("Form 4562 attached: line 22 552.00 (line 14)", review_text(**data)["text"])

        data = sample()
        data["inputs"].update(interest="850", gain_4797="-50", estimated_payments="0")
        data["form_4797"] = equipment()
        data["items"][1]["amount"] = "850"
        data["items"].append(dict(label="Mower", category="equipment_gain", amount="150"))
        self.assertIn("Form 4797 attached: Part II line 17 -50.00 (line 6)", review_text(**data)["text"])

        data = sample()
        data["inputs"].update(interest="900", capital_gain="100")
        data["schedule_d"] = dict(short_proceeds="200", short_basis="250", long_proceeds="420",
                                  long_basis="300", distributions="30", direct_only=True)
        text = review_text(**data)["text"]
        self.assertIn("Schedule D (Form 1120) attached: line 18 100.00 (line 5)", text)
        self.assertNotIn("Form 4562 attached", text)
