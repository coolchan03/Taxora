import unittest
from decimal import Decimal

from taxora.form1120_chain_print import render_page1


class Form1120ChainPrintTests(unittest.TestCase):
    def test_chain_lines_render_as_draft(self):
        text = render_page1({"1c": Decimal("990000.00"), "3": Decimal("590000.00"),
                             "11": Decimal("598000.00"), "27": Decimal("200000.00"),
                             "28": Decimal("398000.00"), "29c": Decimal("0.00"),
                             "30": Decimal("398000.00"), "31": Decimal("83580.00"),
                             "35": Decimal("0.00"), "36": Decimal("0.00")},
                            entity_name="Synthetic C Corp", ein="00-0000000", fileable=False)
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Form 1120 (2025)", text)
        self.assertIn("398000.00", text)

    def test_invalid_line_is_refused(self):
        with self.assertRaises(ValueError):
            render_page1({"99": "1.00"}, entity_name="Synthetic", ein="00-0000000", fileable=True)


if __name__ == "__main__":
    unittest.main()
