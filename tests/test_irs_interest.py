"""Daily compounded underpayment interest (synthetic amounts; factor checks from Rev. Rul. 2025-07)."""
import unittest
from decimal import Decimal, ROUND_HALF_UP

from taxora.individual_payroll import WorkpaperError, digest
from taxora.irs_interest import compute, factor


def amt(date, kind, amount):
    return {"date": date, "kind": kind, "amount": amount, "source_id": "src-" + date + kind}


def rate(q, p):
    return {"quarter_start": q, "annual_percent": p, "ruling": "Rev. Rul. test"}


def request(**kw):
    q = {"start_date": "2025-04-15", "end_date": "2025-06-30", "amounts": [amt("2025-04-15", "amount_due", "1000.00")],
         "rates": [rate("2025-04-01", "7")], "source_id": "ws-int", "reviewed": True}
    q.update(kw)
    return q


def run(q):
    return compute(q, digest(q))


def cents(x):
    return str(Decimal(x).quantize(Decimal("0.01"), ROUND_HALF_UP))


class IrsInterestTests(unittest.TestCase):
    def test_factor_matches_the_published_half_percent_table(self):
        q9 = Decimal("0.000000001")
        self.assertEqual(factor("0.5", 1, 365).quantize(q9, ROUND_HALF_UP), Decimal("0.000013699"))
        self.assertEqual(factor("0.5", 2, 365).quantize(q9, ROUND_HALF_UP), Decimal("0.000027397"))

    def test_one_quarter(self):
        out = run(request())
        expected = Decimal(1000) * ((1 + Decimal("0.07") / 365) ** 76 - 1)
        self.assertEqual(out["interest"], cents(expected))
        self.assertEqual(out["interest"], "14.68")
        self.assertEqual(out["balance_with_interest"], "1014.68")
        self.assertEqual(out["segments"][0]["days"], 76)

    def test_across_a_quarter_and_into_a_leap_year(self):
        out = run(request(start_date="2023-12-15", end_date="2024-04-10",
                          amounts=[amt("2023-12-15", "amount_due", "10000.00")],
                          rates=[rate("2023-10-01", "8"), rate("2024-01-01", "8"), rate("2024-04-01", "7")]))
        b = Decimal(10000) * (1 + Decimal("0.08") / 365) ** 16
        b *= (1 + Decimal("0.08") / 366) ** 91
        b *= (1 + Decimal("0.07") / 366) ** 10
        self.assertEqual(out["balance_with_interest"], cents(b))
        self.assertEqual([s["days"] for s in out["segments"]], [16, 91, 10])
        self.assertEqual([s["year_days"] for s in out["segments"]], [365, 366, 366])

    def test_payment_reduces_the_balance_that_compounds(self):
        out = run(request(amounts=[amt("2025-04-15", "amount_due", "1000.00"), amt("2025-05-15", "payment", "600.00")]))
        b = Decimal(1000) * (1 + Decimal("0.07") / 365) ** 30 - 600
        b *= (1 + Decimal("0.07") / 365) ** 46
        self.assertEqual(out["balance_with_interest"], cents(b))
        self.assertEqual(cents(Decimal(out["balance_with_interest"]) - Decimal(out["interest"])), "400.00")

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "No reviewed underpayment rate"):
            run(request(end_date="2025-07-10"))
        with self.assertRaisesRegex(WorkpaperError, "more than the balance"):
            run(request(amounts=[amt("2025-04-15", "amount_due", "1000.00"), amt("2025-05-15", "payment", "2000.00")]))
        with self.assertRaises(WorkpaperError):
            run(request(rates=[rate("2025-04-02", "7")]))
        with self.assertRaises(WorkpaperError):
            run(request(amounts=[amt("2025-05-01", "amount_due", "1000.00")]))
        out = run(request(rates=[rate("2025-04-01", "7"), rate("2025-01-01", "7")]))
        self.assertTrue(any("outside the period" in n for n in out["review_notes"]))


if __name__ == "__main__":
    unittest.main()
