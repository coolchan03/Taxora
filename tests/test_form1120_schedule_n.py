"""Schedule N (Form 1120) 2025 checks, hand-checked against f1120sn--2025.pdf page 1 and page 2."""
import unittest

from taxora.form1120_schedule_n import schedule_n

BASE = dict(line_1a="no", line_3="no", line_5="no", line_6a="no", line_7a="no", line_8="no")


def run(**changes):
    data = dict(BASE)
    data.update(changes)
    return schedule_n(reviewed=True, **data)


class ScheduleNTests(unittest.TestCase):
    def test_all_no_and_no_counts_is_not_required(self):
        result = run()
        self.assertFalse(result["schedule_required"])
        self.assertEqual(result["attachments"], [])
        self.assertEqual(result["line_7c"], "0.00")

    def test_yes_on_line_1a_lists_form_8858_or_statement(self):
        result = run(line_1a="yes", forms_8858="2", forms_8964_tra_us="1", forms_8964_tra_cfc="1")
        self.assertTrue(result["schedule_required"])
        self.assertEqual(result["counts"]["forms_8858"], 2)
        self.assertEqual(result["counts"]["forms_8964_tra_us"], 1)
        self.assertEqual(result["counts"]["forms_8964_tra_cfc"], 1)
        self.assertTrue(any("Form 8858" in item for item in result["attachments"]))
        self.assertTrue(any("8964-TRA" in item for item in result["attachments"]))

    def test_line_1a_yes_with_zero_8858_is_flagged_not_refused(self):
        result = run(line_1a="yes")
        self.assertTrue(result["schedule_required"])
        self.assertTrue(any("statement in lieu" in item for item in result["attachments"]))
        self.assertTrue(any("Line 1a Yes" in note for note in result["review_notes"]))

    def test_country_required_for_6a_yes_and_refused_for_no(self):
        result = run(line_6a="yes", foreign_country="Canada")
        self.assertEqual(result["line_6b"], "Canada")
        self.assertTrue(any("FinCEN Form 114" in item for item in result["attachments"]))
        with self.assertRaisesRegex(ValueError, "6b"):
            run(line_6a="yes")
        with self.assertRaisesRegex(ValueError, "6b"):
            run(line_6a="no", foreign_country="Canada")

    def test_extraterritorial_lines_7b_7c(self):
        result = run(line_7a="yes", forms_8873="1", line_7c="1250.50")
        self.assertEqual(result["line_7c"], "1250.50")
        self.assertTrue(any("8873" in item for item in result["attachments"]))
        with self.assertRaisesRegex(ValueError, "7b"):
            run(line_7a="yes", forms_8873="0", line_7c="0")
        with self.assertRaisesRegex(ValueError, "7b"):
            run(line_7a="no", forms_8873="1")
        with self.assertRaisesRegex(ValueError, "7b"):
            run(line_7a="no", line_7c="1.00")

    def test_counts_and_line_7c_validation(self):
        with self.assertRaisesRegex(ValueError, "whole number"):
            run(forms_5471="1.5")
        with self.assertRaisesRegex(ValueError, "whole number"):
            run(forms_8865="-1")
        with self.assertRaisesRegex(ValueError, "whole number"):
            run(forms_8858=True)
        with self.assertRaisesRegex(ValueError, "nonnegative|zero or more"):
            run(line_7c="-0.01")

    def test_yes_answers_require_all_answers_and_review(self):
        partial = dict(BASE)
        partial.pop("line_8")
        with self.assertRaisesRegex(ValueError, "line 8"):
            schedule_n(reviewed=True, **partial)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            schedule_n(**BASE)

    def test_other_yes_answers_and_attachments(self):
        result = run(line_3="yes", line_5="yes", line_8="yes", forms_8865="1", forms_5471="3")
        self.assertTrue(result["schedule_required"])
        joined = " ".join(result["attachments"])
        for text in ("foreign partnership", "Form 3520", "Form 8938", "8865", "5471"):
            self.assertIn(text, joined)

    def test_wrong_year_refused(self):
        with self.assertRaisesRegex(ValueError, "2025"):
            schedule_n(reviewed=True, tax_year=2024, **BASE)


if __name__ == "__main__":
    unittest.main()
