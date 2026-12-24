"""Form 1041 Schedule J and Form 4970 boundary tests (synthetic amounts)."""
import unittest
from decimal import Decimal

from taxora.form1041_schedule_j import allocate_to_beneficiaries, part1, schedule_j


def year(label, **kw):
    base = dict(label=label, dni="8000.00", distributions="0.00", prior_accum="0.00",
                tei_source="0.00", regular_tax="1000.00", short_term_gain="0.00",
                long_term_gain="0.00", taxable_income="20000.00")
    base.update(kw)
    return base


class PartITests(unittest.TestCase):
    def test_lines_4_and_5(self):
        self.assertEqual(part1(line1="10000.00", line2="8000.00", line3="3000.00"),
                         {"4": Decimal("5000.00"), "5": Decimal("5000.00")})

    def test_no_accumulation_when_distribution_within_dni(self):
        self.assertEqual(part1(line1="1000.00", line2="8000.00", line3="3000.00")["5"], Decimal("0.00"))

    def test_blank_input_refused(self):
        with self.assertRaises(ValueError):
            part1(line1=None, line2="1.00", line3="0.00")


class ThrowbackTests(unittest.TestCase):
    def test_single_year_hand_checked(self):
        # Line 5 = 5000; line 10 = 7000; line 14 = 5000/7000 x 1000 = 714.29; line 15 = 5714.29.
        r = schedule_j(line1="10000.00", line2="8000.00", line3="3000.00", years=[year("2020", distributions="0.00")])
        y = r["years"][0]
        self.assertEqual(y["13"], Decimal("5000.00"))
        self.assertEqual(y["14"], Decimal("714.29"))
        self.assertEqual(y["15"], Decimal("5714.29"))
        self.assertEqual(y["17"], Decimal("5714.29"))

    def test_earliest_year_allocated_first_and_capped_at_line12(self):
        r = schedule_j(line1="10000.00", line2="8000.00", line3="3000.00",
                       years=[year("2018", dni="1000.00", regular_tax="0.00"),
                              year("2019", dni="8000.00")])
        self.assertEqual(r["years"][0]["13"], Decimal("1000.00"))
        self.assertEqual(r["years"][1]["13"], Decimal("4000.00"))

    def test_capital_gain_reduces_undistributed_tax_via_percentage(self):
        # line 21 = 10000, line 22 = 20000, pct 50%; tax 1000 -> line 25 = 500.
        r = schedule_j(line1="0.00", line2="0.00", line3="0.00",
                       years=[year("2020", short_term_gain="4000.00", long_term_gain="6000.00",
                                   taxable_income="20000.00", dni="0.00", distributions="0.00")])
        self.assertEqual(r["years"][0]["9"], Decimal("500.00"))

    def test_more_than_five_years_on_additional_schedules(self):
        # f1041sj 2025 notes: more than 5 throwback years go on additional schedules. Line 5 = 5,000 against six
        # years of 900 UNI (line 12) each, earliest first: 900 x 5 = 4,500, then 500 on the sixth year (page 2).
        r = schedule_j(line1="10000.00", line2="8000.00", line3="3000.00",
                       years=[year(str(2015 + i), dni="900.00", regular_tax="0.00") for i in range(6)])
        self.assertEqual([y["13"] for y in r["years"]], [Decimal("900.00")] * 5 + [Decimal("500.00")])
        self.assertEqual(r["pages"], [[str(2015 + i) for i in range(5)], ["2020"]])

    def test_accumulation_larger_than_all_years_refused(self):
        with self.assertRaises(ValueError):
            schedule_j(line1="100000.00", line2="8000.00", line3="3000.00",
                       years=[year("2020", dni="100.00", regular_tax="0.00")])

    def test_blank_year_input_refused(self):
        with self.assertRaises(ValueError):
            schedule_j(line1="10000.00", line2="8000.00", line3="3000.00",
                       years=[year("2020", regular_tax=None)])

    def test_tax_exempt_line16_proportional(self):
        r = schedule_j(line1="10000.00", line2="8000.00", line3="3000.00",
                       years=[year("2020", tei_source="700.00")])
        y = r["years"][0]
        # line 16 = 5714.29 / 8000 x 700 = 500.000375 -> 500.00
        self.assertEqual(y["16"], Decimal("500.00"))


class BeneficiaryTests(unittest.TestCase):
    def test_shares_must_sum_to_totals(self):
        with self.assertRaises(ValueError):
            allocate_to_beneficiaries(
                totals_line13=["5000.00"], totals_line14=["714.29"], totals_line16=["0.00"],
                beneficiaries=[{"name": "A", "13": ["3000.00"], "14": ["714.29"], "16": ["0.00"]}])

    def test_matching_shares_allocate(self):
        r = allocate_to_beneficiaries(
            totals_line13=["5000.00"], totals_line14=["714.29"], totals_line16=["0.00"],
            beneficiaries=[{"name": "A", "13": ["3000.00"], "14": ["400.00"], "16": ["0.00"]},
                           {"name": "B", "13": ["2000.00"], "14": ["314.29"], "16": ["0.00"]}])
        self.assertEqual(len(r), 2)


class ScheduleGLink(unittest.TestCase):
    def test_line8_requires_form4970_not_trust_part3_tax(self):
        from taxora.form1041_schedule_j import schedule_g_line8_amount
        from taxora.form4970 import calculate
        r = calculate(distribution="100", pre_age21_exclusion="0", trust_tax="0",
                      tax_exempt_interest="0", throwback_distributions=["100"],
                      taxable_income_by_year={str(y):str((y-2019)*1000) for y in range(2020,2025)},
                      reviewed_tax_by_year={"2021":{"tax_with_distribution":"1000","tax_without_distribution":"0",
                                                       "credit_adjustment":"0","amt_adjustment":"0","reviewed":True},
                                            "2022":{"tax_with_distribution":"1000","tax_without_distribution":"0",
                                                       "credit_adjustment":"0","amt_adjustment":"0","reviewed":True},
                                            "2023":{"tax_with_distribution":"1000","tax_without_distribution":"0",
                                                       "credit_adjustment":"0","amt_adjustment":"0","reviewed":True}},
                      reviewed=True)
        self.assertEqual(schedule_g_line8_amount(r), Decimal("1000.00"))
        with self.assertRaises(ValueError):
            schedule_g_line8_amount({"years":[{"9":Decimal("500.00")}]})
