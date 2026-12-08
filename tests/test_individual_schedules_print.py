import unittest
from decimal import Decimal

from taxora.individual_schedules_print import render_schedule


class IndividualSchedulePrintTests(unittest.TestCase):
    def test_schedule2_renders_exact_values_and_draft_banner(self):
        text = render_schedule("Schedule 2 (Form 1040)",
                               {"8": Decimal("100.00"), "21": Decimal("100.00")},
                               captions={"8": "Printed Schedule 2 line 8", "21": "Printed Schedule 2 line 21"},
                               entity_name="Synthetic Taxpayer", line_order=("8", "21"))
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("100.00", text)

    def test_unknown_line_and_missing_caption_are_refused(self):
        with self.assertRaises(ValueError):
            render_schedule("Schedule 3 (Form 1040)", {"99": "1.00"}, captions={},
                            entity_name="Synthetic", line_order=("1",))


if __name__ == "__main__":
    unittest.main()
