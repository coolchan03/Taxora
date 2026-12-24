"""Form 8804 joined to the Form 1065 return: Schedule B question 14 gives the number of Forms 8805
(2025 Form 1065, Schedule B question 14). Synthetic."""
import unittest

from taxora.individual_payroll import WorkpaperError
class Form8804InTheForm1065Return(unittest.TestCase):
    def test_question_14_counts_forms_8805(self):
        from taxora.form1065_return import build
        from taxora.individual_payroll import digest
        from test_form1065_return import return_input
        from test_form8804 import partner, q as wq
        w = wq([partner("B", False, ordinary="10000")])
        q = return_input()
        q["form_8804"] = {"workpaper": w, "digest": digest(w)}
        with self.assertRaises(WorkpaperError):    # question 14 is No in the base answers
            build(q)
        q["schedule_b"]["answers"].update({"14": True, "14_forms_8805": 1})
        self.assertEqual(build(q)["forms"]["form_8804"]["lines"]["5b"], "3700.00")
        # 2024: Form 8804 (Rev. November 2022) has the same Part III lines and rates; refund on line 14.
        with self.assertRaisesRegex(WorkpaperError, "tax year must be the return's"):
            build(q, tax_year=2024)
        w24 = dict(w, tax_year=2024)
        q["form_8804"] = {"workpaper": w24, "digest": digest(w24)}
        f = build(q, tax_year=2024)["forms"]["form_8804"]
        self.assertEqual((f["lines"]["5b"], f["refund_line"]), ("3700.00", "14"))
        self.assertIn("Rev. 11-2022", f["source"])


if __name__ == "__main__":
    unittest.main()
