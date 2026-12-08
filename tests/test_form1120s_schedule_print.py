import unittest
from decimal import Decimal

from taxora.form1120s_schedule_print import render_schedule_k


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
        with self.assertRaises(ValueError):
            render_schedule_k({"99": "1.00"}, captions={}, entity_name="Synthetic", ein="00-0000000")


if __name__ == "__main__":
    unittest.main()
