"""Form 1065 return input takes the print-only page 1 header inputs (synthetic data)."""
import copy
import unittest

from taxora.form1065_pdf import build_1065_pdf, default_template_dir, form_values
from taxora.form1065_return import build
from taxora.individual_payroll import WorkpaperError
from tests.test_form1065_pdf_set import header_print_inputs, q_with_parts

TEMPLATES = default_template_dir()


class HeaderPrintReturnInput(unittest.TestCase):
    def test_return_input_carries_header_print_into_page_1(self):
        q = q_with_parts()
        q["header_print"] = header_print_inputs()
        result = build(q)
        self.assertEqual(result["forms"]["header_print"]["tax_year_begin"], "07-01")
        values = form_values(result, q)["1065"]
        expected = {(1, "w1"): "07-01", (1, "w2"): "06-30", (1, "w3"): "26",
                    (1, "w9"): "Suite 200", (1, "w12"): "Springfield",
                    (1, "w13"): "IL", (1, "w14"): "US", (1, "w15"): "62701",
                    (1, "cb10"): "X", (1, "cb11"): "X", (1, "w21"): "123456789",
                    (1, "w22"): "987654321", (1, "cb13"): "X"}
        for key, value in expected.items():
            self.assertEqual(values.get(key), value, key)
        self.assertNotIn((1, "cb12"), values)

    def test_without_header_print_page_1_has_no_print_only_values(self):
        q = q_with_parts()
        result = build(q)
        self.assertIsNone(result["forms"]["header_print"])
        values = form_values(result, q)["1065"]
        for key in ((1, "w1"), (1, "w2"), (1, "w3"), (1, "w21"), (1, "cb10")):
            self.assertNotIn(key, values)

    def test_explicit_argument_still_overrides_the_return_input(self):
        q = q_with_parts()
        q["header_print"] = header_print_inputs()
        other = header_print_inputs()
        other["tax_year_begin"], other["tax_year_end"] = "01-01", "12-31"
        other["tax_year_end_year"] = "25"
        values = form_values(build(q), q, header_print=other)["1065"]
        self.assertEqual(values.get((1, "w1")), "01-01")
        self.assertEqual(values.get((1, "w3")), "25")

    def test_bad_header_print_inputs_are_refused_by_the_return_input(self):
        bad_inputs = [
            "not a mapping",
            {"unknown_key": "x"},
            {"tax_year_begin": "07-01"},
            {"tax_year_begin": "02-30", "tax_year_end": "06-30", "tax_year_end_year": "26"},
            {"item_k": ["3"]},
            {"direct_deposit": {"routing_number": "12345678", "account_number": "987654321",
                                "account_type": "checking"}},
            {"direct_deposit": {"routing_number": "123456789", "account_number": "987654321",
                                "account_type": "money market"}},
            {"address": {"street": "1 Main St", "suite": "x", "bogus": "y"}},
        ]
        for value in bad_inputs:
            q = q_with_parts()
            q["header_print"] = value
            with self.subTest(value=value):
                with self.assertRaises(WorkpaperError):
                    build(q)

    def test_header_print_is_refused_for_2024(self):
        q = q_with_parts()
        q["header_print"] = header_print_inputs()
        with self.assertRaises(WorkpaperError):
            build(q, tax_year=2024)

    def test_return_input_does_not_change_when_header_print_absent(self):
        q = q_with_parts()
        before = copy.deepcopy(q)
        build(q)
        self.assertEqual(q, before)


@unittest.skipUnless(TEMPLATES, "needs pinned 2025 Form 1065 and K-1 templates")
class HeaderPrintReturnSet(unittest.TestCase):
    def test_return_input_header_print_reaches_the_pdf_set(self):
        q = q_with_parts()
        q["header_print"] = header_print_inputs()
        _, pdf, manifest = build_1065_pdf(q, TEMPLATES)
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(manifest["forms"][0]["form"], "1065")


if __name__ == "__main__":
    unittest.main()
