import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora.state_wv_it140 import compute_it140, rate_schedule_tax, tax_table_tax

TABLE = Path(__file__).resolve().parent.parent / "data" / "wv-2025-tax-table.json"


def run(**kw):
    base = dict(filing_status=1, federal_agi="52000", total_exemptions=1, reviewed=True)
    base.update(kw)
    return compute_it140(**base)


class Wv140Tests(unittest.TestCase):
    def test_every_table_row_matches_schedule_i_at_midpoint(self):
        rows = json.loads(TABLE.read_text())
        self.assertEqual(len(rows), 1702)
        self.assertEqual((rows[0][0], rows[-1][1]), (25, 100000))
        for a, b, t in rows:
            self.assertEqual(tax_table_tax(a), D(t), a)
            self.assertEqual(tax_table_tax(b - 1), D(t), b - 1)
            self.assertEqual(rate_schedule_tax(D(a + b) / 2), D(t), f"midpoint {a}")

    def test_booklet_examples(self):
        self.assertEqual(rate_schedule_tax("117635"), D(4832))               # 4,831.51 rounds to 4,832
        self.assertEqual(rate_schedule_tax("118460", mfs=True), D(5291))     # 5,290.52 rounds to 5,291

    def test_bracket_boundaries(self):
        self.assertEqual(rate_schedule_tax("10000"), D(222))
        self.assertEqual(rate_schedule_tax("25000"), D(666))
        self.assertEqual(rate_schedule_tax("60000"), D("2054"))              # 2,053.50 rounds half up
        self.assertEqual(rate_schedule_tax("5000", mfs=True), D(111))

    def test_return_flow_uses_table_below_100000(self):
        r = run()
        self.assertEqual(r["line6"], D("2000.00"))
        self.assertEqual(r["line7"], D("50000.00"))
        self.assertEqual(r["line8"], tax_table_tax(50000))
        self.assertEqual(r["line10"], r["line8"])

    def test_zero_exemptions_uses_500_and_schedule_at_100000(self):
        r = run(total_exemptions=0, federal_agi="100500", additions="1000", subtractions="500", low_income_exclusion="0")
        self.assertEqual(r["line6"], D("500.00"))
        self.assertEqual(r["line7"], D("100500.00"))
        self.assertEqual(r["line8"], rate_schedule_tax("100500"))

    def test_married_filing_separately_uses_schedule_ii(self):
        r = run(filing_status=4, federal_agi="22000")
        self.assertEqual(r["line7"], D("20000.00"))
        self.assertEqual(r["line8"], D("583.00"))                            # 582.75 rounds to 583

    def test_payments_overpayment_donations_and_next_year_credit(self):
        # MFS $22,000 AGI: line 7 $20,000, line 8/10 $583; withholding $700 + estimated $100 = $800.
        r = run(filing_status=4, federal_agi="22000", withholding="700", estimated_payments="100",
                donations="17", credit_next_year="100")
        self.assertEqual((r["line10"], r["line14"], r["line23"], r["line24"], r["line25"]),
                         (D("583.00"), D("583.00"), D("800.00"), D("0.00"), D("217.00")))
        self.assertEqual((r["line26"], r["line27"], r["line28"]), (D("17.00"), D("100.00"), D("100.00")))

    def test_balance_due_adds_penalty_and_use_tax(self):
        base = run()
        r = run(penalty_it210="25", use_tax="10", withholding="100")
        self.assertEqual((r["line14"], r["line23"], r["line24"], r["line25"], r["line28"]),
                         (base["line10"] + D("35"), D("100.00"), base["line10"] - D("65"), D("0.00"), D("0.00")))

    def test_amended_return_entries(self):
        base = run()
        r = run(prior_overpayment="50", paid_original="25", amended_return=True)
        self.assertEqual((r["line14"], r["line23"], r["line24"]),
                         (base["line10"] + D("50"), D("25.00"), base["line10"] + D("25")))

    def test_refusals(self):
        for kw in (dict(part_year_or_nonresident=True), dict(filing_status=6), dict(credits="999999"),
                   dict(prior_overpayment="50"), dict(paid_original="50"), dict(amended_return=True, donations="999999"),
                   dict(withholding="-1"), dict(use_tax="-1"),
                   dict(federal_agi="2010"), dict(additions="-1"), dict(total_exemptions=-1), dict(reviewed=False)):
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
