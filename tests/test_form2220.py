"""Form 2220 (2025) underpayment of estimated tax by corporations (taxora/form2220.py).

Sources: f2220--2025.pdf (SHA-256 8ad67abb...d291aa) Parts I-IV and Schedule A; i2220--2025.pdf
(SHA-256 b14d5662...10c54d6) lines 1-38, the large corporation amounts for line 10, the Part IV
payment-order example and the Schedule A annualization tables; Rev. Rul. 2026-5 (6% from April 1,
2026). Every expected figure below was worked by hand from the printed lines.
"""
import copy
import unittest
from decimal import Decimal as D

from taxora.form2220 import Form2220Error, compute


def base(**kw):
    q = {"tax_year_begins": "2025-01-01", "tax_year_ends": "2025-12-31", "line_1_total_tax": "40000",
         "camt": "0", "section_338_tax": "0", "line_2a": "0", "line_2b": "0", "line_2c": "0",
         "prior_year": None, "large_corporation": False,
         "payments": [{"date": "2025-04-15", "amount": "10000"}, {"date": "2025-06-16", "amount": "10000"},
                      {"date": "2025-09-15", "amount": "5000"}, {"date": "2025-12-15", "amount": "10000"}]}
    q.update(kw)
    return q


class PartsIIIIVTests(unittest.TestCase):
    def test_regular_method_late_and_unpaid_installments(self):
        r = compute(base())
        self.assertEqual(r["5"], D("40000.00"))
        self.assertEqual(r["10"], [D("10000.00")] * 4)
        # June 15, 2025 is a Sunday: the June 16 payment is on time for column (b).
        self.assertEqual(r["11"], [D("10000.00"), D("10000.00"), D("5000.00"), D("10000.00")])
        self.assertEqual(r["17"], [D("0.00"), D("0.00"), D("5000.00"), D("5000.00")])
        self.assertEqual(r["14"][3], D("5000.00"))  # line 16 + 17 of column (c)
        self.assertEqual(r["15"][3], D("5000.00"))
        c = r["part4"][2]["computations"]
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0]["line_19"], "2025-12-15")
        self.assertEqual(c[0]["line_20"], 91)
        # 9/16-9/30: 5,000 x 15/365 x 7% = 14.38; 10/1-12/15: 5,000 x 76/365 x 7% = 72.88.
        self.assertEqual([(p["days"], p["penalty"]) for p in c[0]["periods"]],
                         [(15, D("14.38")), (76, D("72.88"))])
        d = r["part4"][3]["computations"][0]
        self.assertEqual(d["line_19"], "2026-04-15")
        # 12/16-12/31 16 days 15.34; 2026 Q1 90 days 86.30; 4/1-4/15 15 days at 6% 12.33.
        self.assertEqual([(p["days"], p["rate"], p["penalty"]) for p in d["periods"]],
                         [(16, D("0.07"), D("15.34")), (90, D("0.07"), D("86.30")), (15, D("0.06"), D("12.33"))])
        self.assertEqual(r["part4"][2]["37"], D("87.26"))
        self.assertEqual(r["part4"][3]["37"], D("113.97"))
        self.assertEqual(r["38"], D("201.23"))
        self.assertFalse(r["attach"])

    def test_instructions_example_payment_applies_to_earlier_installment(self):
        # i2220 2025 Part IV: $1,000 April underpayment, $2,500 paid June 10: 56 days on $1,000.
        q = base(line_1_total_tax="10000",
                 payments=[{"date": "2025-04-15", "amount": "1500"}, {"date": "2025-06-10", "amount": "2500"},
                           {"date": "2025-09-15", "amount": "2500"}, {"date": "2025-12-15", "amount": "2500"}])
        r = compute(q)
        a = r["part4"][0]["computations"]
        self.assertEqual(a[0]["line_19"], "2025-06-10")
        self.assertEqual(a[0]["periods"][0]["days"], 56)
        self.assertEqual(a[0]["periods"][0]["penalty"], D("10.74"))  # 1,000 x 56/365 x 7% = 10.739...
        # The $1,500 left of the June payment leaves column (b) $1,000 short, and so on down the line.
        self.assertEqual(r["17"], [D("1000.00"), D("1000.00"), D("1000.00"), D("1000.00")])
        self.assertEqual(r["part4"][1]["computations"][0]["line_19"], "2025-09-15")

    def test_under_500_no_penalty(self):
        r = compute(base(line_1_total_tax="900", line_2c="401"))
        self.assertEqual(r["3"], D("499.00"))
        self.assertFalse(r["required"])
        self.assertEqual(r["penalty"], D("0.00"))

    def test_camt_and_section_338_tax_left_out_of_line_1(self):
        r = compute(base(line_1_total_tax="50000", camt="6000", section_338_tax="4000"))
        self.assertEqual(r["1"], D("40000.00"))

    def test_prior_year_safe_harbor(self):
        r = compute(base(prior_year={"tax": "20000", "full_12_months": True}))
        self.assertEqual(r["4"], D("20000.00"))
        self.assertEqual(r["10"], [D("5000.00")] * 4)
        self.assertEqual(r["38"], D("0.00"))
        # A 2024 return for less than 12 months, or with no tax, skips line 4.
        self.assertIsNone(compute(base(prior_year={"tax": "20000", "full_12_months": False}))["4"])
        self.assertIsNone(compute(base(prior_year={"tax": "0", "full_12_months": True}))["4"])

    def test_large_corporation_first_installment_only(self):
        q = base(line_1_total_tax="400000", prior_year={"tax": "100000", "full_12_months": True},
                 large_corporation=True, payments=[])
        r = compute(q)
        self.assertTrue(r["8"])
        self.assertTrue(r["attach"])
        # i2220 line 10 item 2: (400,000 + 300,000) x 25% = 175,000 in column (b).
        self.assertEqual(r["10"], [D("25000.00"), D("175000.00"), D("100000.00"), D("100000.00")])
        self.assertEqual(sum(r["10"]), D("400000.00"))
        small = compute(dict(q, line_1_total_tax="80000"))
        self.assertEqual(small["10"], [D("20000.00")] * 4)  # item 1: line 3 smaller, 25% of line 3

    def test_fiscal_june_year_end_uses_third_month(self):
        q = base(tax_year_begins="2025-07-01", tax_year_ends="2026-06-30", payments=[])
        r = compute(q)
        self.assertEqual(r["9"], ["2025-10-15", "2025-12-15", "2026-03-15", "2026-06-15"])
        last = r["part4"][3]["computations"][0]
        self.assertEqual(last["line_19"], "2026-09-15")

    def test_disaster_relief_postponed_due_dates(self):
        # Columns (a)-(c) postponed to Oct 15, 2025: all 25,000 paid by then covers (a) and (b) and half of
        # (c); the Dec 15 payment covers the rest of (c) 61 days late: 5,000 x 61/365 x 7% = 58.49. Column (d)
        # is as in the calendar case, 113.97. Total 172.46.
        r = compute(base(postponed_due_dates=["2025-10-15", "2025-10-15", "2025-10-15", None]))
        self.assertEqual(r["9"], ["2025-10-15", "2025-10-15", "2025-10-15", "2025-12-15"])
        self.assertEqual(r["11"], [D("25000.00"), D("0.00"), D("0.00"), D("10000.00")])
        self.assertEqual([c["37"] for c in r["part4"]], [D("0.00"), D("0.00"), D("58.49"), D("113.97")])
        self.assertEqual(r["38"], D("172.46"))
        for post in (["2025-04-01", None, None, None], [None, "2025-10-15", "2025-09-15", None],
                     [None, None, None, "2026-05-01"], [None, None]):
            with self.subTest(post=post), self.assertRaises(Form2220Error):
                compute(base(postponed_due_dates=post))

    def test_52_53_week_years(self):
        # Regs. 1.441-2(c)(1): Sunday Dec 29, 2024 to Saturday Dec 27, 2025 (364 days) is deemed Jan 1 -
        # Dec 31, 2025, so the due dates and the penalty match the calendar-year case (201.23).
        r = compute(base(tax_year_begins="2024-12-29", tax_year_ends="2025-12-27", week_52_53=True))
        self.assertEqual(r["38"], D("201.23"))
        self.assertEqual(r["9"], compute(base())["9"])
        # Sunday Sep 28, 2025 to Saturday Oct 3, 2026 (371 days): deemed Oct 1, 2025 - Sep 30, 2026.
        r = compute(base(tax_year_begins="2025-09-28", tax_year_ends="2026-10-03", week_52_53=True, payments=[]))
        self.assertEqual(r["9"], ["2026-01-15", "2026-03-15", "2026-06-15", "2026-09-15"])
        self.assertEqual(r["part4"][3]["computations"][0]["line_19"], "2027-01-15")
        for kw in ({"tax_year_begins": "2024-09-29", "tax_year_ends": "2025-09-27"},  # deemed to begin in 2024
                   {"tax_year_begins": "2025-01-01", "tax_year_ends": "2025-12-20"}):  # 354 days
            with self.subTest(kw=kw), self.assertRaises(Form2220Error):
                compute(base(week_52_53=True, payments=[], **kw))

    def test_refusals(self):
        for bad in (base(tax_year_begins="2024-01-01", tax_year_ends="2024-12-31"),
                    base(tax_year_ends="2025-06-30"),
                    base(camt="50000"),
                    base(payments=[{"date": "2025-04-15"}]),
                    base(large_corporation="yes")):
            with self.assertRaises(Form2220Error):
                compute(bad)


class ScheduleATests(unittest.TestCase):
    def annual(self):
        return {"option": "standard", "line_21": ["30000", "30000", "90000", "150000"],
                "line_23b": ["0"] * 4, "line_25": ["0"] * 4, "line_26": ["0"] * 4, "line_28": ["0"] * 4}

    def seasonal(self):
        return {"base_period_70_percent_met": True, "evidence": "2022-2024 monthly taxable income workpaper",
                "line_1a": ["10000", "20000", "50000", "90000"], "line_1b": ["10000", "20000", "50000", "90000"],
                "line_1c": ["10000", "20000", "50000", "90000"], "line_2": ["12000", "22000", "55000", "99000"],
                "line_3a": ["15000", "30000", "60000", "100000"], "line_3b": ["15000", "30000", "60000", "100000"],
                "line_3c": ["15000", "30000", "60000", "100000"], "line_9b": ["0"] * 4,
                "line_15": ["0"] * 4, "line_16": ["0"] * 4, "line_18": ["0"] * 4}

    def test_annualized_income_installments(self):
        r = compute(base(line_1_total_tax="50000", payments=[], annualized=self.annual()))
        p2 = r["schedule_a"]["part2"]
        self.assertEqual(p2["23a"], [D("120000.00"), D("120000.00"), D("180000.00"), D("199999.50")])
        self.assertEqual(p2["24"], [D("25200.00"), D("25200.00"), D("37800.00"), D("41999.90")])
        self.assertEqual(p2["31"], [D("6300.00"), D("12600.00"), D("28350.00"), D("41999.90")])
        p3 = r["schedule_a"]["part3"]
        self.assertEqual(p3["36"], [D("0.00"), D("6200.00"), D("12400.00"), D("9150.00")])
        self.assertEqual(p3["38"], [D("6300.00"), D("6300.00"), D("15750.00"), D("13649.90")])
        self.assertEqual(r["10"], p3["38"])
        self.assertTrue(r["7"] and r["attach"])

    def test_adjusted_seasonal_installments(self):
        r = compute(base(line_1_total_tax="25000", payments=[], adjusted_seasonal=self.seasonal()))
        p1 = r["schedule_a"]["part1"]
        self.assertEqual(p1["8"], [D("0.1"), D("0.2"), D("0.5"), D("0.9")])
        self.assertEqual(p1["9a"], [D("120000.00"), D("110000.00"), D("110000.00"), D("110000.00")])
        self.assertEqual(p1["14"], [D("3780.00"), D("6930.00"), D("13860.00"), D("23100.00")])
        self.assertEqual(r["schedule_a"]["part3"]["38"], [D("3780.00"), D("3150.00"), D("6930.00"), D("9240.00")])

    def test_both_methods_take_the_smaller_line_32(self):
        r = compute(base(line_1_total_tax="50000", payments=[], annualized=self.annual(),
                         adjusted_seasonal=self.seasonal()))
        self.assertEqual(r["schedule_a"]["part3"]["32"],
                         [D("3780.00"), D("6930.00"), D("13860.00"), D("23100.00")])

    def test_schedule_a_refusals(self):
        s = self.seasonal()
        s["base_period_70_percent_met"] = False
        a = self.annual()
        a["line_25"] = ["1", "0", "0", "0"]
        a2 = self.annual()
        a2["option"] = "option3"
        for q in (base(adjusted_seasonal=s), base(annualized=a), base(annualized=a2)):
            with self.assertRaises(Form2220Error):
                compute(copy.deepcopy(q))



class ExemptFilerTests(unittest.TestCase):
    """Form 990-PF and 990-T filers (i2220 2025 lines 9 and Part IV; i990pf and i990t 2025)."""

    def q(self, filer):
        return base(filer=filer, line_1_total_tax="4000",
                    payments=[{"date": "2025-05-15", "amount": "1000"},
                              {"date": "2025-06-16", "amount": "1000"},
                              {"date": "2025-09-15", "amount": "1000"}])

    def test_990pf_fifth_month_and_period_end(self):
        r = compute(self.q("990-PF"))
        self.assertEqual(r["9"][0], "2025-05-15")
        # Column (d) 1,000 unpaid from Dec 15, 2025 to May 15, 2026 (5th month): 16 days at 7% = 3.07,
        # 90 days at 7% = 17.26, 45 days at 6% = 7.40; total 27.73. The May 15 payment is timely.
        self.assertEqual(r["part4"][3]["computations"][0]["line_19"], "2026-05-15")
        self.assertEqual(r["38"], D("27.73"))
        self.assertEqual(r["part4"][0]["37"], D("0.00"))

    def test_990t_fourth_month_first_installment(self):
        r = compute(self.q("990-T"))
        self.assertEqual(r["9"][0], "2025-04-15")
        self.assertEqual(r["part4"][3]["computations"][0]["line_19"], "2026-05-15")
        # Column (a): 1,000 paid May 15, 30 days late at 7% = 5.75; with column (d) 27.73 = 33.48.
        self.assertEqual(r["part4"][0]["37"], D("5.75"))
        self.assertEqual(r["38"], D("33.48"))

    def test_schedule_a_and_unknown_filer_refused(self):
        with self.assertRaises(ValueError):
            compute(base(filer="990-T", annualized={}))
        with self.assertRaises(ValueError):
            compute(base(filer="1120-S"))
        with self.assertRaisesRegex(ValueError, "S corporation files Form 1120-S"):
            compute(base(filer="990-T", line_1_total_tax="8000", large_corporation=False,
                         s_corporation={"built_in_gains_tax": "8000",
                                        "excess_net_passive_income_tax": "0",
                                        "investment_credit_recapture_tax": "0"}))



class SCorporationTests(unittest.TestCase):
    def test_built_in_gains_tax_and_third_month_end(self):
        # Built-in gains tax 8,000 (no excess net passive income or recapture tax); 2024 excess net passive
        # income tax 1,500 for a full year: line 4 = 8,000 + 0 + 1,500 = 9,500; line 5 = smaller of 8,000 and
        # 9,500 = 8,000; 2,000 per installment. Nothing paid: each underpayment runs to March 15, 2026 (the
        # 15th day of the 3rd month after the year ends, i2220 Part IV for S corporations).
        q = base(line_1_total_tax="8000", payments=[], prior_year={"tax": "1500", "full_12_months": True},
                 s_corporation={"built_in_gains_tax": "8000", "excess_net_passive_income_tax": "0",
                                "investment_credit_recapture_tax": "0"})
        r = compute(q)
        self.assertEqual((r["4"], r["5"]), (D("9500.00"), D("8000.00")))
        self.assertEqual(r["10"], [D("2000.00")] * 4)
        self.assertEqual(r["part4"][0]["computations"][0]["line_19"], "2026-03-15")

    def test_refusals(self):
        s = {"built_in_gains_tax": "8000", "excess_net_passive_income_tax": "0", "investment_credit_recapture_tax": "0"}
        for change in ({"line_1_total_tax": "9000"}, {"large_corporation": True}, {"camt": "1"}):
            with self.assertRaises(Form2220Error):
                compute(base(**dict({"line_1_total_tax": "8000", "s_corporation": s}, **change)))



class ShortYearTests(unittest.TestCase):
    """Regs. 1.6655-5 (eCFR, 26 CFR 1.6655-5 as of 2025-12-31), its examples moved to 2025 dates."""

    def short(self, kind, begins, ends, payments=(), **kw):
        return compute(base(short_year=kind, tax_year_begins=begins, tax_year_ends=ends,
                            payments=[{"date": d, "amount": a} for d, a in payments], **kw))

    def test_under_four_full_months_needs_no_estimated_tax(self):
        # Example 1: January 1 through April 16 is 3 full calendar months.
        r = self.short("termination", "2025-01-01", "2025-04-16")
        self.assertEqual((r["required"], r["penalty"], r["full_months"]), (False, D("0.00"), 3))

    def test_initial_year_due_dates(self):
        # Examples 2-6. Partial first months count, and dates before the 15th of the 4th month drop.
        for begins, ends, dues in (
                ("2025-01-09", "2025-12-31", ["2025-04-15", "2025-06-15", "2025-09-15", "2025-12-15"]),
                ("2025-02-12", "2025-12-31", ["2025-06-15", "2025-09-15", "2025-12-15"]),
                ("2025-04-10", "2025-12-31", ["2025-09-15", "2025-12-15"]),
                ("2025-02-12", "2025-10-31", ["2025-07-15", "2025-10-15"]),
                ("2025-05-11", "2025-10-31", ["2025-10-15"])):
            with self.subTest(begins=begins, ends=ends):
                r = self.short("initial", begins, ends)
                self.assertEqual(r["9"], dues)
                self.assertEqual(len(r["10"]), len(dues))
                self.assertEqual(sum(r["10"], D("0")), D("40000.00"))

    def test_initial_year_underpayment_example_13(self):
        # Example 13: tax 240,000, three installments of 80,000; 60,000 paid on each due date gives
        # underpayments of 20,000, 40,000 and 60,000. June 15, 2025 is a Sunday (paid June 16).
        r = self.short("initial", "2025-02-17", "2025-12-31",
                       [("2025-06-16", "60000"), ("2025-09-15", "60000"), ("2025-12-15", "60000")],
                       line_1_total_tax="240000")
        self.assertEqual(r["10"], [D("80000.00")] * 3)
        self.assertEqual(r["17"], [D("20000.00"), D("40000.00"), D("60000.00")])
        self.assertGreater(r["penalty"], D("0"))

    def test_termination_year_due_dates(self):
        # Examples 7, 9, 10 and 12; Dec 15 is within 30 days of Dec 3, so Feb 15 of the next year.
        for ends, dues in (("2025-07-31", ["2025-04-15", "2025-06-15", "2025-09-15"]),
                           ("2025-08-31", ["2025-04-15", "2025-06-15", "2025-10-15"]),
                           ("2025-12-03", ["2025-04-15", "2025-06-15", "2025-09-15", "2026-02-15"]),
                           ("2025-10-01", ["2025-04-15", "2025-06-15", "2025-09-15", "2025-12-15"]),
                           # All four dates fall inside a year ending December 20: no fifth.
                           ("2025-12-20", ["2025-04-15", "2025-06-15", "2025-09-15", "2025-12-15"])):
            with self.subTest(ends=ends):
                self.assertEqual(self.short("termination", "2025-01-01", ends)["9"], dues)

    def test_termination_year_example_7_paid_in_full(self):
        # Example 7: short-year tax 350,000; 150,000 paid with each of the first two installments
        # and 50,000 with the third leaves no underpayment.
        r = self.short("termination", "2025-01-01", "2025-07-31",
                       [("2025-04-15", "150000"), ("2025-06-16", "150000"), ("2025-09-15", "50000")],
                       line_1_total_tax="350000")
        self.assertEqual(r["17"], [D("0.00")] * 3)
        self.assertEqual(r["penalty"], D("0.00"))

    def test_prior_year_tax_prorated_examples_11_and_12(self):
        # 75,000 x 7/12 = 43,750 over three installments (14,583.33 each, the middle one taking the
        # cent), and 75,000 x 9/12 = 56,250 over four (14,062.50 each).
        prior = {"tax": "75000", "full_12_months": True}
        r = self.short("termination", "2025-01-01", "2025-07-31", line_1_total_tax="90000",
                       prior_year=prior)
        self.assertEqual((r["full_months"], r["4"], r["5"]), (7, D("43750.00"), D("43750.00")))
        self.assertEqual(r["10"], [D("14583.33"), D("14583.34"), D("14583.33")])
        r = self.short("termination", "2025-01-01", "2025-10-01", line_1_total_tax="90000",
                       prior_year=prior)
        self.assertEqual((r["full_months"], r["5"], r["10"]), (9, D("56250.00"), [D("14062.50")] * 4))

    def test_period_ends_from_the_short_year(self):
        # Part IV runs to the 15th day of the 4th month after a July 31 year end: November 15, 2025.
        r = self.short("termination", "2025-01-01", "2025-07-31", line_1_total_tax="30000")
        self.assertEqual(r["part4"][2]["computations"][0]["line_19"], "2025-11-15")

    def test_refusals(self):
        for kw in ({"short_year": "other"},
                   {"short_year": "initial", "tax_year_begins": "2025-01-01"},
                   {"short_year": "initial", "tax_year_begins": "2025-03-05", "tax_year_ends": "2025-11-20"},
                   {"short_year": "termination", "tax_year_begins": "2025-02-10", "tax_year_ends": "2025-09-30"},
                   {"short_year": "termination", "annualized": {}, "tax_year_ends": "2025-09-30"},
                   {"short_year": "initial", "tax_year_begins": "2025-03-01",
                    "prior_year": {"tax": "12000", "full_12_months": True}},
                   {"short_year": "termination", "tax_year_ends": "2025-09-30", "large_corporation": True,
                    "prior_year": {"tax": "1000", "full_12_months": True}}):
            with self.subTest(kw=kw), self.assertRaises(Form2220Error):
                compute(base(**kw))


if __name__ == "__main__":
    unittest.main()


class TaxYear2024Tests(unittest.TestCase):
    """Form 2220 (2024): same lines as 2025; lines 22-26 are x 366 x 8% and line 28 x 365 x 7%
    (f2220--2024.pdf), and 7% from April 1, 2025 (f2220--2025.pdf lines 22-28)."""

    def q(self, **kw):
        q = base(tax_year_begins="2024-01-01", tax_year_ends="2024-12-31",
                 payments=[{"date": "2024-04-15", "amount": "10000"}, {"date": "2024-06-17", "amount": "10000"},
                           {"date": "2024-09-16", "amount": "5000"}, {"date": "2024-12-16", "amount": "10000"}])
        q.update(kw)
        return q

    def test_2024_rates_and_366_day_year(self):
        r = compute(self.q(), tax_year=2024)
        self.assertEqual(r["tax_year"], 2024)
        self.assertIn("Form 2220 (2024)", r["source"])
        self.assertEqual(r["17"], [D("0.00"), D("0.00"), D("5000.00"), D("5000.00")])
        c = r["part4"][2]["computations"][0]
        self.assertEqual(c["line_19"], "2024-12-16")
        # 9/16-9/30 15 days: 5,000 x 15/366 x 8% = 16.39; 10/1-12/16 77 days: 5,000 x 77/366 x 8% = 84.15.
        self.assertEqual([(p["days"], p["rate"], p["penalty"]) for p in c["periods"]],
                         [(15, D("0.08"), D("16.39")), (77, D("0.08"), D("84.15"))])
        d = r["part4"][3]["computations"][0]
        self.assertEqual(d["line_19"], "2025-04-15")
        # 12/16-12/31 16 days: 5,000 x 16/366 x 8% = 17.49; 2025 Q1 90 days x 365 x 7% = 86.30;
        # 4/1-4/15 15 days x 365 x 7% = 14.38.
        self.assertEqual([(p["days"], p["rate"], p["penalty"]) for p in d["periods"]],
                         [(16, D("0.08"), D("17.49")), (90, D("0.07"), D("86.30")), (15, D("0.07"), D("14.38"))])
        self.assertEqual(r["38"], D("218.71"))

    def test_2025_unchanged_and_years_checked(self):
        self.assertEqual(compute(base())["38"], D("201.23"))
        with self.assertRaisesRegex(Form2220Error, "beginning on the first day of a month in 2024"):
            compute(base(), tax_year=2024)
        with self.assertRaisesRegex(Form2220Error, "2024 and 2025 only"):
            compute(self.q(), tax_year=2023)

    def test_fiscal_year_runs_to_march_15_2026(self):
        # A year beginning December 1, 2024 ends November 30, 2025; Part IV ends March 15, 2026 (line 35).
        q = self.q(tax_year_begins="2024-12-01", tax_year_ends="2025-11-30", payments=[])
        r = compute(q, tax_year=2024)
        last = r["part4"][3]["computations"][0]
        self.assertEqual(last["line_19"], "2026-03-15")
        self.assertEqual(last["periods"][-1]["lines"], "35-36")
