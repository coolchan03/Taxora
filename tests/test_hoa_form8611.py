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


if __name__ == "__main__":
    unittest.main()
