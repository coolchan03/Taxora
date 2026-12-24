"""Schedule K vintages follow the 2018 IRS schedule and instructions still used for 2025."""
import unittest
from decimal import Decimal
from io import BytesIO

from pypdf import PdfReader, PdfWriter

from taxora.form1118_schedule_k import compute
from taxora.form1118_schedule_k_pdf import append_pdf
from tests.test_form1118 import empty_schedule_k, category, request


class Form1118ScheduleKTests(unittest.TestCase):
    def test_oldest_vintages_are_used_first_against_excess_limitation(self):
        data = empty_schedule_k()
        for year, value in ((2015, "25"), (2016, "50"), (2017, "60")):
            data["opening_vintages"][year - 2015]["amount"] = value
        result = compute(data, current_year_foreign_taxes="100", line11_limitation="200")
        self.assertEqual(result["line4"][2015], -25)
        self.assertEqual(result["line4"][2016], -50)
        self.assertEqual(result["line4"][2017], -25)
        self.assertEqual(result["line4_total"], -100)
        self.assertEqual(result["line8"][2015], 0)
        self.assertEqual(result["line8"][2016], 0)
        self.assertEqual(result["line8"][2017], 35)
        self.assertEqual(result["schedule_b_line5"], 100)
        self.assertEqual(result["line8_total"], 35)

    def test_tenth_preceding_vintage_expires_only_after_utilization(self):
        data = empty_schedule_k()
        data["opening_vintages"][0]["amount"] = "90"
        result = compute(data, current_year_foreign_taxes="0", line11_limitation="0")
        self.assertEqual(result["line4"][2015], 0)
        self.assertEqual(result["line5_expired"], 90)
        self.assertEqual(result["line5_total"], -90)
        self.assertEqual(result["line8_total"], 0)

    def test_current_excess_tax_carryback_and_remaining_carryforward_reconcile(self):
        data = empty_schedule_k()
        data["carryback_to_prior_year"] = dict(amount="25", prior_year_excess_limitation="40",
                                               source_id="prior-year-b-workpaper", reviewed=True)
        result = compute(data, current_year_foreign_taxes="150", line11_limitation="100")
        self.assertEqual(result["line6_total"], 50)
        self.assertEqual(result["line7_total"], -25)
        self.assertEqual(result["line8"][2025], 25)
        self.assertEqual(result["line8_total"], 25)

    def test_refuses_unreviewed_or_malformed_vintage_and_overlarge_carryback(self):
        data = empty_schedule_k()
        data["opening_vintages"][4]["reviewed"] = False
        with self.assertRaisesRegex(ValueError, "opening vintage rows"):
            compute(data, current_year_foreign_taxes="0", line11_limitation="0")
        data = empty_schedule_k()
        data["carryback_to_prior_year"] = dict(amount="51", prior_year_excess_limitation="50",
                                               source_id="prior-year-b-workpaper", reviewed=True)
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            compute(data, current_year_foreign_taxes="150", line11_limitation="100")

    def test_official_schedule_k_pdf_prints_vintages_totals_and_current_excess(self):
        data = empty_schedule_k()
        data["opening_vintages"][6]["amount"] = "75"
        ledger = compute(data, current_year_foreign_taxes="130", line11_limitation="175")
        writer = PdfWriter()
        append_pdf(writer, {"name": "Sample HOA", "ein": "12-3456789"}, ledger)
        output = BytesIO()
        writer.write(output)
        reader = PdfReader(BytesIO(output.getvalue()))
        self.assertEqual(len(reader.pages), 3)  # IRS form plus a line 8 vintage continuation
        text = "\n".join(page.extract_text() for page in reader.pages)
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("DRAFT - NOT FOR FILING", reader.pages[1].extract_text())
        self.assertIn("Sample HOA", text)
        self.assertIn("12-3456789", text)
        self.assertEqual(reader.get_fields(), None)  # the attached schedule is flattened
        self.assertIn("2021 vintage: 30.00", text)
        self.assertIn("-45.00", text)  # the vintage is used against excess limitation
        self.assertTrue(any("Foreign Tax Carryover Reconciliation" in page.extract_text()
                            for page in reader.pages))

    def test_schedule_k_pdf_prints_reviewed_adjustment_description(self):
        data = empty_schedule_k()
        data["adjustments"] = [dict(origin_year=2020, kind="audit", amount="1",
                                    source_id="adjustment-record", reviewed=True, description="Correction")]
        ledger = compute(data, current_year_foreign_taxes="0", line11_limitation="0")
        writer = PdfWriter()
        append_pdf(writer, {"name": "Sample HOA", "ein": "12-3456789"}, ledger)
        output = BytesIO()
        writer.write(output)
        text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(output.getvalue())).pages)
        self.assertIn("Correction", text)
        self.assertIn("1.00", text)

    def test_hoa_review_pdf_attaches_schedule_k_and_vintage_continuation(self):
        from taxora.form1118_schedule_a import DEDUCTION_COLUMNS, INCOME_COLUMNS
        from taxora.hoa_pdf import prepare, review_pdf
        from tests.test_hoa_pdf import credit_sample

        data = credit_sample()
        data["credit_rows"] = [row for row in data["credit_rows"] if row["form"] != "1118"]
        data["inputs"]["tax_credits"] = "200"
        data["inputs"]["estimated_payments"] = "5000"
        data["overpayment"] = {"credit": "0", "refund": "0"}
        income = dict.fromkeys(INCOME_COLUMNS, "0")
        income["sales"] = "50"
        data["credit_rows"] = [row for row in data["credit_rows"] if row["form"] != "1118"]
        schedule_k = empty_schedule_k("PAS")
        schedule_k["opening_vintages"][9]["amount"] = "250"
        form = request([category("PAS", schedule_a_line17="50", taxes_paid_accrued="10",
                                 carrybacks_carryovers="250", worldwide_taxable_income="500",
                                 schedule_k=schedule_k)], tax="2100")
        form["schedule_a_rows"][0]["income"] = income
        form["schedule_a_rows"][0]["source_id"] = "foreign-sales-ledger"
        data["form_1118"] = form
        data["inputs"]["tax_credits"] = "230"
        balance = Decimal(prepare(**data)["lines"]["line25"])
        data["overpayment"] = {"credit": "0", "refund": str(balance)} if balance > 0 else None
        reader = PdfReader(BytesIO(review_pdf(**data)))
        texts = [page.extract_text() or "" for page in reader.pages]
        self.assertTrue(any("Foreign Tax Carryover Reconciliation Schedule" in text for text in texts))
        self.assertTrue(any("DRAFT - NOT FOR FILING" in text for text in texts))
        self.assertTrue(any("2024 vintage: 50.00" in text for text in texts))


if __name__ == "__main__":
    unittest.main()
