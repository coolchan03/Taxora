import unittest
from decimal import Decimal

from taxora.form1065_chain_print import render_page1


class Form1065ChainPrintTests(unittest.TestCase):
    def test_chain_lines_render_with_printed_captions(self):
        text = render_page1({"1c": Decimal("495000.00"), "2": Decimal("200000.00"),
                             "3": Decimal("295000.00"), "4": Decimal("1000.00"),
                             "5": Decimal("0.00"), "6": Decimal("2000.00"),
                             "7": Decimal("3000.00"), "8": Decimal("301000.00"),
                             "9": Decimal("60000.00"), "10": Decimal("0.00"),
                             "11": Decimal("1500.00"), "12": Decimal("0.00"),
                             "13": Decimal("12000.00"), "14": Decimal("4000.00"),
                             "15": Decimal("2500.00"), "16c": Decimal("8000.00"),
                             "17": Decimal("0.00"), "18": Decimal("0.00"),
                             "19": Decimal("0.00"), "20": Decimal("0.00"),
                             "21": Decimal("5000.00"), "22": Decimal("93000.00"),
                             "23": Decimal("208000.00")}, fileable=False)
        self.assertIn("DRAFT", text)
        self.assertIn("Ordinary business income (loss)", text)
        self.assertIn("208000.00", text)

    def test_missing_chain_line_is_refused(self):
        with self.assertRaises(ValueError):
            render_page1({}, fileable=True)


if __name__ == "__main__":
    unittest.main()
