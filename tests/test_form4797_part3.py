"""Form 4797 Part III lines 20-32 (checklist 9.5 draft). Source: f4797--2025.pdf Part III captions."""
import unittest
from taxora.form4797_part3 import part3, Form4797Part3Error


class Part3(unittest.TestCase):
    def test_single_1245_property(self):
        # line 20 = 10,000; line 21 = 8,000; line 22 = 3,000 -> 23 = 5,000; 24 = 5,000.
        # 25a = 3,000 -> 25b = 3,000; line 30 = 5,000; line 31 = 3,000; line 32 = 2,000 (capital gain part).
        r = part3([{"line20": "10000.00", "line21": "8000.00", "line22": "3000.00", "line25a": "3000.00"}])
        self.assertEqual((r["columns"][0]["23"], r["columns"][0]["24"], r["columns"][0]["25b"]),
                         ("5000.00", "5000.00", "3000.00"))
        self.assertEqual((r["line30"], r["line31"], r["line32"]), ("5000.00", "3000.00", "2000.00"))

    def test_section_1250_additional_depreciation_cap(self):
        # line 24 = 5,000; 26a = 1,000 -> 26c = 4,000; 26d = 500 -> 26e = 500; 26b = 200 input;
        # 26g = 200 + 500 + 0 = 700.
        r = part3([{"line20": "10000.00", "line21": "8000.00", "line22": "3000.00", "line26a": "1000.00",
                    "line26b": "200.00", "line26d": "500.00"}])
        self.assertEqual((r["columns"][0]["26c"], r["columns"][0]["26e"], r["columns"][0]["26g"]),
                         ("4000.00", "500.00", "700.00"))

    def test_gain_capped_at_line24(self):
        # line 24 = 1,000; line 25a = 3,000 -> 25b = 1,000.
        r = part3([{"line20": "1000.00", "line21": "0.00", "line22": "0.00", "line25a": "3000.00"}])
        self.assertEqual(r["columns"][0]["25b"], "1000.00")

    def test_four_columns_summed(self):
        col = {"line20": "1000.00", "line21": "0.00", "line22": "0.00"}
        r = part3([col, col, col, col])
        self.assertEqual((r["line30"], r["line31"]), ("4000.00", "0.00"))

    def test_too_many_columns_refused(self):
        with self.assertRaises(Form4797Part3Error):
            part3([{}] * 5)

    def test_negative_refused(self):
        with self.assertRaises(Form4797Part3Error):
            part3([{"line20": "-1.00"}])


if __name__ == "__main__":
    unittest.main()
