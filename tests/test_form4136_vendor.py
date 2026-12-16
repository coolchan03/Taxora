"""2025 registered ultimate-vendor Form 4136 lines 6-8 gate tests."""
from decimal import Decimal
from io import BytesIO
import unittest

from pypdf import PdfReader

from taxora.form4136_vendor import RULES, compute


def sale(line, *, sale_id=None, activity="1", gallons="100", cost="244.00",
         registration=None, use_type=None, buyer="Transit Agency", tin="123456789",
         sale_date="2025-06-30", supporting=True):
    prefix = RULES[line][2]
    if line in ("7b",):
        prefix = "UP"
    if line in ("8d", "8e") and use_type == "14":
        prefix = "UV"
    return dict(activity_index=activity, line=line, sale_id=sale_id or f"S-{line}-{use_type or 'x'}",
                gallons=gallons, cost=cost,
                registration=registration or f"{prefix}12345678", use_type=use_type,
                buyer_name=buyer, buyer_tin=tin, buyer_address="1 Main Street, Austin, TX 78701",
                sale_date=sale_date, supporting_document_reviewed=supporting)


class RegisteredVendorTests(unittest.TestCase):
    def test_all_2025_vendor_rates_and_crns_are_source_mapped(self):
        for line, (rate, crn, *_rest) in RULES.items():
            use_type = "9" if line == "8f" else ("1" if line in ("8d", "8e") else None)
            row = sale(line, sale_id="PAIR" if line == "8f" else None, use_type=use_type)
            rows = [row]
            if line == "8f":
                rows.insert(0, sale("8d", sale_id="PAIR", use_type="9"))
            claims = compute(rows, 1, reviewed=True)["activities"][0]
            self.assertEqual(claims[line]["rate"], rate)
            self.assertEqual(claims[line]["crn"], crn)
            if line != "8f":
                self.assertEqual(claims[line]["credit"], (Decimal("100") * rate).quantize(Decimal("0.01")))

    def test_government_buyer_statement_and_blocked_pump_statement_data(self):
        rows = [sale("6a"), sale("7a"), sale("7b")]
        result = compute(rows, 1, reviewed=True)
        self.assertTrue(any("TIN 123456789" in item and "line 6a" in item for item in result["statement"]))
        self.assertTrue(any("line 7a" in item and "gallons 100" in item for item in result["statement"]))
        self.assertTrue(any("line 7b" in item and "date 2025-06-30" in item
                            and "1 Main Street" in item for item in result["statement"]))

    def test_line8f_must_pair_exact_same_sale_and_type9_volume(self):
        base = sale("8d", sale_id="INV-1", use_type="9")
        lust = sale("8f", sale_id="INV-1", use_type="9")
        self.assertEqual(compute([base, lust], 1, reviewed=True)["total"], Decimal("24.40"))
        lust["gallons"] = "99"
        with self.assertRaisesRegex(ValueError, "same-sale"):
            compute([base, lust], 1, reviewed=True)
        with self.assertRaisesRegex(ValueError, "only for the additional line 8f"):
            compute([sale("6a", sale_id="DUP"), sale("6b", sale_id="DUP")], 1, reviewed=True)

    def test_invalid_registration_certificate_sale_period_and_use_type_fail_closed(self):
        cases = (
            (sale("6a", registration="UB12345678"), "UV registration"),
            (sale("6a", supporting=False), "buyer certificate"),
            (sale("6a", sale_date="2024-12-31"), "during 2025"),
            (sale("8e", use_type="2"), "allowed type-of-use"),
            (sale("7a", tin="123"), "requires the government buyer's nine-digit TIN"),
        )
        for row, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                compute([row], 1, reviewed=True)
        with self.assertRaisesRegex(ValueError, "Review registered ultimate-vendor sales"):
            compute([sale("6a")], 1, reviewed=False)
        with self.assertRaisesRegex(ValueError, "reference a listed Form 4136 activity"):
            compute([sale("6a", activity="2")], 1, reviewed=True)

    def test_registered_vendor_claims_print_on_form_and_activity_schedule(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.form4136 import compute as compute_form
        from taxora.hoa_pdf import review_pdf

        data = fuel_sample()
        claims = [sale("6a", gallons="100", cost="244.00"),
                  sale("6b", gallons="50", cost="122.00"),
                  sale("7a", gallons="50", cost="122.00"),
                  sale("7b", gallons="25", cost="60.00"),
                  sale("7c", gallons="25", cost="60.00"),
                  sale("8a", gallons="10", cost="24.40"),
                  sale("8b", gallons="10", cost="24.40"),
                  sale("8c", gallons="10", cost="24.40"),
                  sale("8d", sale_id="LUST-PAIR", gallons="20", cost="48.80", use_type="9"),
                  sale("8d", gallons="30", cost="73.20", use_type="14"),
                  sale("8e", gallons="10", cost="24.40", use_type="1"),
                  sale("8f", sale_id="LUST-PAIR", gallons="20", cost="48.80", use_type="9")]
        data["form_4136"]["ultimate_vendor_claims"] = claims
        data["form_4136"]["ultimate_vendor_sales_reviewed"] = True
        expected, _ = compute_form(data["form_4136"])
        data["inputs"]["fuel_credit"] = str(expected["total"])
        data["overpayment"] = dict(credit="0", refund=str(expected["total"] - Decimal("40.00")))
        pdf = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in pdf.get_fields().items()}
        self.assertEqual(fields["Form4136", "f2_84[0]"], "UB12345678, UV12345678")
        self.assertEqual(fields["Form4136", "f2_86[0]"], "100")
        self.assertEqual(fields["Form4136", "f2_93[0]"], "50")
        self.assertEqual(fields["Form4136", "f2_106[0]"], "18")
        self.assertEqual(fields["Form4136", "f2_107[0]"], "23")
        self.assertEqual(fields["Form4136", "f3_26[0]"], "See stmt")
        self.assertEqual(fields["Form4136", "f3_28[0]"], "50")
        self.assertEqual(fields["Form4136", "f3_44[0]"], "20")
        self.assertEqual(fields["Form4136A1", "f2_43[0]"], "100")
        self.assertEqual(fields["Form4136A1", "f2_76[0]"], "10")
        self.assertEqual(fields["Form4136A1", "f2_100[0]"], "50")
        statement_text = pdf.pages[-1].extract_text()
        self.assertIn("123456789", statement_text)
        self.assertIn("use type 14", statement_text)
        self.assertIn("address 1 Main Street", statement_text)


if __name__ == "__main__":
    unittest.main()
