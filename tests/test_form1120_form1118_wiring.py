import os
import unittest
from decimal import Decimal as D

from taxora.form1118 import compute as compute1118
from taxora.form1120_chain import schedule_j
from tests.test_form1118 import request


NEEDS_REFS = unittest.skipUnless(os.path.isdir(os.path.join(os.path.dirname(__file__), '..', 'references')),
                                 'needs the gitignored references PDFs for Form 1118')


class Form1118ScheduleJTests(unittest.TestCase):
    @NEEDS_REFS
    def test_line_5a_is_part_iii_line_10(self):
        data = request(tax="21000")
        expected = compute1118(data)["part_iii_line10"]
        r = schedule_j(taxable_income="100000.00", form_1118=data)
        self.assertEqual(r["form_1118"]["part_iii_line10"], expected)
        self.assertEqual(r["6"], expected)
        self.assertEqual(r["7"], D("21000.00") - expected)

    def test_double_entry_refused(self):
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", form_1118=request(), credit_lines={"5a": "1.00"})

    @NEEDS_REFS
    def test_us_tax_above_line_4_refused(self):
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", form_1118=request(tax="99999"))


if __name__ == "__main__":
    unittest.main()
