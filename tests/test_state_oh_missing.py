"""Hand-worked checks of the Ohio forms added for 2025: IT 4708, IT K-1, IT 1041, city business returns and IT/SD 2210.

Every figure is worked by hand from the pinned official form or instruction: IT 4708 instructions (Rev. 11/25) lines 1-23
and Schedule III example, IT K-1 instructions, IT 1041 instructions Table 2, the 2025 Cincinnati, Toledo, Dayton R-B and
Akron Form BR returns, and the printed 2025 IT/SD 2210 rates.
"""
import io
import json
import os
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import print_states, release_scope
from taxora import state_oh_2210 as p2210
from taxora import state_oh_city_business as city
from taxora import state_oh_fiduciary as fid
from taxora import state_oh_it4708 as it4708
from taxora.reference_files import reference_path
from test_state_mo_schedules import keys as run

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
REF = reference_path("state-local", "US-OH", "2025")


class OhioIt4708Tests(unittest.TestCase):
    def test_composite_return_and_apportionment(self):
        # 100,000 + 2,000 = 102,000; deductions 2,000; 3 = 100,000. Property (20 + 8x10) / (120 + 8x10) = 100/200 = .5;
        # payroll 25/100 = .25; sales 50/100 = .5. Weighted: .5x.2 + .25x.2 + .5x.6 = .1 + .05 + .3 = .45.
        # 100,000 x .45 = 45,000; x 3.125% = 1,406.25 -> 1,406. Payments 1,000 + 100 refundable credit = 1,100;
        # 1,406 + 5 interest penalty - 1,100 = 311? No: line 12 is 1,306 after the 100 nonrefundable credit:
        # 1,306 + 5 - 1,100 = 211; + 3 late interest = 214.
        r = run(it4708.compute_it4708, line_24=100000, line_29=2000, line_39=2000, line_45aw=20, line_45ae=120,
                line_45bw=10, line_45be=10, line_46w=25, line_46e=100, line_47w=50, line_47e=100, line_11=100,
                line_13=5, line_14=1000, line_15=100, line_22=3)
        self.assertEqual([r[k] for k in ("38", "44", "3", "45cw", "45ce", "48", "7", "9", "10", "12", "17", "18", "21", "23")],
                         [102000, 2000, 100000, 100, 200, D("0.450000"), 45000, 45000, 1406, 1306, 1100, 0, 211, 214])

    def test_no_payroll_reweights_property_to_25_and_sales_to_75(self):
        # IT 4708 instructions p. 17 example: no payroll -> property 25%, sales 75%.
        r = run(it4708.compute_it4708, line_24=1000, line_45aw=1, line_45ae=1, line_47w=1, line_47e=1)
        self.assertEqual([r[k] for k in ("45cg", "47g", "48")], [D("0.250000"), D("0.750000"), D("1.000000")])

    def test_overpayment_credit_and_refund(self):
        # 10,000 x 3.125% = 312.50 -> 313; payments 500 -> overpayment 187; 100 credited to 2026, 87 refunded.
        r = run(it4708.compute_it4708, line_24=10000, line_47w=1, line_47e=1, line_14=500, line_19=100)
        self.assertEqual((r["10"], r["18"], r["19"], r["20"]), (313, 187, 100, 87))

    def test_refusals(self):
        for kw, words in (
            (dict(financial_institution=True), "financial institution"),
            (dict(), "everywhere"),
            (dict(line_47w=1, line_47e=1, line_16=1), "lines 14 and 15"),
            (dict(line_24=100, line_47w=1, line_47e=1, line_14=500, line_19=600), "line 18"),
            (dict(line_47w=2, line_47e=1), "cannot be more"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(it4708.compute_it4708, **kw)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            it4708.compute_it4708(reviewed=False)


class OhioItK1Tests(unittest.TestCase):
    def test_investor_share(self):
        # Ratio .5. 1a: 1,000 x .5 = 500; 1b: 400 x .5 = 200; 2a: 50,000 x .5 + 100 non-apportioned = 25,100;
        # 2b: 2,000 x .5 = 1,000; 2c = 1a - 1b = 600 total / 300 Ohio; 2d = 52,600 total / 26,400 Ohio.
        r = it4708.compute_it_k1(reviewed=True, apportionment_ratio="0.5", line_1a_current_year_addback_total=1000,
                                 line_1b_prior_year_addback_total=400, line_2a_income_total=50000,
                                 line_2a_nonapportioned_ohio=100, line_2b_guaranteed_payments_total=2000,
                                 line_3_direct_pte_credit=50, line_6_nonrefundable_credits=25)
        self.assertEqual([r[k] for k in ("1a_total", "1a_ohio", "1b_total", "1b_ohio", "2a_total", "2a_ohio", "2b_total",
                                         "2b_ohio", "2c_total", "2c_ohio", "2d_total", "2d_ohio", "3", "6")],
                         [1000, 500, 400, 200, 50000, 25100, 2000, 1000, 600, 300, 52600, 26400, 50, 25])

    def test_loss_and_refusals(self):
        r = it4708.compute_it_k1(reviewed=True, apportionment_ratio="0.25", line_2a_income_total=-4000)
        self.assertEqual((r["2a_ohio"], r["2d_total"], r["2d_ohio"]), (-1000, -4000, -1000))
        for kw, words in (
            (dict(reviewed=True, apportionment_ratio="1.5"), "between 0 and 1"),
            (dict(reviewed=True, apportionment_ratio="x"), "not a number"),
            (dict(reviewed=True, line_2b_guaranteed_payments_total=-1), "cannot be negative"),
            (dict(apportionment_ratio="0.5"), "reviewed"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                it4708.compute_it_k1(**kw)


class OhioIt1041Tests(unittest.TestCase):
    def test_estate_tax(self):
        # 50,000 + 1,000 - 500 = 50,500. Table 2: 342 + 2.75% x (50,500 - 26,050) = 342 + 672.375 = 1,014.375 -> 1,014.
        r = run(fid.compute_it1041, line_1=50000, line_24=1000, line_35=500, line_13=200)
        self.assertEqual([r[k] for k in ("34", "45", "46", "3", "8", "10", "12", "17", "18", "21")],
                         [1000, 500, 500, 50500, 1014, 1014, 1014, 200, 0, 814])

    def test_trust_schedules(self):
        # Line 47 10,000 x .5 = 5,000. Sales ratio only: 1/2 = .5 -> 30,000 x .5 = 15,000. Nonbusiness 10,000.
        # Line 7 = 5,000 + 15,000 + 10,000 = 30,000; tax = 342 + 2.75% x 3,950 = 450.625 -> 451.
        r = run(fid.compute_it1041, trust=True, line_1=50000, line_47=10000, schedule_ii_ratio=".5", line_50=30000,
                line_58w=1, line_58e=2, line_53=10000)
        self.assertEqual([r[k] for k in ("49", "4", "51", "52", "5", "55", "7", "8")],
                         [5000, 5000, D("0.500000"), 15000, 15000, 10000, 30000, 451])

    def test_table_two_brackets(self):
        for income, tax in ((26050, 342), (100000, 2376), (100001, 2394)):
            r = run(fid.compute_it1041, line_1=income)
            self.assertEqual(r["8"], tax, income)

    def test_refusals(self):
        for kw, words in (
            (dict(line_1=1000, line_47=10), "for a trust"),
            (dict(trust=True, line_1=1000, schedule_ii_ratio="1.2"), "between 0 and 1"),
            (dict(line_1=1000, schedule_ii_ratio="1.2"), "between 0 and 1"),
            (dict(line_1=1000, line_14=100, line_16=200), "lines 13, 14 and 15"),
            (dict(line_1=1000, line_13=500, line_19=600), "line 18"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(fid.compute_it1041, **kw)


class OhioCityBusinessTests(unittest.TestCase):
    def test_cincinnati(self):
        # 100,000 + 2,000 income taxes = 102,000; NOL 10,000 -> 92,000; wages 50/100 and receipts 100/200 are both 50%,
        # no property factor -> average 50%; 46,000 x 1.8% = 828; estimates 500 -> 328 due on line 11.
        r = city.compute_cincinnati_business(reviewed=True, line_1_adjusted_federal_taxable_income=100000,
                                             schedule_x_income_taxes=2000, line_4a_nol_deduction=10000,
                                             line_9a_estimates_paid=500, apportion=True, schedule_y_wages_everywhere=100,
                                             schedule_y_wages_cincinnati=50, schedule_y_receipts_everywhere=200,
                                             schedule_y_receipts_cincinnati=100)
        self.assertEqual([r[k] for k in ("xg", "xl", "3", "4a.1", "4b", "5", "8", "10", "11", "12", "14")],
                         [D("2000.00"), D("2000.00"), D("102000.00"), D("92000.00"), D("50.0000"), D("46000.00"),
                          D("828.00"), D("500.00"), D("328.00"), 0, D("0.00")])
        # Refund 15 and credit 5 from a 20 overpayment; 2026 estimate: 10,000 x 1.8% = 180, quarter 45, less credit 5 = 40.
        r = city.compute_cincinnati_business(reviewed=True, line_1_adjusted_federal_taxable_income=10000,
                                             line_9a_estimates_paid=200, line_13_refund_requested=15,
                                             line_15_estimated_income_2026=10000)
        self.assertEqual((r["8"], r["12"], r["13"], r["14"], r["16"], r["17"], r["19"]),
                         (D("180.00"), D("20.00"), D("15.00"), D("5.00"), D("180.00"), D("45.00"), D("40.00")))
        with self.assertRaisesRegex(ValueError, "not refunded"):
            city.compute_cincinnati_business(reviewed=True, line_1_adjusted_federal_taxable_income=10000,
                                             line_9a_estimates_paid=200, line_13_refund_requested=5)

    def test_cincinnati_ten_dollar_threshold(self):
        # The Cincinnati form says "amounts less than $10.00": exactly $10 is due and refundable.
        due = city.compute_cincinnati_business(reviewed=True, line_1_adjusted_federal_taxable_income="555.56")
        self.assertEqual((due["8"], due["11"]), (D("10.00"), D("10.00")))
        refund = city.compute_cincinnati_business(reviewed=True, line_1_adjusted_federal_taxable_income=1000,
                                                  line_9a_estimates_paid=28, line_13_refund_requested=10)
        self.assertEqual((refund["12"], refund["13"]), (D("10.00"), D("10.00")))

    def test_toledo(self):
        # 100,000 + 2,000 = 102,000; loss 5,000 -> 97,000; wages 50/100 and receipts 100/200 are 50% -> 48,500 x 2.5% = 1,212.50.
        r = city.compute_toledo_business(reviewed=True, line_x_income_federal=100000, schedule_x_add_income_taxes=2000,
                                         line_2_loss_carried_forward=5000, apportion=True,
                                         schedule_y_wages_everywhere=100, schedule_y_wages_toledo=50,
                                         schedule_y_receipts_everywhere=200, schedule_y_receipts_toledo=100)
        self.assertEqual([r[k] for k in ("x3", "1", "3", "4", "5", "6", "8", "10", "12")],
                         [D("102000.00"), D("102000.00"), D("97000.00"), D("50.0000"), D("48500.00"), D("1212.50"),
                          D("1212.50"), D("1212.50"), D("1212.50")])
        # Tax 250, estimates 300 -> 50 overpayment refunded. Tax 7.50 on 300 with no penalties is $10 or less -> line 12 zero.
        r = city.compute_toledo_business(reviewed=True, line_x_income_federal=10000, line_9b_estimate_payments=300,
                                         line_13_credit_or_refund=50)
        self.assertEqual((r["10"], r["12"], r["overpayment"], r["13"]), (D("-50.00"), D("0.00"), D("50.00"), D("50.00")))
        self.assertEqual(city.compute_toledo_business(reviewed=True, line_x_income_federal=300)["12"], 0)

    def test_dayton(self):
        # 100,000 + 2,000 - 1,000 = 101,000 x 2.5% = 2,525; estimates 300 + penalty 10 -> 2,235 due.
        r = city.compute_dayton_business(reviewed=True, line_1_total_taxable_income=100000, schedule_x_add_income_taxes=2000,
                                         schedule_x_sub_intangible_income=1000, line_9_estimated_payments=300,
                                         line_12_penalty_interest=10)
        self.assertEqual([r[k] for k in ("2", "3", "4", "5", "6", "7", "8", "11", "13", "14")],
                         [D("2000.00"), D("1000.00"), D("1000.00"), D("101000.00"), 100, D("101000.00"), D("2525.00"),
                          D("300.00"), D("2235.00"), 0])
        # Property (100/200), receipts (50/100) and wages (50/100) each 50% -> 50,500 x 2.5% = 1,262.50.
        r = city.compute_dayton_business(reviewed=True, line_1_total_taxable_income=100000, apportion=True,
                                         schedule_y_property_everywhere=200, schedule_y_property_dayton=100,
                                         schedule_y_receipts_everywhere=100, schedule_y_receipts_dayton=50,
                                         schedule_y_wages_everywhere=100, schedule_y_wages_dayton=50)
        self.assertEqual((r["6"], r["7"], r["8"]), (D("50.0000"), D("50000.00"), D("1250.00")))
        r = city.compute_dayton_business(reviewed=True, line_1_total_taxable_income=10000, line_9_estimated_payments=400)
        self.assertEqual((r["8"], r["13"], r["14"], r["refundable"], r["credit_to_next_year"]),
                         (D("250.00"), 0, D("150.00"), D("150.00"), 0))
        r = city.compute_dayton_business(reviewed=True, line_1_total_taxable_income=10000, line_9_estimated_payments=255)
        self.assertEqual((r["14"], r["refundable"], r["credit_to_next_year"]), (D("5.00"), 0, D("5.00")))

    def test_akron(self):
        # 100,000 + 2,000 = 102,000; 2.50% = 2,550; estimates 500 -> 2,050 due.
        r = city.compute_akron_business(reviewed=True, worksheet_x_line_1_base_income=100000,
                                        worksheet_x_add_income_taxes=2000, line_6_estimated_payments=500)
        self.assertEqual([r[k] for k in ("x4", "x6", "1", "2", "4", "5", "8", "9", "10", "11", "12")],
                         [D("2000.00"), D("102000.00"), D("102000.00"), D("102000.00"), D("102000.00"), D("2550.00"),
                          D("500.00"), D("2050.00"), 0, 0, 0])
        # Overpayment 50: 20 credited, 30 refunded. Overpayment 5 is not refunded; it becomes the credit for next year.
        r = city.compute_akron_business(reviewed=True, worksheet_x_line_1_base_income=10000, line_6_estimated_payments=300,
                                        line_11_credit_to_next_year=20)
        self.assertEqual((r["10"], r["11"], r["12"]), (D("50.00"), D("20.00"), D("30.00")))
        r = city.compute_akron_business(reviewed=True, worksheet_x_line_1_base_income=10000, line_6_estimated_payments=255)
        self.assertEqual((r["10"], r["11"], r["12"]), (D("5.00"), D("5.00"), 0))
        # Loss: line 1 zero and line 2 zero without allocation.
        r = city.compute_akron_business(reviewed=True, worksheet_x_line_1_base_income=-5000)
        self.assertEqual((r["x6"], r["1"], r["2"]), (D("-5000.00"), 0, 0))

    def test_shared_refusals(self):
        for function, kw, words in (
            (city.compute_cincinnati_business, dict(reviewed=True, apportion=False, schedule_y_wages_everywhere="1"), "only when"),
            (city.compute_cincinnati_business, dict(reviewed=True, apportion=True, schedule_y_wages_everywhere="10", schedule_y_wages_cincinnati="20"), "cannot be more"),
            (city.compute_cincinnati_business, dict(reviewed=True, line_1_adjusted_federal_taxable_income="1000", line_13_refund_requested="500"), "line 12"),
            (city.compute_toledo_business, dict(reviewed=True, line_x_income_federal="1000", line_2_loss_carried_forward="2000"), "line 1"),
            (city.compute_toledo_business, dict(reviewed=True, line_x_income_federal="1000", line_9b_estimate_payments="1000", line_13_credit_or_refund="2000"), "overpayment"),
            (city.compute_toledo_business, dict(reviewed=True, line_x_income_federal="1000", apportion=False, schedule_y_wages_everywhere="1"), "only when"),
            (city.compute_dayton_business, dict(reviewed=True, line_1_total_taxable_income="1000", apportion=True), "everywhere"),
            (city.compute_akron_business, dict(reviewed=True, worksheet_x_line_1_base_income="1000", line_3_loss_carryforward_used="2000"), "line 2"),
            (city.compute_akron_business, dict(reviewed=True, worksheet_x_line_1_base_income="1000", line_11_credit_to_next_year="100"), "line 10"),
            (city.compute_akron_business, dict(reviewed=True, worksheet_x_line_1_base_income="1000", apportion=False, schedule_y_wages_everywhere="1"), "only when"),
            (city.compute_cincinnati_business, dict(reviewed=False), "reviewed"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                function(**kw)


class Ohio2210Tests(unittest.TestCase):
    def test_part_one_and_two_worked(self):
        # 5,000 x 90% = 4,500; taxes paid 3,000 < 4,500; prior year 4,500 not met; 5,000 - 2,000 = 3,000 > 500.
        # Line 9 = lesser of 4,500 and 4,500 = 4,500. Column A: 1,125 - (500 + 0) = 625 x .019932 = 12.46 -> 12.
        # B: 2,250 - (1,000 + 500) = 750 x .026311 = 19.73 -> 20. C: 3,375 - 2,500 = 875 x .017248 = 15.09 -> 15.
        # D: 4,500 - 3,500 = 1,000 x .013580 = 13.58 -> 14. Total 61.
        r = p2210.compute_ohio_2210(reviewed=True, line_1_taxes_paid=3000, line_2_current_tax_liability=5000,
                                    line_3_prior_year_tax_liability=4500, withholding=2000, estimated_paid_a=0,
                                    estimated_paid_b=500, estimated_paid_c=1000, estimated_paid_d=1500)
        self.assertEqual([r[k] for k in ("4", "9", "14a", "16a", "14b", "16b", "14c", "16c", "14d", "16d", "17")],
                         [4500, 4500, 625, 12, 750, 20, 875, 15, 1000, 14, 61])
        self.assertTrue(r["penalty_due"])

    def test_safe_harbors_and_prior_year_rule(self):
        base = dict(reviewed=True, line_2_current_tax_liability=5000, withholding=2000)
        self.assertFalse(p2210.compute_ohio_2210(line_1_taxes_paid=4500, line_3_prior_year_tax_liability=9000, **base)["penalty_due"])
        self.assertFalse(p2210.compute_ohio_2210(line_1_taxes_paid=4000, line_3_prior_year_tax_liability=4000, **base)["penalty_due"])
        self.assertTrue(p2210.compute_ohio_2210(line_1_taxes_paid=4000, line_3_prior_year_tax_liability=4000,
                                                line_6_prior_year_return_timely_filed=False, **base)["penalty_due"])
        # Line 2 less withholding is $500 or less.
        r = p2210.compute_ohio_2210(reviewed=True, line_1_taxes_paid=0, line_2_current_tax_liability=2500,
                                    line_3_prior_year_tax_liability=9000, withholding=2000)
        self.assertFalse(r["penalty_due"])
        self.assertEqual(r["17"], 0)

    def test_refusals(self):
        for kw, words in ((dict(reviewed=True, fiscal_year=True), "calendar-year"), (dict(reviewed=True, farmer_or_fisherman=True), "farmers"),
                          (dict(reviewed=True, line_2_current_tax_liability="-1"), "cannot be negative"), (dict(), "reviewed")):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                p2210.compute_ohio_2210(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class OhioPrintTests(unittest.TestCase):
    FILES = ("it4708-fi.pdf", "it-k1.pdf", "it-1041.pdf", "toledo-business.pdf", "cincinnati-business.pdf",
             "dayton-rb.pdf", "akron-business.pdf", "itsd2210-fi.pdf")

    def setUp(self):
        self.files = [REF / name for name in self.FILES]
        if not all(path.exists() for path in self.files):
            self.skipTest("official Ohio PDFs are not in this checkout (references/ is gitignored)")

    def test_maps_are_pinned_and_complete(self):
        pins = {row["sha256"] for row in json.loads((ROOT / "data" / "oh-2025-sources-sha256.json").read_text())["files"]}
        for key, count in (("OH-4708", 46), ("OH-TOLBIZ", 21), ("OH-CINBIZ", 23), ("OH-2210", 30), ("OH-1041", 55),
                           ("OH-ITK1", 20), ("OH-DAYBIZ", 14), ("OH-AKRBIZ", 12)):
            data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
            self.assertIn(data["sha256"], pins, key)
            self.assertEqual(len(data["lines"]), count, key)
            self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count, key)

    def _fill(self, form, key, result, *values):
        with ON:
            pdf, printed, missing = print_states.fill_set(form, self.files, result)
        self.assertEqual(missing, [], form)
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text, form)
        compact = "".join(text.split())
        for value in values:
            self.assertIn(value.replace(" ", ""), compact, (form, value))
        return printed

    def test_it_4708_prints(self):
        r = run(it4708.compute_it4708, line_24=100000, line_29=2000, line_39=2000, line_45aw=20, line_45ae=120,
                line_45bw=10, line_45be=10, line_46w=25, line_46e=100, line_47w=50, line_47e=100, line_11=100,
                line_13=5, line_14=1000, line_15=100, line_22=3)
        self._fill("OH IT 4708", "OH-4708", r, "102000", "45000", "1406", "1306", "211", "214")

    def test_it_k1_prints(self):
        r = it4708.compute_it_k1(reviewed=True, apportionment_ratio="0.5", line_1a_current_year_addback_total=1000,
                                 line_1b_prior_year_addback_total=400, line_2a_income_total=50000,
                                 line_2a_nonapportioned_ohio=100, line_2b_guaranteed_payments_total=2000)
        self._fill("OH IT K-1", "OH-ITK1", r, "500", "25100", "52600", "26400")

    def test_it_1041_prints(self):
        r = run(fid.compute_it1041, line_1=50000, line_24=1000, line_35=500, line_13=200)
        self._fill("OH IT 1041", "OH-1041", r, "1014", "50500", "814")

    def test_city_business_returns_print(self):
        cin = city.compute_cincinnati_business(reviewed=True, line_1_adjusted_federal_taxable_income=100000,
                                               schedule_x_income_taxes=2000, line_4a_nol_deduction=10000,
                                               line_9a_estimates_paid=500, apportion=True, schedule_y_wages_everywhere=100,
                                               schedule_y_wages_cincinnati=50, schedule_y_receipts_everywhere=200,
                                               schedule_y_receipts_cincinnati=100)
        self._fill("OH Cincinnati business", "OH-CINBIZ", cin, "828", "46000", "328")
        tol = city.compute_toledo_business(reviewed=True, line_x_income_federal=100000, schedule_x_add_income_taxes=2000,
                                           line_2_loss_carried_forward=5000, apportion=True,
                                           schedule_y_wages_everywhere=100, schedule_y_wages_toledo=50,
                                           schedule_y_receipts_everywhere=200, schedule_y_receipts_toledo=100)
        self._fill("OH Toledo business", "OH-TOLBIZ", tol, "48500", "1212.50", "97000")
        day = city.compute_dayton_business(reviewed=True, line_1_total_taxable_income=100000, schedule_x_add_income_taxes=2000,
                                           schedule_x_sub_intangible_income=1000, line_9_estimated_payments=300,
                                           line_12_penalty_interest=10)
        self._fill("OH Dayton R-B", "OH-DAYBIZ", day, "2525", "2235", "101000")
        akr = city.compute_akron_business(reviewed=True, worksheet_x_line_1_base_income=100000,
                                          worksheet_x_add_income_taxes=2000, line_6_estimated_payments=500)
        self._fill("OH Akron BR", "OH-AKRBIZ", akr, "2550", "2050", "102000")

    def test_2210_prints(self):
        r = p2210.compute_ohio_2210(reviewed=True, line_1_taxes_paid=3000, line_2_current_tax_liability=5000,
                                    line_3_prior_year_tax_liability=4500, withholding=2000, estimated_paid_a=0,
                                    estimated_paid_b=500, estimated_paid_c=1000, estimated_paid_d=1500)
        self._fill("OH IT/SD 2210", "OH-2210", r, "4500", "61", "625", "750", "875", "1000")


if __name__ == "__main__":
    unittest.main()
