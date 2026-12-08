import unittest
from decimal import Decimal

from taxora.form1120s_schedule_print import render_schedule_k, render_schedule_lines, render_schedule_l
from taxora.diagnostics import DiagnosticError


class Form1120SSchedulePrintTests(unittest.TestCase):
    def test_schedule_k_renders_printed_lines_and_draft_banner(self):
        values = {key: Decimal("0.00") for key in
                  ("1", "2", "3c", "4", "5a", "6", "7", "8a", "9", "10",
                   "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        values["1"] = Decimal("100000.00")
        values["18"] = Decimal("100000.00")
        captions = {key: f"Printed caption {key}" for key in (*values, "18")}
        text = render_schedule_k(values, captions=captions, entity_name="Synthetic S Corp", ein="00-0000000")
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Schedule K (Form 1120-S)", text)
        self.assertIn("100,000.00", text)

    def test_unknown_line_is_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            render_schedule_k({"99": "1.00"}, captions={}, entity_name="Synthetic", ein="00-0000000")
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1120-S")

    def test_m1_lines_use_the_same_strict_renderer(self):
        text = render_schedule_lines("Schedule M-1 (Form 1120-S)",
                                     {"1": Decimal("90000.00"), "4": Decimal("92500.00"),
                                      "7": Decimal("1000.00"), "8": Decimal("91500.00")},
                                     captions={key: f"Printed M-1 caption {key}" for key in ("1", "4", "7", "8")},
                                     entity_name="Synthetic S Corp", ein="00-0000000",
                                     line_order=("1", "4", "7", "8"))
        self.assertIn("Schedule M-1", text)
        self.assertIn("91,500.00", text)

    def test_schedule_l_renders_beginning_and_end_columns(self):
        text = render_schedule_l({"1": {"beginning": Decimal("100.00"), "end": Decimal("125.00")}},
                                 captions={"1": "Printed Schedule L caption 1"},
                                 entity_name="Synthetic S Corp", ein="00-0000000")
        self.assertIn("Schedule L", text)
        self.assertIn("100.00", text)
        self.assertIn("125.00", text)


if __name__ == "__main__":
    unittest.main()
