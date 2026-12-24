"""Form 1065 (2025) print set: Paid Preparer Use Only block and the Schedule B 4a/4b refusal.

The 2025 form has no Schedule B question 4a or 4b: question 4 is one Yes/No on the four
conditions. A 4a/4b statement is therefore refused, not printed. The preparer block takes
its names and numbers from the return's ``preparer`` input; a missing input is refused for
the print set (a null ``paid_preparer`` is an answer: the partnership prepares its own return).
"""
import copy
import io
import re
import unittest

from pypdf import PdfReader

from taxora.form1065_pdf import FORM, K1_FORM, PREPARER_REFUSAL, form_values, return_pdf
from taxora.form1065_return import build
from taxora.form1065_schedule_b import schedule_b
from taxora.individual_payroll import WorkpaperError
from taxora.print_set import PrintSetError
from tests.test_form1065_return import k1_parts, return_input

HAVE_FORMS = FORM.is_file() and K1_FORM.is_file()


def _q(preparer=None, drop=False):
    q = return_input()
    q["k1_parts"] = k1_parts()
    if drop:
        q.pop("preparer", None)
    elif preparer is not None:
        q["preparer"] = preparer
    return q


class ScheduleB4aRefusal(unittest.TestCase):
    def test_question_4a_or_4b_is_refused_with_guidance(self):
        for key in ("4a", "4b", "4a_rows", "4b_rows"):
            with self.subTest(key=key):
                with self.assertRaises(WorkpaperError) as ctx:
                    schedule_b({key: []}, {}, tax_year=2025)
                message = str(ctx.exception)
                self.assertIn("no question 4a or 4b", message)
                self.assertIn("question 4", message)
                self.assertIn("no 4a/4b statement", message)


class PreparerPrintInput(unittest.TestCase):
    def test_missing_preparer_is_refused_for_the_print_set(self):
        q = _q(drop=True)
        result = build(q)
        self.assertIsNone(result["forms"]["preparer"])
        with self.assertRaises(PrintSetError) as ctx:
            form_values(result, q)
        self.assertEqual(str(ctx.exception), PREPARER_REFUSAL)
        self.assertIn("preparer", str(ctx.exception))

    def test_null_paid_preparer_is_an_answer(self):
        q = _q(preparer={"paid_preparer": None, "irs_may_discuss": None})
        values = form_values(build(q), q)
        self.assertIn("1065", values)

    def test_incomplete_paid_preparer_is_refused_by_the_input_check(self):
        q = _q(preparer={"paid_preparer": None, "irs_may_discuss": True})
        with self.assertRaises(WorkpaperError):
            build(q)
        p = copy.deepcopy(return_input()["preparer"])
        p["paid_preparer"]["ptin"] = "123456789"  # an SSN-shaped value is not a PTIN
        with self.assertRaises(WorkpaperError):
            build(_q(preparer=p))


@unittest.skipUnless(HAVE_FORMS, "The official 2025 Form 1065 and Schedule K-1 PDFs are not in the reference folder.")
class PreparerBlockPrinted(unittest.TestCase):
    def test_preparer_names_and_numbers_print_on_page_1(self):
        q = _q(preparer=copy.deepcopy(return_input()["preparer"]))
        _, pdf = return_pdf(q)
        page = re.sub(r"\s+", " ", PdfReader(io.BytesIO(pdf)).pages[0].extract_text())
        for entry in ("Sam Preparer", "P00000001", "Example Tax Firm", "00-0000003", "555-555-0101"):
            self.assertIn(entry, page)

    def test_missing_preparer_refuses_the_pdf_set(self):
        from taxora.form1065_pdf import build_1065_pdf
        q = _q(drop=True)
        with self.assertRaises(PrintSetError) as ctx:
            build_1065_pdf(q, FORM.parent)
        self.assertEqual(str(ctx.exception), PREPARER_REFUSAL)


if __name__ == "__main__":
    unittest.main()
