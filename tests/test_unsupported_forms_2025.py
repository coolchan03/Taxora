"""Forms 8867, 5472, 8858 and 8938 have no 2025 revision published by the IRS.

A 2025 return that needs one of them must be refused with a plain, specific message and never
computed or printed. 2024 and 2026 paths are not affected. Synthetic inputs only.
"""
import unittest

from taxora.coverage import coverage
from taxora.diagnostics import DiagnosticError
from taxora.form1040_from_data import form1040_from_data
from taxora.form1065_schedule_b import KEYS, YES_NO, schedule_b
from taxora.form1065_schedule_b10 import question_10
from taxora.form1120_return import _schedule_k
from taxora.unsupported_forms import UNSUPPORTED_2025, message

Q10 = question_10(section_754_election=False, effective_date=None)


def _b_answers():
    a = {k: False for k in YES_NO}
    a.update({"1": "c", "1_other": None, "16b": None, "11": False, "32": False,
              "13a": 0, "15": 0, "17": 0, "18": 0, "26": 0, "3a_rows": [], "3b_rows": [], "8_country": None,
              "14_forms_8805": None, "22_amount": None, "25_amount": None, "28_percent": None,
              "33_schedule_b2_total": None})
    assert set(a) == set(KEYS)
    return a


FILER = {"birth_date": "1990-06-01", "valid_ssn_by_due_date": True, "nonresident_alien_part_of_2025": False,
         "files_form_2555": False, "main_home_in_us_over_half_2025": True,
         "could_be_qualifying_child_of_another": False, "can_be_claimed_as_dependent": False}
CHILD = {"age_at_year_end": 10, "qualifying_child": True, "us_citizen_national_or_resident": True,
         "tin": "valid_ssn"}
KID = {"relationship": "son", "birth_date": "2015-05-01", "days_lived_with_you_in_us": 365, "valid_ssn": True}
ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}


class RegistryTests(unittest.TestCase):
    def test_each_form_is_unsupported_for_2025_with_the_plain_reason(self):
        for number in ("8867", "5472", "8858", "8938"):
            with self.subTest(form=number):
                entry = coverage(2025, "US", number, item_type="schedule")
                self.assertEqual(entry["calculation"], "unsupported")
                self.assertFalse(entry["return_complete"])
                self.assertEqual(entry["reason"], message(number))
                self.assertIn(f"Form {number} has no 2025 revision published by the IRS; "
                              "this return cannot be finished for 2025", entry["reason"])

    def test_only_2025_is_refused_by_the_registry(self):
        for number in ("8867", "5472", "8858", "8938"):
            entry = coverage(2026, "US", number, item_type="schedule")
            self.assertIsNone(entry["reason"])
        self.assertEqual(set(UNSUPPORTED_2025), {"8867", "5472", "8858", "8938"})


class Form8938Tests(unittest.TestCase):
    """Form 1065 Schedule B line 20: specified domestic entity required to file Form 8938."""

    def test_2025_refuses_with_the_form_and_line(self):
        a = _b_answers()
        a["20"] = True
        with self.assertRaises(DiagnosticError) as ctx:
            schedule_b(a, Q10, tax_year=2025)
        d = ctx.exception.diagnostic
        self.assertEqual((d.form, d.line), ("Form 1065 Schedule B", "20"))
        self.assertIn("Form 8938 has no 2025 revision published by the IRS; this return cannot be finished for 2025",
                      str(ctx.exception))
        self.assertIn("Fix:", str(ctx.exception))

    def test_no_answer_is_not_refused_for_8938(self):
        model = schedule_b(_b_answers(), Q10, tax_year=2025)
        self.assertEqual(model["attachments"], [])


class Form8858Tests(unittest.TestCase):
    """Form 1065 Schedule B line 13a: number of Forms 8858 attached."""

    def test_2025_refuses_a_count_above_zero(self):
        a = _b_answers()
        a["13a"] = 2
        with self.assertRaises(DiagnosticError) as ctx:
            schedule_b(a, Q10, tax_year=2025)
        self.assertEqual(ctx.exception.diagnostic.line, "13a")
        self.assertIn("Form 8858 has no 2025 revision published by the IRS; this return cannot be finished for 2025",
                      str(ctx.exception))

    def test_zero_forms_is_not_refused(self):
        model = schedule_b(_b_answers(), Q10, tax_year=2025)
        self.assertIsNotNone(model)


class Form5472Tests(unittest.TestCase):
    """Form 1120 Schedule K question 7: 25% foreign-owned corporation with Forms 5472 attached."""

    def _schedule_k(self, tax_year):
        return _schedule_k({"page1": {}, "schedule_k": {"7": {"percent": "30", "country": "CA", "forms_5472": 1}}},
                           {}, tax_year=tax_year)

    def test_2025_refuses_with_the_form_and_line(self):
        with self.assertRaises(DiagnosticError) as ctx:
            self._schedule_k(2025)
        self.assertEqual((ctx.exception.diagnostic.form, ctx.exception.diagnostic.line),
                         ("Form 1120 Schedule K", "7"))
        self.assertIn("Form 5472 has no 2025 revision published by the IRS; this return cannot be finished for 2025",
                      str(ctx.exception))

    def test_2025_with_zero_forms_passes_this_check(self):
        q = {"page1": {}, "schedule_k": {"7": {"percent": "30", "country": "CA", "forms_5472": 0}}}
        try:                                           # later checks need page1 values; only the 5472 check matters here
            _schedule_k(q, {}, tax_year=2025)
        except Exception as exc:                       # noqa: BLE001
            self.assertNotIn("Form 5472", str(exc))


class Form8867Tests(unittest.TestCase):
    """Form 1040 earned income credit claimed: a paid preparer must file Form 8867."""

    def test_2025_earned_income_credit_is_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            form1040_from_data(
                filing_status="hoh", itemized=False,
                lines=dict(ZERO, **{"1z": "25000", "12e": "23625", "25d": "1000"}),
                eic={"filer": FILER, "children": [KID], "earned_income": "25000", "investment_income": "0",
                     "no_disallowance_requiring_8862": True},
                child_credits={"filer_tins": ["valid_ssn"], "dependents": [CHILD]})
        self.assertIn("Form 8867 has no 2025 revision published by the IRS; this return cannot be finished for 2025",
                      str(ctx.exception))
        self.assertIn("Fix:", str(ctx.exception))


class MessageTests(unittest.TestCase):
    def test_message_text_is_exact(self):
        self.assertEqual(message("8938"),
                         "Form 8938 has no 2025 revision published by the IRS; this return cannot be finished for 2025")


if __name__ == "__main__":
    unittest.main()
