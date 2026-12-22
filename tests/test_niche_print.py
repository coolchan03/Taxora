import json
import unittest
from pathlib import Path

from taxora import form_screens
from taxora.field_map_generated import field_for, field_type
from taxora.print_set import order_forms
from taxora.workspace import STANDALONE_RETURNS

CHECKED = [f for f in form_screens.NICHE_TITLES if f in form_screens.available_forms()]


class NicheScreenTests(unittest.TestCase):
    def test_forms_have_screens(self):
        for form in ("8840", "461", "6198", "4835", "172", "4970", "8282", "1041", "1041sd", "1041si"):
            self.assertIn(form, CHECKED)

    def test_every_field_maps_and_orders(self):
        for form in CHECKED:
            for section in form_screens.sections_for(form):
                for field in section.fields:
                    page, line = field.name.split(":")[1:]
                    name = field_for(form, 2025, int(page[1:]), line)
                    self.assertEqual(field_type(form, 2025, name) == "/Btn", field.kind == "choice", (form, field.name))
            primary = form if form in STANDALONE_RETURNS else "1041"
            self.assertEqual(order_forms(primary, [] if form == primary else [form])[0], primary)

    def test_one_key_per_box(self):
        for form in CHECKED:
            path = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps" / f"{form}-2025.json"
            mapped = json.loads(path.read_text(encoding="utf-8"))["mapped"]
            self.assertEqual(len(mapped), len(set(mapped.values())), form)

    def test_text_lines_print_as_typed_and_money_is_formatted(self):
        self.assertEqual(form_screens.print_values("8840", {"8840:p1:2": "Canada"}), {(1, "2"): "Canada"})
        self.assertEqual(form_screens.print_values("461", {"461:p1:9": "-500"}), {(1, "9"): "-500.00"})
        with self.assertRaises(ValueError):
            form_screens.print_values("461", {"461:p1:9": "lots"})

    def test_reserved_lines_have_no_field(self):
        for form, key in (("461", "461:p1:1"), ("4835", "4835:p1:33"), ("1041n", "1041n:p1:10")):
            if form in CHECKED:
                names = {f.name for s in form_screens.sections_for(form) for f in s.fields}
                self.assertNotIn(key, names)


if __name__ == "__main__":
    unittest.main()
