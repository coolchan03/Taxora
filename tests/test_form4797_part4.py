"""Form 4797 Part IV lines 33-35 (checklist 9.5 draft). Source: f4797--2025.pdf Part IV captions."""
import unittest
from taxora.form4797_part4 import part4, Form4797Part4Error


class Part4(unittest.TestCase):
    def test_recapture_each_column(self):
        # column (a): line 33 = 5,000; line 34 = 1,200 -> line 35 = 3,800.
        # column (b): line 33 = 800; line 34 = 800 -> line 35 = 0.
        r = part4(line33_a="5000.00", line34_a="1200.00", line33_b="800.00", line34_b="800.00")
        self.assertEqual((r["line35_a"], r["line35_b"]), ("3800.00", "0.00"))

    def test_negative_refused(self):
        with self.assertRaises(Form4797Part4Error):
            part4(line33_a="-1.00")


if __name__ == "__main__":
    unittest.main()
