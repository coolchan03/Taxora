import unittest

from taxora import return_entry_model as rem
from taxora.diagnostics import DiagnosticError

SYNTH_SPEC = (("1", "amount"), ("2", "amount"), ("3", "text"))


class CaptionRefusalTests(unittest.TestCase):
    def test_field_without_registry_caption_is_refused(self):
        with self.assertRaisesRegex(DiagnosticError, "missing printed caption"):
            rem.build_form_fields("synth", specs={"synth": SYNTH_SPEC}, registry={})

    def test_blank_caption_is_refused(self):
        registry = {("synth", "1"): "   ", ("synth", "2"): "B", ("synth", "3"): "C"}
        with self.assertRaisesRegex(DiagnosticError, "missing printed caption"):
            rem.build_form_fields("synth", specs={"synth": SYNTH_SPEC}, registry=registry)

    def test_one_missing_caption_refuses_the_whole_form(self):
        registry = {("synth", "1"): "A", ("synth", "2"): "B"}
        with self.assertRaisesRegex(DiagnosticError, "missing printed caption"):
            rem.build_form_fields("synth", specs={"synth": SYNTH_SPEC}, registry=registry)

    def test_unknown_form_is_refused(self):
        with self.assertRaisesRegex(DiagnosticError, "unknown form"):
            rem.build_form_fields("form_9999", specs={}, registry={})

    def test_form_without_a_sourced_line_list_is_refused(self):
        with self.assertRaisesRegex(DiagnosticError, "no sourced line list"):
            rem.build_form_fields("1040", specs={}, registry={})


class FieldListTests(unittest.TestCase):
    def setUp(self):
        self.registry = {("synth", line): f"Caption {line}" for line, _ in SYNTH_SPEC}

    def test_each_field_has_line_caption_and_type(self):
        fields = rem.build_form_fields("synth", specs={"synth": SYNTH_SPEC}, registry=self.registry)
        self.assertEqual(len(fields), len(SYNTH_SPEC))
        for field in fields:
            self.assertEqual(field.caption, f"Caption {field.line}")
            self.assertIn(field.type, rem.FIELD_TYPES)

    def test_field_order_follows_the_spec(self):
        fields = rem.build_form_fields("synth", specs={"synth": SYNTH_SPEC}, registry=self.registry)
        self.assertEqual([f.line for f in fields], ["1", "2", "3"])


class SupportedFormsTests(unittest.TestCase):
    def test_supported_forms_are_the_listed_returns(self):
        self.assertEqual(
            rem.SUPPORTED_FORMS,
            ("1040", "schedule_a", "schedule_c", "schedule_e", "form_8949",
             "form_4797", "form_8995a", "form_6251", "form_1120_p1"),
        )

    def test_form_1120s_page_1_is_not_listed_until_built(self):
        self.assertNotIn("form_1120s_p1", rem.SUPPORTED_FORMS)


if __name__ == "__main__":
    unittest.main()
