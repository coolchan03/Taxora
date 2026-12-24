"""2025 HOA Form 8611 recapture, pinned IRS Rev. 12-2021."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from decimal import Decimal
import unittest

from pypdf import PdfReader

from taxora.hoa_form8611 import FORM, SOURCE, compute


def workpaper(**updates):
    data = dict(building_id="B-1", address="1 Test St", bin="TX-12345",
                placed_in_service="01/01/2020", prior_credits="3000",
                credits_from_basis_additions="300", recapture_year=5,
                prior_qualified_basis="100000", current_qualified_basis="70000",
                post_first_year_additions="10000", taxable_disposition=False,
                set_aside_breached=False, tax_exempt_bond=False, bond_issuer="",
                bond_issue_date="", bond_name="", bond_cusip="", prior_recapture="100",
                unused_credits="900", unused_basis_addition_credits="100", interest="30",
                interest_vintages=[],
                recapture_tax_year=2025,
                reviewed=True)
    data.update(updates)
    return data


class Form8611Tests(unittest.TestCase):
    def test_source_pin_and_hand_calculated_basis_decrease(self):
        self.assertEqual(sha256(FORM.read_bytes()).hexdigest(), SOURCE.sha256)
        result = compute(workpaper())
        # (3,000 - 300) * 33.3% = 899.10; (30,000 - 10,000)/100,000 = 20%.
        # Line 7 is 179.82 less prior recapture 100. Line 9=53.28, line 10=26.54,
        # line 12=56.54, line 13=846.72, so no current recapture tax and 790.18 remains.
        self.assertEqual([result["lines"][n] for n in (3, 5, 6, 7, 9, 10, 12, 13, 14, 15)],
                         list(map(Decimal, ("2700", "899.10", "0.200000", "79.82", "53.28",
                                            "26.54", "56.54", "846.72", "0", "790.18"))))

    def test_disposition_and_set_aside_breach_use_full_ratio_and_rate_by_year(self):
        disposed = compute(workpaper(taxable_disposition=True, prior_recapture="0",
                                     unused_credits="0", unused_basis_addition_credits="0",
                                     interest="0", recapture_year=12))
        self.assertEqual(disposed["lines"][4], Decimal("0.267"))
        self.assertEqual(disposed["lines"][6], Decimal("1.000000"))
        self.assertEqual(disposed["lines"][14], Decimal("720.90"))
        breached = compute(workpaper(set_aside_breached=True, prior_recapture="0",
                                     unused_credits="0", unused_basis_addition_credits="0",
                                     interest="0", recapture_year=15))
        self.assertEqual(breached["lines"][4], Decimal("0.067"))
        self.assertEqual(breached["lines"][6], Decimal("1.000000"))
        self.assertEqual(breached["lines"][14], Decimal("180.90"))

    def test_rejects_unreviewed_and_inconsistent_history(self):
        with self.assertRaises(ValueError):
            compute(workpaper(reviewed=False))
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            compute(workpaper(credits_from_basis_additions="3001"))
        with self.assertRaisesRegex(ValueError, "prior recapture"):
            compute(workpaper(prior_recapture="181"))
        with self.assertRaisesRegex(ValueError, "tax-exempt bond fields"):
            compute(workpaper(tax_exempt_bond=True))

    def test_line11_interest_is_computed_per_prior_year_with_daily_compounding(self):
        from decimal import Decimal, localcontext
        vintage = {"prior_year": 2023, "prior_return_due_date_year": 2024, "recapture_amount": "1000.00",
                   "prior_return_due_date": "2024-04-15",
                   "recapture_return_due_date": "2026-04-15", "filed_and_paid_date": "2026-10-01",
                   "rates": [
                       {"quarter_start": "2024-04-01", "annual_percent": "8", "ruling": "Rev. Rul. test"},
                       {"quarter_start": "2024-07-01", "annual_percent": "8", "ruling": "Rev. Rul. test"},
                       {"quarter_start": "2024-10-01", "annual_percent": "8", "ruling": "Rev. Rul. test"},
                       {"quarter_start": "2025-01-01", "annual_percent": "7", "ruling": "Rev. Rul. test"},
                       {"quarter_start": "2025-04-01", "annual_percent": "7", "ruling": "Rev. Rul. test"},
                       {"quarter_start": "2025-07-01", "annual_percent": "7", "ruling": "Rev. Rul. test"},
                       {"quarter_start": "2025-10-01", "annual_percent": "7", "ruling": "Rev. Rul. test"},
                       {"quarter_start": "2026-01-01", "annual_percent": "7", "ruling": "Rev. Rul. test"},
                       {"quarter_start": "2026-04-01", "annual_percent": "7", "ruling": "Rev. Rul. test"},
                   ], "source_id": "interest-2023", "reviewed": True}
        result = compute(workpaper(interest="0", interest_vintages=[vintage], recapture_tax_year=2026))
        from datetime import date, timedelta
        expected_rates = {row["quarter_start"]: Decimal(row["annual_percent"])
                          for row in vintage["rates"]}
        with localcontext() as context:
            context.prec = 50
            expected_balance = Decimal("1000.00")
            day = date(2024, 4, 15)
            end = date(2026, 4, 15)
            while day < end:
                day += timedelta(days=1)
                quarter = f"{day.year}-{((day.month - 1) // 3) * 3 + 1:02d}-01"
                year_days = 366 if day.year % 4 == 0 and (day.year % 100 != 0 or day.year % 400 == 0) else 365
                expected_balance *= 1 + expected_rates[quarter] / 100 / year_days
            expected_interest = (expected_balance - Decimal("1000.00")).quantize(Decimal("0.01"))
        self.assertEqual(result["lines"][11], expected_interest)
        self.assertEqual(result["interest_vintages"][0]["prior_year"], 2023)
        self.assertEqual(result["interest_vintages"][0]["end_date"], "2026-04-15")

    def test_form8611_pdf_fields_are_populated(self):
        from pypdf import PdfWriter
        writer = PdfWriter()
        from taxora.hoa_form8611 import append_pdf
        append_pdf(writer, {"name": "HOA", "ein": "00-0000000"}, compute(workpaper()))
        stream = BytesIO()
        writer.write(stream)
        reader = PdfReader(BytesIO(stream.getvalue()))
        fields = {key.rsplit(".", 1)[-1]: value.get("/V")
                  for key, value in reader.get_fields().items() if key.startswith("Form8611.")}
        self.assertEqual(len(reader.pages), 1)
        self.assertEqual(fields["f1_1[0]"], "HOA")
        self.assertEqual(fields["f1_15[0]"], "899.10")
        self.assertEqual(fields["f1_25[0]"], "0.00")

    def test_hoa_line22_and_review_pdf_use_computed_form8611(self):
        from tests.test_hoa_pdf import sample
        from taxora.hoa_pdf import prepare, review_pdf
        data = sample()
        data["inputs"]["credit_recapture"] = "79.82"
        data["form_8611"] = [workpaper(unused_credits="0", unused_basis_addition_credits="0",
                                       interest="0")]
        prepared = prepare(**data)
        self.assertEqual(prepared["notations"], ("LIHTC recapture 79.82",))
        self.assertIn("Form 8611", prepared["attachments"])
        reader = PdfReader(BytesIO(review_pdf(**data)))
        self.assertEqual(len(reader.pages), 3)
        fields = {key.rsplit(".", 1)[-1]: value.get("/V")
                  for key, value in reader.get_fields().items() if key.startswith("Form8611.")}
        self.assertEqual(fields["f1_25[0]"], "79.82")
        with self.assertRaisesRegex(ValueError, "Do not duplicate"):
            data["recapture_rows"] = [dict(kind="LIHTC", support_form="8611", amount="79.82",
                                           source_id="B-1", reviewed=True)]
            prepare(**data)

    def test_interest_vintage_schedule_is_printed_with_hoa_return(self):
        from tests.test_hoa_pdf import sample
        from taxora.hoa_pdf import review_pdf
        data = sample()
        interest_workpaper = workpaper(unused_credits="0", unused_basis_addition_credits="0",
                                       interest="0", interest_vintages=[{
            "prior_year": 2023, "prior_return_due_date_year": 2024, "recapture_amount": "1000",
            "prior_return_due_date": "2024-04-15", "recapture_return_due_date": "2025-04-15",
            "filed_and_paid_date": "2025-04-15", "rates": [
                {"quarter_start": "2024-04-01", "annual_percent": "8", "ruling": "Rev. Rul. test"},
                {"quarter_start": "2024-07-01", "annual_percent": "8", "ruling": "Rev. Rul. test"},
                {"quarter_start": "2024-10-01", "annual_percent": "8", "ruling": "Rev. Rul. test"},
                {"quarter_start": "2025-01-01", "annual_percent": "7", "ruling": "Rev. Rul. test"},
                {"quarter_start": "2025-04-01", "annual_percent": "7", "ruling": "Rev. Rul. test"}],
            "source_id": "interest-vintage-2023", "reviewed": True}])
        data["form_8611"] = [interest_workpaper]
        data["inputs"]["credit_recapture"] = str(compute(interest_workpaper)["lines"][14])
        reader = PdfReader(BytesIO(review_pdf(**data)))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        self.assertIn("Form 8611 line 11 - Daily compounded interest", text)
        self.assertIn("2023", text)
        self.assertIn("2024-04-15", text)
        self.assertIn("2025-04-15", text)


if __name__ == "__main__":
    unittest.main()
