"""Form 8752 (Rev. December 2025) required payment (synthetic, hand-checked; i8752 Dec. 2025)."""
import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora import form8752
from taxora.diagnostics import DiagnosticError
from taxora.form8752 import compute, deferral_months


def q(**over):
    base = {"entity": "s_corporation", "first_tax_year": False, "terminating_event": False,
            "base_year_net_income": "120000", "base_year_months": 12, "applicable_payments_base_year": "60000",
            "deferral_months": 3, "applicable_payments_deferral_base_year": "10000",
            "applicable_payments_deferral_election_year": "0", "prior_year_payment_over_500": False,
            "prior_required_payments": "5000", "prior_refunds": "0"}
    base.update(over)
    return base


class RequiredPayment(unittest.TestCase):
    def test_twelve_month_base_year(self):
        # Line 3 = 3/12 = 25.0%; line 4 = 30,000; line 5 = 15,000; line 7 = 15,000 - 10,000 = 5,000;
        # line 8 = 35,000; line 9a = 13,300; line 11 = 13,300 - 5,000 = 8,300.
        l = compute(q())["lines"]
        self.assertEqual((l["3"], l["4"], l["5"], l["7"], l["8"], l["9a"], l["9b"], l["11"]),
                         (D("25.0"), D("30000.00"), D("15000.00"), D("5000.00"), D("35000.00"), D("13300.00"),
                          D("13300.00"), D("8300.00")))

    def test_short_base_year_and_refund(self):
        # 6-month base year: (50,000 + 10,000) x 2.000 = 120,000; 2 months = 16.7%; line 4 = 20,040.00;
        # line 7 = 4,000 paid in the election year's deferral period; line 8 = 16,040; line 9a = 6,095.20;
        # prior payments 8,000 give a refund of 1,904.80.
        l = compute(q(base_year_net_income="50000", base_year_months=6, applicable_payments_base_year="10000",
                      deferral_months=2, applicable_payments_deferral_election_year="4000",
                      prior_required_payments="8000"))["lines"]
        self.assertEqual((l["1"], l["3"], l["4"], l["8"], l["9a"], l["11"], l["12a"]),
                         (D("120000.00"), D("16.7"), D("20040.00"), D("16040.00"), D("6095.20"), D("0.00"),
                          D("1904.80")))
        self.assertIsNone(l["5"])

    def test_small_amount_and_items_b_c(self):
        l = compute(q(base_year_net_income="1000", applicable_payments_base_year="0",
                      applicable_payments_deferral_base_year="0", prior_required_payments="0"))["lines"]
        self.assertEqual((l["9a"], l["9b"]), (D("95.00"), D("0.00")))          # $500 or less
        self.assertEqual(compute(q(first_tax_year=True))["lines"], {"11": D("0.00")})
        c = compute(q(terminating_event=True))["lines"]
        self.assertEqual((c["9b"], c["12a"]), (D("0.00"), D("5000.00")))

    def test_deferral_period_and_refusals(self):
        self.assertEqual((deferral_months(11), deferral_months(10), deferral_months(9)), (2, 3, 4))
        with self.assertRaises(DiagnosticError):
            compute(q(deferral_months=4))
        with self.assertRaises(DiagnosticError):
            compute(q(first_tax_year=True, terminating_event=True))

    def test_form8716_deadline(self):
        from taxora.form8752 import form8716_deadline
        # October 1, 2025 year: March 15, 2026 is before the return's December 15, 2026 due date.
        self.assertEqual(form8716_deadline(tax_year_begins="2025-10-01", tax_year_ends="2026-09-30"),
                         {"due": "2026-03-15", "automatic_extension_to": "2027-03-15"})
        # A short first year: the return's due date (15th day of the 3rd month after Dec 31) comes first.
        self.assertEqual(form8716_deadline(tax_year_begins="2025-11-15", tax_year_ends="2025-12-31")["due"],
                         "2026-03-15")

    def test_pins(self):
        data = Path(__file__).resolve().parents[1] / "data" / "irs-niche-2025-pdf-sha256.json"
        pins = {i["file"]: i["sha256"] for i in json.loads(data.read_text())["files"]}
        for name, digest in form8752.SOURCES.items():
            self.assertEqual(pins[name], digest)


if __name__ == "__main__":
    unittest.main()
