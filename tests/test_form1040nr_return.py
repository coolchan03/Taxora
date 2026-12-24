"""Form 1040-NR (2025) Schedule NEC and lines 11b-37 (taxora/form1040nr_return.py).

Sources: f1040nr--2025.pdf, f1040nrn--2025.pdf, i1040nr--2025.pdf (Line 16; Schedule NEC
line 8 at 85%; lines 16-18 and the 183-day rule). Tax Table values from the 2025 Form 1040
Tax Table (taxora/tax_table_2025.py).
"""
import unittest
from decimal import Decimal as D

from taxora.form1040nr_chain import compute_income
from taxora.form1040nr_return import schedule_nec, tax_lines

ZERO_LINES = {k: "0" for k in ("12", "13a", "13c", "17", "19", "20", "23b", "23c", "25a",
                               "25b", "25c", "25e", "25f", "25g", "26", "28", "29", "30",
                               "31")}


def income(wages, *, dividends="0", eci_dividends="0"):
    return compute_income(w2_wages=wages, household_wages="0", unreported_tips="0",
                          medicaid_waiver="0", dependent_care="0", adoption_benefits="0",
                          form_8919_wages="0", other_earned="0", treaty_exempt_1k="0",
                          reserved_line_6="0", taxable_interest="0",
                          ordinary_dividends=dividends, ira_taxable="0", pensions_taxable="0",
                          capital_gain="0", schedule1_line8="0", adjustments_line10="0",
                          eci_split={"taxable_interest": "0", "ordinary_dividends": eci_dividends,
                                     "ira_taxable": "0", "pensions_taxable": "0",
                                     "capital_gain": "0", "schedule1_line8": "0"})


def nec_case(days=200):
    # Dividends 2,000 at 30%; other interest 1,000 at 15%; Social Security 10,000 (85% =
    # 8,500 at 30%); gain 5,000 and loss 1,000 (net 4,000 at 30%).
    return schedule_nec(rows={"1a": {"c": "2000"}, "2c": {"b": "1000"}},
                        social_security_benefits="10000",
                        capital_rows=[{"d": "15000", "e": "10000"}, {"d": "2000", "e": "3000"}],
                        days_in_us=days)


class ScheduleNEC(unittest.TestCase):
    def test_lines_8_9_13_14_15(self):
        n = nec_case()
        self.assertEqual(n["columns"]["c"]["8"], D("8500.00"))
        self.assertEqual((n["17"]["gain"], n["17"]["loss"], n["18"]), (D("5000.00"),
                         D("1000.00"), D("4000.00")))
        # Column (c): 2,000 + 8,500 + 4,000 = 14,500 x 30% = 4,350; column (b) 150.
        self.assertEqual((n["13"]["c"], n["14"]["c"], n["14"]["b"], n["15"]),
                         (D("14500.00"), D("4350.00"), D("150.00"), D("4500.00")))

    def test_under_183_days_no_gain(self):
        n = nec_case(days=120)
        self.assertEqual((n["18"], n["15"]), (D("0.00"), D("3300.00")))

    def test_net_loss_is_zero_and_days_required(self):
        n = schedule_nec(capital_rows=[{"d": "1000", "e": "3000"}], days_in_us=200)
        self.assertEqual(n["18"], D("0.00"))
        with self.assertRaisesRegex(ValueError, "Days"):
            schedule_nec(capital_rows=[{"d": "1000", "e": "3000"}])

    def test_canada_gambling_and_column_d(self):
        n = schedule_nec(canada_gambling={"winnings": "3000", "losses": "5000"},
                         rows={"5": {"d": "1000"}}, column_d_rate="0.05")
        self.assertEqual((n["columns"]["c"]["10c"], n["14"]["d"], n["15"]),
                         (D("0.00"), D("50.00"), D("50.00")))
        with self.assertRaisesRegex(ValueError, "rate"):
            schedule_nec(rows={"5": {"d": "1000"}})
        with self.assertRaises(ValueError):
            schedule_nec(rows={"8": {"c": "1000"}})


class Lines11bTo37(unittest.TestCase):
    def test_wages_with_nec_tax(self):
        # Wages 60,000; itemized 3,000; taxable 57,000; Tax Table single 7,460
        # (5,578.50 + 22% x 8,550 at the 57,025 midpoint = 7,459.50, rounded).
        lines = dict(ZERO_LINES, **{"12": "3000", "25a": "8000", "25g": "3000"})
        r = tax_lines(income=income("60000"), filing_status="single", lines=lines,
                      nec=nec_case())
        self.assertEqual((r["11b"], r["14"], r["15"], r["16"]),
                         (D("60000.00"), D("3000.00"), D("57000.00"), D("7460.00")))
        # 23a 4,500 from Schedule NEC; 24 = 11,960; 33 = 11,000; 37 = 960.
        self.assertEqual((r["23a"], r["23d"], r["24"], r["33"], r["34"], r["37"]),
                         (D("4500.00"), D("4500.00"), D("11960.00"), D("11000.00"),
                          D("0.00"), D("960.00")))

    def test_qualified_dividends_worksheet(self):
        # Taxable 20,000 with 5,000 ECI qualified dividends: the 5,000 is under the 48,350
        # zero-rate limit, so tax is the table amount on 15,000: 1,565.
        r = tax_lines(income=income("15000", dividends="5000", eci_dividends="5000"),
                      filing_status="single", lines=dict(ZERO_LINES),
                      eci_qualified_dividends="5000", line35a="0")
        self.assertEqual((r["15"], r["16"], r["16_method"]),
                         (D("20000.00"), D("1565.00"),
                          "qualified_dividends_capital_gain_tax_worksheet"))

    def test_dual_status_return(self):
        # Pub. 519 (2025) chapter 6: no standard deduction on a dual-status return, so the India
        # student deduction is refused; otherwise the lines figure as usual.
        no12 = {k: "0" for k in ZERO_LINES if k != "12"}
        with self.assertRaisesRegex(ValueError, "dual-status"):
            tax_lines(income=income("60000"), filing_status="single", lines=no12,
                      india_student=True, dual_status=True)
        plain = tax_lines(income=income("60000"), filing_status="single", lines=dict(ZERO_LINES))
        dual = tax_lines(income=income("60000"), filing_status="single", lines=dict(ZERO_LINES),
                         dual_status=True)
        self.assertEqual(dual["16"], plain["16"])

    def test_india_student_standard_deduction(self):
        # i1040nr 2025 p. 20, Line 12: an eligible India student/apprentice enters the Form 1040
        # standard deduction for the filing status on line 12 instead of Schedule A.
        no12 = {k: "0" for k in ZERO_LINES if k != "12"}
        r = tax_lines(income=income("60000"), filing_status="single", lines=no12, india_student=True)
        self.assertEqual((r["12"], r["14"], r["15"]), (D("15750.00"), D("15750.00"), D("44250.00")))
        r = tax_lines(income=income("60000"), filing_status="qss", lines=no12, india_student=True)
        self.assertEqual(r["12"], D("31500.00"))
        r = tax_lines(income=income("60000"), filing_status="mfs", lines=no12, india_student=True)
        self.assertEqual(r["12"], D("15750.00"))
        with self.assertRaisesRegex(ValueError, "not more than one"):
            tax_lines(income=income("60000"), filing_status="single", lines=ZERO_LINES,
                      india_student=True)
        with self.assertRaisesRegex(ValueError, "not more than one"):
            from taxora.form1040nr_schedule_a import schedule_a
            sa = schedule_a(filing_status="single", line11b="60000.00",
                            entries={"1a": "0", "2": "0", "3": "0", "4": "0", "6": "0"},
                            reviewed=True)
            tax_lines(income=income("60000"), filing_status="single", lines=no12, schedule_a=sa,
                      india_student=True)

    def test_refusals(self):
        for kw in (dict(filing_status="mfj"),
                   dict(lines=dict(ZERO_LINES, **{"13b": "600"})),
                   dict(lines=dict(ZERO_LINES, **{"99": "1"})),
                   dict(lines=dict(ZERO_LINES, **{"26": "100"}), line35a="200")):
            args = dict(income=income("10000"), filing_status="single", lines=dict(ZERO_LINES))
            args.update(kw)
            with self.assertRaises(ValueError):
                tax_lines(**args)



class ScheduleAValidationTests(unittest.TestCase):
    def _sa(self, **kw):
        from taxora.form1040nr_schedule_a import schedule_a
        args = {"filing_status": "single", "line11b": "60000.00",
                "entries": {"1a": "1000.00", "2": "0", "3": "0", "4": "0", "6": "0"},
                "reviewed": True}
        args.update(kw)
        return schedule_a(**args)

    def test_schedule_a_result_records_status_and_line11b(self):
        sa = self._sa()
        self.assertEqual((sa["filing_status"], sa["line11b"]), ("single", D("60000.00")))

    def test_valid_schedule_a_sets_line_12(self):
        sa = self._sa()
        lines = {k: "0" for k in ZERO_LINES if k != "12"}
        r = tax_lines(income=income("60000"), filing_status="single", lines=lines, schedule_a=sa)
        self.assertEqual((r["12"], r["14"], r["15"]), (D("1000.00"), D("1000.00"), D("59000.00")))

    def test_refuses_mismatched_filing_status(self):
        sa = self._sa()
        lines = {k: "0" for k in ZERO_LINES if k != "12"}
        with self.assertRaisesRegex(ValueError, "filing status"):
            tax_lines(income=income("60000"), filing_status="mfs", lines=lines, schedule_a=sa)

    def test_refuses_mismatched_line_11b(self):
        sa = self._sa()
        lines = {k: "0" for k in ZERO_LINES if k != "12"}
        with self.assertRaisesRegex(ValueError, "line 11b"):
            tax_lines(income=income("61000"), filing_status="single", lines=lines, schedule_a=sa)

    def test_refuses_incomplete_or_tampered_schedule_a(self):
        sa = self._sa()
        lines = {k: "0" for k in ZERO_LINES if k != "12"}
        with self.assertRaisesRegex(ValueError, "incomplete"):
            tax_lines(income=income("60000"), filing_status="single", lines=lines,
                      schedule_a={"8": "1000.00"})
        bad = dict(sa, **{"8": "9999.00"})
        with self.assertRaisesRegex(ValueError, "does not equal"):
            tax_lines(income=income("60000"), filing_status="single", lines=lines, schedule_a=bad)
        with self.assertRaises(ValueError):
            tax_lines(income=income("60000"), filing_status="single", lines=lines,
                      schedule_a="not a result")


if __name__ == "__main__":
    unittest.main()


class ScheduleNECDaysFromScheduleOI(unittest.TestCase):
    """Schedule OI item H (2025) is the day count for the lines 16-18 183-day test.
    Hand-checked: gain 15,000 - 10,000 = 5,000 in column (c) at 30% = 1,500.00."""

    def _oi(self, days):
        from datetime import date
        from taxora.form1040nr_schedule_oi import schedule_oi
        ans = {"A": "India", "B": "India", "E": "F-1", "C": False, "D1": False, "D2": False,
               "F": False, "I": False, "J": False, "K": False, "L2": False, "L3": False}
        stays = [(date(2025, 1, 10), date(2025, 12, 31))]
        return schedule_oi(answers=ans, stays=stays, days_present={2023: 0, 2024: 0, 2025: days},
                           treaty_rows=[], reviewed=True)

    def test_oi_days_280_count_the_gain(self):
        n = schedule_nec(capital_rows=[{"d": "15000", "e": "10000"}], schedule_oi=self._oi(280))
        self.assertEqual((n["18"], n["15"]), (D("5000.00"), D("1500.00")))

    def test_oi_days_under_183_drop_the_gain(self):
        n = schedule_nec(capital_rows=[{"d": "15000", "e": "10000"}], schedule_oi=self._oi(120))
        self.assertEqual((n["18"], n["15"]), (D("0.00"), D("0.00")))

    def test_oi_days_used_when_days_not_given(self):
        n = schedule_nec(capital_rows=[{"d": "15000", "e": "10000"}], schedule_oi=self._oi(183))
        self.assertEqual(n["18"], D("5000.00"))

    def test_mismatch_and_bad_oi_refused(self):
        with self.assertRaisesRegex(ValueError, "item H"):
            schedule_nec(capital_rows=[{"d": "15000", "e": "10000"}], days_in_us=100,
                         schedule_oi=self._oi(280))
        with self.assertRaisesRegex(ValueError, "Schedule OI result"):
            schedule_nec(capital_rows=[{"d": "15000", "e": "10000"}],
                         schedule_oi={"line_1k": "0"})
        with self.assertRaisesRegex(ValueError, "Days"):
            schedule_nec(capital_rows=[{"d": "15000", "e": "10000"}])


class EstateAndTrustTests(unittest.TestCase):
    """Nonresident alien estates and trusts: line 13b and Tax Rate Schedule W (i1040nr 2025
    Lines 13b and 16, Schedule W)."""

    def test_other_trust_schedule_w(self):
        # 20,000 less 1,000 deductions and the 100 exemption = 18,900;
        # Schedule W: 3,777 + 37% x (18,900 - 15,650) = 3,777 + 1,202.50 = 4,979.50.
        r = tax_lines(income=income("20000"), filing_status="other_trust",
                      lines=dict(ZERO_LINES, **{"12": "1000"}))
        self.assertEqual((r["13b"], r["14"], r["15"], r["16"]),
                         (D("100.00"), D("1100.00"), D("18900.00"), D("4979.50")))
        self.assertEqual(r["16_method"], "Tax Rate Schedule W")
        self.assertEqual(r["24"], D("4979.50"))

    def test_exemption_limited_to_effectively_connected_income(self):
        r = tax_lines(income=income("400"), filing_status="decedent_estate",
                      lines=dict(ZERO_LINES))
        self.assertEqual((r["13b"], r["15"], r["16"]), (D("400.00"), D("0.00"), D("0.00")))
        r = tax_lines(income=income("10000"), filing_status="qualified_disability_trust",
                      lines=dict(ZERO_LINES, **{"13b": "5100"}))
        # 10,000 - 5,100 = 4,900: 315 + 24% x 1,750 = 735.
        self.assertEqual((r["13b"], r["16"]), (D("5100.00"), D("735.00")))

    def test_qualified_dividends(self):
        # 5,000 qualified dividends less the 100 exemption: 4,900 taxable. 3,250 at 0% and
        # 1,650 at 15% = 247.50, less than 735 on Schedule W alone.
        r = tax_lines(income=income("0", dividends="5000", eci_dividends="5000"),
                      filing_status="other_trust", lines=dict(ZERO_LINES),
                      eci_qualified_dividends="5000")
        self.assertEqual((r["15"], r["16"]), (D("4900.00"), D("247.50")))

    def test_refusals(self):
        base = dict(income=income("10000"), filing_status="simple_trust", lines=dict(ZERO_LINES))
        for kw, msg in ((dict(lines=dict(ZERO_LINES, **{"13c": "1"})), "individuals"),
                        (dict(lines=dict(ZERO_LINES, **{"19": "1"})), "individuals"),
                        (dict(lines=dict(ZERO_LINES, **{"13b": "600"})), "figured"),
                        (dict(eci_net_capital_gain="1"), "Schedule D"),
                        (dict(india_student=True), "individuals")):
            args = dict(base)
            args.update(kw)
            with self.assertRaisesRegex(ValueError, msg):
                tax_lines(**args)


class ScheduleDTaxWorksheetLine16(unittest.TestCase):
    def test_unrecaptured_1250_gain_uses_the_worksheet(self):
        # i1040nr 2025 Line 16: Schedule D line 19 (5,000 of unrecaptured section 1250 gain) sends line 16 to the
        # Schedule D Tax Worksheet. Wages 300,000 + 20,000 gain, line 12 0: line 15 = 320,000.
        from taxora.form1040nr_return import tax_lines, INPUTS
        from taxora.schedule_d_tax_worksheet import schedule_d_tax
        from taxora.individual_regular_tax import preferential_tax
        inc = compute_income(w2_wages="300000", household_wages="0", unreported_tips="0", medicaid_waiver="0",
                             dependent_care="0", adoption_benefits="0", form_8919_wages="0", other_earned="0",
                             treaty_exempt_1k="0", reserved_line_6="0", taxable_interest="0", ordinary_dividends="0",
                             ira_taxable="0", pensions_taxable="0", capital_gain="20000", schedule1_line8="0",
                             adjustments_line10="0",
                             eci_split={"taxable_interest": "0", "ordinary_dividends": "0", "ira_taxable": "0",
                                        "pensions_taxable": "0", "capital_gain": "20000", "schedule1_line8": "0"})
        lines = {k: "0" for k in INPUTS}
        r = tax_lines(income=inc, filing_status="single", lines=lines, eci_net_capital_gain="20000",
                      schedule_d_lines={"15": "20000", "16": "20000", "18": "0", "19": "5000"})
        want = schedule_d_tax(32000000, 0, 2000000, 2000000, 0, 500000, "single")[0]
        self.assertEqual(r["16_method"], "schedule_d_tax_worksheet")
        self.assertEqual(r["16"], D(want) / 100)
        self.assertNotEqual(want, preferential_tax(32000000, 0, 2000000, "single")[0])
