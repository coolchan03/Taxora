import unittest
from decimal import Decimal

from taxora import form1120s_print_page1 as p
from taxora.diagnostics import DiagnosticError


class Form1120SPage1PrintTests(unittest.TestCase):
    def test_render_page1_includes_captions_and_values(self):
        text = p.render({"1c": Decimal("495000.00"), "3": Decimal("295000.00"),
                         "6": Decimal("299500.00"), "21": Decimal("167000.00"),
                         "22": Decimal("132500.00"), "23c": Decimal("0.00"),
                         "24z": Decimal("10000.00"), "25": Decimal("0.00"),
                         "26": Decimal("0.00"), "27": Decimal("10000.00")},
                        entity_name="Synthetic S Corp", ein="00-0000000", fileable=False)
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Form 1120-S (2025)", text)
        self.assertIn("Ordinary business income (loss)", text)
        self.assertIn("132,500.00", text)

    def test_missing_line_is_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            p.render({}, entity_name="Synthetic S Corp", ein="00-0000000", fileable=False)
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1120-S")


if __name__ == "__main__":
    unittest.main()
