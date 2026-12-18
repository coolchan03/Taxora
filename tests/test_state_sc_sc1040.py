import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora.state_sc_sc1040 import compute_sc1040, tax_on_income

TABLE = Path(__file__).resolve().parent.parent / "data" / "sc-2025-tax-table.json"


def run(**kw):
    base = dict(filing_status="single", federal_taxable_income="50000", reviewed=True)
    base.update(kw)
    return compute_sc1040(**base)


class Sc1040Tests(unittest.TestCase):
    def test_every_printed_table_row(self):
        rows = json.loads(TABLE.read_text())
        self.assertEqual(len(rows), 1070)
        for low, high, tax in rows:
            self.assertEqual(tax_on_income(low), D(tax), f"low {low}")
            self.assertEqual(tax_on_income(high - 1), D(tax), f"top of row {low}")

    def test_hand_checked_rows(self):
        self.assertEqual(tax_on_income(6000), D(74))        # printed 6,000-6,050 = $74
        self.assertEqual(tax_on_income(17000), D(405))
        self.assertEqual(tax_on_income(84100), D(4407))
        self.assertEqual(tax_on_income(3000), D(0))

    def test_schedule_at_100000_and_example(self):
        self.assertEqual(tax_on_income(101000), D(5418))    # booklet example
        self.assertEqual(tax_on_income(100000), D(5358))

    def test_return_flow(self):
        r = run(additions="2000", subtractions="5000")
        self.assertEqual(r["line5"], D("47000.00"))
        self.assertEqual(r["line6"], tax_on_income(47000))
        self.assertEqual(r["line15"], r["line10"])

    def test_negative_income_floors_at_zero(self):
        r = run(federal_taxable_income="1000", subtractions="5000")
        self.assertEqual((r["line5"], r["line6"], r["line15"]), (D(0), D(0), D(0)))

    def test_credits(self):
        r = run(filing_status="mfj", child_care_expense="2000", qualifying_children=1, lower_earner_qualified_income="60000")
        self.assertEqual(r["line11"], D("140.00"))          # 2,000 x 7%
        self.assertEqual(r["line12"], D("350.00"))          # 50,000 x .007 = 350
        self.assertEqual(run(filing_status="mfj", child_care_expense="9000", qualifying_children=1)["line11"], D("210.00"))
        self.assertEqual(run(filing_status="mfj", child_care_expense="9000", qualifying_children=2)["line11"], D("420.00"))
        self.assertEqual(run(filing_status="mfj", lower_earner_qualified_income="10000")["line12"], D("70.00"))

    def test_refusals(self):
        for kw in (dict(part_year_or_nonresident=True), dict(filing_status="x"), dict(federal_taxable_income="-1"),
                   dict(filing_status="mfs", child_care_expense="100"), dict(lower_earner_qualified_income="1000"),
                   dict(subtractions="-1"), dict(reviewed=False)):
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
