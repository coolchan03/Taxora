"""Schedule O (Form 990) builder (taxora/form990_schedule_o.py). Synthetic values, checked by hand.
Source: f990so.pdf and i990so.pdf (Rev. December 2024, continuous use for 2024 and later years)."""
import unittest

from taxora.form990_schedule_o import (AMENDED_REFERENCE, FORM_990, FORM_990EZ, pdf_fields,
                                       normalize_reference, schedule_o)


def build(entries=None, **kw):
    args = dict(form=FORM_990, entries=entries if entries is not None else {
        "Part VI line 11b": "The board reviews the draft Form 990 before filing.",
        "Part VI line 19": "Documents are available on request at the office."},
        required=("Part VI line 11b", "Part VI line 19"), reviewed=True)
    args.update(kw)
    return schedule_o(**args)


class ScheduleOTests(unittest.TestCase):
    def test_every_form_990_filer_has_the_two_required_entries_in_order(self):
        r = build({"Part VI line 19": "Available on request.", "Part VI line 11b": "Board review."})
        self.assertEqual([e["reference"] for e in r["entries"]], ["Part VI line 11b", "Part VI line 19"])
        self.assertEqual(r["text"],
                         "Form 990, Part VI line 11b: Board review.\n\n"
                         "Form 990, Part VI line 19: Available on request.")
        self.assertEqual(r["count"], 2)

    def test_order_follows_part_and_line_sequence(self):
        r = build({"Part XII line 3b": "The audit was not required after review.",
                   "Part V line 3b": "No unrelated business income.",
                   "Part IX line 11g": "Legal fees $12,500.00 and consulting $3,000.00.",
                   "Part III line 4d": "Literacy tutoring for 120 adults."},
                  required=())
        self.assertEqual([e["reference"] for e in r["entries"]],
                         ["Part III line 4d", "Part V line 3b", "Part IX line 11g", "Part XII line 3b"])
        self.assertEqual([e["number"] for e in r["entries"]], [1, 2, 3, 4])

    def test_reference_forms_are_accepted(self):
        for written, expected in (("Form 990, Part VI, Line 2", "Part VI line 2"),
                                  ("form 990 part vi line 2", "Part VI line 2"),
                                  ("Part VI, Line 12c (Yes)", "Part VI line 12c"),
                                  ("Part IX, Line 24e - other expenses", "Part IX line 24e")):
            self.assertEqual(normalize_reference(FORM_990, written), expected)

    def test_990ez_references_and_form_mismatch(self):
        r = build({"Form 990-EZ, Part V, Line 35b": "Gross income was below $1,000.",
                   "Part I line 8": "Book sales of $450.00."}, form=FORM_990EZ, required=())
        self.assertEqual(resolve(r), ["Part I line 8", "Part V line 35b"])
        with self.assertRaisesRegex(ValueError, "names Form 990"):
            normalize_reference(FORM_990EZ, "Form 990, Part VI, line 2")
        with self.assertRaisesRegex(ValueError, "does not have"):
            normalize_reference(FORM_990EZ, "Part VI line 2")

    def test_missing_required_or_blank_or_duplicate_is_refused(self):
        with self.assertRaisesRegex(ValueError, "missing the required explanation for Part VI line 11b"):
            build({"Part VI line 19": "Available on request."})
        with self.assertRaisesRegex(ValueError, "blank"):
            build({"Part VI line 11b": "   "}, required=())
        with self.assertRaisesRegex(ValueError, "more than one entry"):
            build([("Part VI line 2", "One."), ("Form 990, Part VI, Line 2", "Two.")], required=())

    def test_social_security_number_is_refused(self):
        with self.assertRaisesRegex(ValueError, "Social Security number"):
            build({"Part VI line 11b": "Reviewed by Jane Doe, 123-45-6789."})

    def test_part_ix_needs_a_dollar_amount(self):
        with self.assertRaisesRegex(ValueError, "dollar amount"):
            build({"Part IX line 11g": "Legal fees and consulting."}, required=())
        ok = build({"Part IX line 11g": "Legal fees $12,500.00."}, required=())
        self.assertIn("$12,500.00", ok["text"])

    def test_amended_return_requires_the_amendment_list(self):
        with self.assertRaisesRegex(ValueError, "amended-return box"):
            build(amended_return=True)
        r = build({AMENDED_REFERENCE: "Part VIII line 1 changed to correct revenue."}, amended_return=True,
                  required=())
        self.assertEqual(r["entries"][0]["reference"], AMENDED_REFERENCE)

    def test_pdf_fields_use_official_names_and_validate_identity(self):
        fields = pdf_fields(form=FORM_990, entries={"Part VI line 11b": "Board review.",
                                                    "Part VI line 19": "Available on request."},
                            name="Example Literacy Fund", ein="12-3456789",
                            required=("Part VI line 11b", "Part VI line 19"), reviewed=True)
        self.assertEqual(set(fields), {"f1_1", "f1_2", "f1_3"})
        self.assertEqual(fields["f1_1"], "Example Literacy Fund")
        self.assertEqual(fields["f1_2"], "12-3456789")
        self.assertTrue(fields["f1_3"].startswith("Form 990, Part VI line 11b:"))
        with self.assertRaisesRegex(ValueError, "employer identification"):
            pdf_fields(form=FORM_990, entries={"Part VI line 11b": "Board review.",
                                               "Part VI line 19": "Available on request."},
                       name="Example", ein="123456789", reviewed=True)
        with self.assertRaisesRegex(ValueError, "organization name"):
            pdf_fields(form=FORM_990, entries={"Part VI line 11b": "Board review.",
                                               "Part VI line 19": "Available on request."},
                       name="  ", ein="12-3456789", reviewed=True)

    def test_unreviewed_and_unknown_form_refused(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            build(reviewed=False)
        with self.assertRaisesRegex(ValueError, "990 and Form 990-EZ"):
            build(form="990-T")
        with self.assertRaisesRegex(ValueError, "part and line"):
            normalize_reference(FORM_990, "Schedule A")


def resolve(result):
    return [e["reference"] for e in result["entries"]]


if __name__ == "__main__":
    unittest.main()
