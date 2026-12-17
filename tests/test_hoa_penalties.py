"""Form 1120-H penalties: 2025 instructions and a synthetic Rev. Rul. 2026-5 interest fixture."""
import datetime
from decimal import Decimal, ROUND_HALF_UP
import unittest

from taxora.hoa_penalties import estimate, interest_on_assessed_late_payment_penalty
from taxora.individual_payroll import WorkpaperError

D = datetime.date


def run(**kw):
    x = {"tax_year": 2025, "original_due": D(2026, 4, 15), "filing_due": D(2026, 4, 15),
         "filed_on": D(2026, 6, 20), "tax": "10000.00", "payments": [], "as_of": D(2026, 6, 20)}
    x.update(kw)
    return estimate(**x)


class HoaPenalties(unittest.TestCase):
    def test_assessed_late_payment_penalty_interest_starts_only_after_notice_deadline(self):
        kw = {"tax_year": 2025, "penalty": "1000.00", "notice_date": D(2026, 4, 15),
              "payment_due_date": D(2026, 5, 6), "payments": [], "as_of": D(2026, 5, 6),
              "interest_rates": [{"quarter_start": "2026-04-01", "annual_percent": "6",
                                  "ruling": "Rev. Rul. 2026-5"}],
              "source_id": "irs-notice-2026-05", "reviewed": True}
        before_deadline = interest_on_assessed_late_payment_penalty(**kw)
        self.assertEqual(before_deadline["interest"], "0.00")
        self.assertIn("deadline has not passed", before_deadline["status"])
        kw["as_of"] = D(2026, 5, 7)
        after_deadline = interest_on_assessed_late_payment_penalty(**kw)
        expected = (Decimal("1000") * ((Decimal(1) + Decimal("0.06") / 365) ** 22 - 1))\
            .quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        self.assertEqual(after_deadline["interest"], str(expected))
        self.assertEqual(after_deadline["status"],
                         "calculated from reviewed notice, allocations, and quarterly rates")

    def test_assessed_penalty_paid_within_notice_period_has_no_interest(self):
        result = interest_on_assessed_late_payment_penalty(
            tax_year=2025, penalty="1000.00", notice_date=D(2026, 4, 15),
            payment_due_date=D(2026, 5, 6),
            payments=[{"date": D(2026, 5, 6), "amount": "1000.00", "source_id": "payment-1"}],
            as_of=D(2026, 5, 10), interest_rates=[], source_id="irs-notice", reviewed=True)
        self.assertEqual(result["interest"], "0.00")
        self.assertIn("paid by notice deadline", result["status"])

    def test_penalty_specific_payment_allocation_reduces_interest_balance(self):
        rates = [{"quarter_start": "2026-04-01", "annual_percent": "6", "ruling": "Rev. Rul. 2026-5"}]
        result = interest_on_assessed_late_payment_penalty(
            tax_year=2025, penalty="1000.00", notice_date=D(2026, 4, 15),
            payment_due_date=D(2026, 5, 6),
            payments=[{"date": D(2026, 5, 10), "amount": "400.00", "source_id": "payment-alloc-1"}],
            as_of=D(2026, 5, 15), interest_rates=rates, source_id="irs-notice", reviewed=True)
        without_payment = interest_on_assessed_late_payment_penalty(
            tax_year=2025, penalty="1000.00", notice_date=D(2026, 4, 15),
            payment_due_date=D(2026, 5, 6), payments=[], as_of=D(2026, 5, 15),
            interest_rates=rates, source_id="irs-notice", reviewed=True)
        self.assertGreater(Decimal(result["interest"]), Decimal("0"))
        self.assertLess(Decimal(result["interest"]), Decimal(without_payment["interest"]))

    def test_assessed_penalty_interest_refuses_unreviewed_or_excess_allocations(self):
        kw = {"tax_year": 2025, "penalty": "1000.00", "notice_date": D(2026, 4, 15),
              "payment_due_date": D(2026, 5, 6), "payments": [], "as_of": D(2026, 5, 10),
              "interest_rates": [], "source_id": "irs-notice", "reviewed": True}
        kw["reviewed"] = False
        with self.assertRaises(WorkpaperError):
            interest_on_assessed_late_payment_penalty(**kw)
        kw["reviewed"] = True
        kw["payments"] = [{"date": D(2026, 5, 7), "amount": "1001.00", "source_id": "payment-1"}]
        with self.assertRaisesRegex(WorkpaperError, "exceed"):
            interest_on_assessed_late_payment_penalty(**kw)

    def test_penalty_estimate_includes_optional_assessed_penalty_interest(self):
        interest = {"penalty": "1000.00", "notice_date": D(2026, 4, 15),
                    "payment_due_date": D(2026, 5, 6), "payments": [],
                    "interest_rates": [{"quarter_start": "2026-04-01", "annual_percent": "6",
                                        "ruling": "Rev. Rul. 2026-5"}],
                    "source_id": "irs-notice", "reviewed": True}
        result = run(as_of=D(2026, 5, 15), assessed_penalty_interest=interest)
        self.assertGreater(Decimal(result["assessed_late_payment_penalty_interest"]["interest"]), 0)
        self.assertIn("6601", result["assessed_late_payment_penalty_interest"]["sources"][0])

    def test_daily_compounded_interest_uses_reviewed_quarterly_rate(self):
        rates = [{"quarter_start": "2026-04-01", "annual_percent": "6",
                  "ruling": "Rev. Rul. 2026-5"}]
        r = run(as_of=D(2026, 6, 15), filed_on=D(2026, 6, 15), interest_rates=rates)
        expected = (Decimal("10000") * ((Decimal(1) + Decimal("0.06") / 365) ** 61 - 1))\
            .quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        self.assertEqual(r["interest"], str(expected))
        self.assertEqual(r["interest_status"], "calculated from reviewed quarterly rates")
        self.assertEqual(r["interest_segments"][0]["annual_percent"], "6")

    def test_interest_is_not_reported_as_zero_when_rates_are_missing(self):
        r = run()
        self.assertIsNone(r["interest"])
        self.assertIn("rates are required", r["interest_status"])

    def test_on_time_payment_and_filing_have_no_penalty(self):
        r = run(filed_on=D(2026, 4, 15), as_of=D(2026, 4, 15),
                payments=[{"date": D(2026, 4, 15), "amount": "10000.00"}])
        self.assertEqual(r["unpaid_tax_at_due_date"], "0.00")
        self.assertEqual((r["months_late_filing"], r["late_filing_penalty"]), (0, "0.00"))
        self.assertEqual((r["late_payment_months"], r["late_payment_penalty"]), (0, "0.00"))

    def test_payment_after_due_date_does_not_reduce_filing_penalty_base(self):
        r = run(payments=[{"date": D(2026, 4, 16), "amount": "10000.00"}],
                filed_on=D(2026, 5, 15), as_of=D(2026, 5, 15))
        self.assertEqual(r["unpaid_tax_at_due_date"], "10000.00")
        self.assertEqual(r["late_filing_penalty"], "450.00")
        self.assertEqual(r["late_payment_penalty"], "50.00")

    def test_zero_tax_and_excess_payment(self):
        for tax, amount in (("0.00", "0.00"), ("400.00", "500.00")):
            with self.subTest(tax=tax, amount=amount):
                r = run(tax=tax, payments=[{"date": D(2026, 4, 15), "amount": amount}])
                self.assertEqual(r["unpaid_tax_at_due_date"], "0.00")
                self.assertEqual((r["late_filing_penalty"], r["late_payment_penalty"]),
                                 ("0.00", "0.00"))

    def test_no_extension_filed_three_months_late_unpaid(self):
        r = run()
        # 3 months late: 5% of 10,000 = 500 a month less 50 of late payment each month = 1,350
        self.assertEqual((r["months_late_filing"], r["late_filing_penalty"]), (3, "1350.00"))
        self.assertEqual((r["late_payment_months"], r["late_payment_penalty"]), (3, "150.00"))

    def test_extension_and_partial_payment(self):
        r = run(filing_due=D(2026, 10, 15), filed_on=D(2026, 10, 1),
                payments=[{"date": D(2026, 4, 15), "amount": "6000.00"},
                          {"date": D(2026, 6, 1), "amount": "4000.00"}], as_of=D(2026, 10, 1))
        self.assertEqual(r["late_filing_penalty"], "0.00")
        self.assertEqual(r["late_payment_penalty"], "40.00")  # 0.5% of 4,000 for April 15 to June 1: 2 months

    def test_minimum_and_cap(self):
        r = run(tax="400.00", filed_on=D(2026, 6, 10), as_of=D(2026, 6, 10))
        self.assertEqual(r["late_filing_penalty"], "36.00")  # 56 days, 2 months: 20 - 2 = 18 each
        self.assertFalse(r["minimum_applied"])
        r = run(tax="400.00", filed_on=D(2026, 6, 20))
        self.assertEqual(r["late_filing_penalty"], "400.00")  # over 60 days: smaller of $525 or the tax
        self.assertTrue(r["minimum_applied"])
        r = run(filed_on=D(2031, 1, 1), as_of=D(2031, 1, 1))
        self.assertEqual(r["late_payment_penalty"], "2500.00")  # 25% cap
        self.assertEqual(r["months_late_filing"], 5)
        self.assertEqual(r["late_filing_penalty"], "2250.00")  # 5 months x (500 - 50)

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            run(tax_year=2024)
        with self.assertRaises(WorkpaperError):
            run(filing_due=D(2026, 3, 1))
        with self.assertRaises(WorkpaperError):
            run(payments=[{"date": "2026-04-15", "amount": "1.00"}])


if __name__ == "__main__":
    unittest.main()
