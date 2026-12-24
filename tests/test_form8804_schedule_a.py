"""Schedule A (Form 8804) for 2025 (synthetic)."""
import unittest

from taxora.form8804_schedule_a import annualized, calculate
from taxora.individual_payroll import WorkpaperError, digest


def request(line1, payments, prior=None, line43=None, begins="2025-01-01", outside=False, rates=None):
    return {"tax_year": 2025, "tax_year_begins": begins, "books_outside_us_and_puerto_rico": outside,
            "line_1_form_8804_line_5f": line1, "prior_year": prior, "line_43_installments": line43,
            "payments": [{"date": d, "amount": a} for d, a in payments], "later_quarter_rates": rates or {},
            "source_id": "ws-8804sa", "reviewed": True}


def run(q):
    return calculate(q, digest(q))


class ScheduleATests(unittest.TestCase):
    def test_under_500_no_penalty(self):
        out = run(request("499.99", []))
        self.assertEqual(out["line_65_penalty"], "0.00")
        self.assertFalse(out["must_attach"])

    def test_one_late_payment_57_days(self):
        # As in the instructions' Example 3: an April 15 underpayment paid June 11 runs 57 days.
        out = run(request("40000.00", [("2025-06-11", "10000.00"), ("2025-06-16", "10000.00"),
                                       ("2025-09-15", "10000.00"), ("2025-12-15", "10000.00")]))
        a = out["columns"][0]
        self.assertEqual((a["4"], a["5"], a["6"], a["12"]), ("2025-04-15", "10000.00", "0.00", "10000.00"))
        b = out["columns"][1]
        # Column (b): 20,000 paid, 10,000 of it covers column (a)'s underpayment first.
        self.assertEqual((b["6"], b["9"], b["10"], b["12"], b["13"]),
                         ("20000.00", "10000.00", "10000.00", "0.00", "0.00"))
        seg = out["part_vii_segments"][0]
        self.assertEqual((seg["line_44"], seg["line_45"], seg["46"]), ("2025-06-11", 57, 57))
        # 10,000 x 57 / 365 x 7% = 109.315... -> 109.32
        self.assertEqual(seg["47"], "109.32")
        self.assertEqual(out["line_65_penalty"], "109.32")
        self.assertEqual(out["form_8804_line_8"], "109.32")

    def test_never_paid_runs_to_march_15_across_quarters(self):
        # The fourth installment (12/15/2025) is never paid: 16 days in 2025 Q4, 74 in 2026 Q1.
        out = run(request("40000.00", [("2025-04-15", "10000.00"), ("2025-06-16", "10000.00"),
                                       ("2025-09-15", "10000.00")]))
        seg = out["part_vii_segments"][0]
        self.assertEqual((seg["column"], seg["line_44"], seg["line_45"], seg["50"], seg["52"]),
                         ("d", "2026-03-15", 90, 16, 74))
        # 10,000 x 16/365 x 7% = 30.68; 10,000 x 74/365 x 7% = 141.92
        self.assertEqual((seg["51"], seg["53"], out["line_65_penalty"]), ("30.68", "141.92", "172.60"))
        # Books outside the U.S.: the period runs to June 15, 2026 and needs the published rate.
        q = request("40000.00", [("2025-04-15", "10000.00"), ("2025-06-16", "10000.00"),
                                 ("2025-09-15", "10000.00")], outside=True)
        with self.assertRaisesRegex(WorkpaperError, "2026-04-01"):
            run(q)
        q["later_quarter_rates"] = {"2026-04-01": "7"}
        seg = run(q)["part_vii_segments"][0]
        self.assertEqual((seg["line_44"], seg["54"]), ("2026-06-15", 76))

    def test_safe_harbor_and_overpayment_carry(self):
        prior = {"section_1446_tax_without_partner_level_reductions": "20000.00", "twelve_months": True,
                 "return_timely_filed": True, "ecti_at_least_half_of_current": True}
        out = run(request("40000.00", [("2025-04-15", "20000.00")], prior=prior))
        self.assertEqual(out["line_3"], "20000.00")
        cols = out["columns"]
        self.assertEqual([c["13"] for c in cols], ["15000.00", "10000.00", "5000.00", "0.00"])
        self.assertEqual(out["line_65_penalty"], "0.00")
        with self.assertRaises(WorkpaperError):
            run(request("40000.00", [], prior=dict(prior, twelve_months=False)))

    def test_weekend_due_date_and_two_payments_on_one_installment(self):
        # June 15, 2025 is a Sunday: paying Monday the 16th is on time.
        out = run(request("40000.00", [("2025-04-15", "10000.00"), ("2025-06-16", "10000.00"),
                                       ("2025-09-15", "5000.00"), ("2025-09-25", "2500.00"),
                                       ("2025-10-05", "2500.00"), ("2025-12-15", "10000.00")]))
        segs = out["part_vii_segments"]
        self.assertEqual([(s["column"], s["line_45"]) for s in segs], [("c", 10), ("c", 20)])
        self.assertTrue(any("separate Part VII" in r for r in out["review"]))
        # Each segment: 2,500 x days / 365 x 7% (the 10 days fall in Q3; 15 of the 20 in Q3, 5 in Q4).
        self.assertEqual((segs[0]["49"], segs[1]["48"], segs[1]["50"]), ("4.79", 15, 5))

    def test_annualized_line_43_and_fiscal_year(self):
        out = run(request("40000.00", [("2025-10-15", "1000.00"), ("2025-12-15", "2000.00"),
                                       ("2026-03-16", "3000.00"), ("2026-06-15", "34000.00")],
                          line43=["1000.00", "2000.00", "3000.00", "34000.00"], begins="2025-07-01"))
        self.assertTrue(out["must_attach"])
        self.assertEqual([c["4"] for c in out["columns"]], ["2025-10-15", "2025-12-15", "2026-03-15", "2026-06-15"])
        self.assertEqual(out["line_65_penalty"], "0.00")

    def test_part_v_and_vi_annualized(self):
        z = dict.fromkeys(("corporate", "non_corporate_other", "rate_28_gain", "unrecaptured_1250_gain",
                           "adjusted_net_capital_gain"), "0.00")

        def per(corp, other, sl="0.00"):
            return {"ecti": dict(z, corporate=corp, non_corporate_other=other),
                    "state_and_local_reductions": dict(z, corporate=sl), "form_8804c_reductions": z}

        q = {"tax_year": 2025, "annualization_option": "standard", "form_8842_filed": False,
             "line_1_form_8804_line_5f": "58000.00",
             "periods": [per("10000.00", "10000.00"), per("20000.00", "20000.00"), per("60000.00", "60000.00"),
                         per("90000.00", "90000.00")],
             "no_extraordinary_items_or_481a_adjustments": True, "source_id": "ws-8804sa-v", "reviewed": True}
        out = annualized(q, digest(q))
        cols = out["columns"]
        # Column (a): 10,000 x 4 = 40,000 each; 21% + 37% = 23,200; 25% applicable = 5,800.
        self.assertEqual((cols[0]["33a"], cols[0]["34f"], cols[0]["36"], cols[0]["43"]),
                         ("40000.00", "23200.00", "5800.00", "5800.00"))
        # Column (c): line 39 29,000 is capped by line 42 (14,500 + 5,800 carried) = 20,300.
        self.assertEqual((cols[2]["39"], cols[2]["41"], cols[2]["42"], cols[2]["43"]),
                         ("29000.00", "5800.00", "20300.00", "20300.00"))
        # Column (d) uses the printed 1.33333: 90,000 annualizes to 119,999.70.
        self.assertEqual(cols[3]["33a"], "119999.70")
        self.assertEqual(out["line_43"], ["5800.00", "17400.00", "20300.00", "14500.00"])
        sched = run(request("58000.00", [("2025-04-15", "5800.00"), ("2025-06-16", "17400.00"),
                                         ("2025-09-15", "20300.00"), ("2025-12-15", "14500.00")],
                            line43=out["line_43"]))
        self.assertEqual(sched["line_65_penalty"], "0.00")
        # A state and local reduction comes off the annualized amount.
        q2 = dict(q, periods=[per("10000.00", "0.00", sl="1000.00")] + q["periods"][1:])
        self.assertEqual(annualized(q2, digest(q2))["columns"][0]["33d"], "39000.00")
        for bad in (dict(q, annualization_option="option_1"),
                    dict(q, no_extraordinary_items_or_481a_adjustments=False),
                    dict(q, periods=q["periods"][:3]),
                    dict(q, periods=[per("0.00", "0.00", sl="1.00")] + q["periods"][1:])):
            with self.assertRaises(WorkpaperError):
                annualized(bad, digest(bad))

    def test_refusals(self):
        for q in (dict(request("1000.00", []), tax_year=2024), request("1000.00", [], begins="2024-12-01"),
                  request("1000.00", [], line43=["1.00"]), request("1000.00", [("2025-13-01", "1.00")])):
            with self.assertRaises(WorkpaperError):
                run(q)


if __name__ == "__main__":
    unittest.main()


class TaxYear2024Tests(unittest.TestCase):
    """2024 Schedule A (Form 8804): lines 47-51 x 366 x 8%, line 53 x 365 x 7% (f8804sa--2024.pdf)."""

    def q(self, payments, **kw):
        q = request("40000.00", payments, begins="2024-01-01", **kw)
        q["tax_year"] = 2024
        return q

    def test_late_first_installment(self):
        # Due 4/15/2024, paid 6/11/2024: 57 days, 10,000 x 57/366 x 8% = 124.59. June 15 and
        # September 15 and December 15, 2024 fall on weekends, so the next business day is on time.
        out = run(self.q([("2024-06-11", "10000.00"), ("2024-06-17", "10000.00"),
                          ("2024-09-16", "10000.00"), ("2024-12-16", "10000.00")]))
        self.assertEqual(out["tax_year"], 2024)
        self.assertIn("2024 Schedule A", out["source"])
        seg = out["part_vii_segments"][0]
        self.assertEqual((seg["line_44"], seg["line_45"], seg["46"], seg["47"]), ("2024-06-11", 57, 57, "124.59"))
        self.assertEqual(out["line_65_penalty"], "124.59")

    def test_unpaid_fourth_installment_crosses_into_2025(self):
        # 12/16-12/31/2024 16 days: 10,000 x 16/366 x 8% = 34.97; 1/1-3/15/2025 74 days x 365 x 7% = 141.92.
        out = run(self.q([("2024-04-15", "10000.00"), ("2024-06-17", "10000.00"), ("2024-09-16", "10000.00")]))
        seg = out["part_vii_segments"][0]
        self.assertEqual((seg["column"], seg["line_44"], seg["50"], seg["51"], seg["52"], seg["53"]),
                         ("d", "2025-03-15", 16, "34.97", 74, "141.92"))
        self.assertEqual(out["line_65_penalty"], "176.89")

    def test_year_checks(self):
        q = self.q([])
        q["tax_year_begins"] = "2025-01-01"
        with self.assertRaisesRegex(WorkpaperError, "beginning in 2024"):
            run(q)
        q = self.q([])
        q["tax_year"] = 2023
        with self.assertRaisesRegex(WorkpaperError, "2024 and 2025"):
            run(q)

