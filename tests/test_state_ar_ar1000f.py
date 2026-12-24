import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora.state_ar_ar1000f import compute_ar1000f, regular_table_tax

TABLE = Path(__file__).resolve().parent.parent / "data" / "ar-2025-regular-tax-table.json"


def run(**kw):
    base = dict(filing_status=1, adjusted_gross_income="52470", reviewed=True)
    base.update(kw)
    return compute_ar1000f(**base)


class Ar1000fTests(unittest.TestCase):
    def test_every_printed_row_and_contiguity(self):
        rows = json.loads(TABLE.read_text())
        self.assertEqual(len(rows), 950)
        self.assertEqual((rows[0][0], rows[-1][1]), (0, 100001))
        for i, (low, high, tax) in enumerate(rows):
            self.assertEqual(regular_table_tax(low), D(tax))
            self.assertEqual(regular_table_tax(high - 1), D(tax))
            if i:
                self.assertEqual(rows[i - 1][1], low)
                self.assertGreaterEqual(tax, rows[i - 1][2])

    def test_hand_read_rows(self):
        self.assertEqual(regular_table_tax(5000), D(0))
        self.assertEqual(regular_table_tax(5650), D(1))
        self.assertEqual(regular_table_tax(9000), D(69))
        self.assertEqual(regular_table_tax(13000), D(168))
        self.assertEqual(regular_table_tax(17000), D(292))
        self.assertEqual(regular_table_tax(45000), D(1337))
        self.assertEqual(regular_table_tax(60000), D(1922))
        self.assertEqual(regular_table_tax(99950), D(3809))

    def test_over_100000_uses_printed_formula(self):
        self.assertEqual(regular_table_tax(100001), D(3809))
        self.assertEqual(regular_table_tax(150000), D(5759))     # 3,809 + 3.9% x 50,000 = 1,950

    def test_return_standard_deduction(self):
        r = run()
        self.assertEqual((r["line27"], r["line28"]), (D("2470.00"), D("50000.00")))
        self.assertEqual(r["line29"], D("1532.00"))   # printed row 50,000-50,100 = $1,532 (49,900-50,000 is $1,528)

    def test_joint_itemized_and_small_income(self):
        r = run(filing_status=2, adjusted_gross_income="60000")
        self.assertEqual((r["line27"], r["line28"]), (D("4940.00"), D("55060.00")))
        self.assertEqual(r["line29"], regular_table_tax(55060))
        i = run(adjusted_gross_income="40000", itemized_deductions="12000")
        self.assertEqual((i["line27"], i["line28"]), (D("12000.00"), D("28000.00")))
        s = run(adjusted_gross_income="1000")
        self.assertEqual((s["line27"], s["line28"], s["line29"]), (D("1000.00"), D("0.00"), D("0.00")))

    def test_refusals(self):
        for kw in (dict(part_year_or_nonresident=True), dict(use_low_income_table=True), dict(filing_status=4),
                   dict(filing_status=5), dict(filing_status=9), dict(dependent_filer=True),
                   dict(itemized_deductions="-1"), dict(reviewed=False)):
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
