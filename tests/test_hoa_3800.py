"""references/federal/irs/2025/f3800--2025.pdf pp. 1–4 and i3800--2025.pdf pp. 6–10."""
from io import BytesIO
import unittest
from pypdf import PdfReader

from taxora.hoa_3800 import compute
from taxora.hoa_pdf import review_pdf, review_text
from tests.test_hoa_pdf import credit_sample, sample


def row(line, amount, applied):
    return dict(line=line, amount=str(amount), applied=str(applied), reviewed=True)


def election_sample():
    data = sample()
    data["inputs"].update(tax_credits="240", elective_payment="160", estimated_payments="0")
    data["credit_rows"] = [dict(form="3800", amount="240", source_id="GBC", reviewed=True)]
    data["form_3800"] = [dict(row("4a", 400, 240), registration="TEST12345678")]
    data["overpayment"] = dict(credit="0", refund="160")
    return data


class BusinessCreditTests(unittest.TestCase):
    def test_multiple_facilities_and_continuation(self):
        # references/federal/irs/2025/f3800--2025.pdf pp. 4, 8 and i3800--2025.pdf pp. 9, 12.
        # 16 facilities x 25 = 400. Applied 16 x 15 = 240, leaving 160.
        data = election_sample()
        data["form_3800"] = [dict(row("4a", 25, 15), registration=f"TEST{i:08d}")
                             for i in range(16, 0, -1)]
        reader = PdfReader(BytesIO(review_pdf(**data)))
        values = {(k.split(".")[0], k.split(".")[-1]): v.get("/V") for k, v in reader.get_fields().items()}
        for key, expected in ((11, "16"), (12, "TEST00000016"), (18, "400.00"),
                              (19, "240.00"), (20, "160.00")):
            self.assertEqual(values["Form3800", f"f4_{key}[0]"], expected)
        for n in range(16):
            prefix = "Form3800" if n < 15 else "Form3800PartV2"
            upper, lower = 10 * (n % 15), 150 + 8 * (n % 15)
            for key, expected in ((upper + 1, "4a"), (upper + 2, f"TEST{16-n:08d}"),
                                  (upper + 9, "25.00"), (lower + 3, "25.00"),
                                  (lower + 6, "15.00"), (lower + 7, "10.00")):
                self.assertEqual(values[prefix, f"f8_{key}[0]"], expected)

    def test_facility_overclaim_cannot_hide_in_aggregate(self):
        rows = [dict(row("1v", 100, 101), registration="TEST00000001"),
                dict(row("1v", 300, 139), registration="TEST00000002")]
        with self.assertRaisesRegex(ValueError, "facility"):
            compute(rows, "240", 0, 240, elective_payment="160")

    def test_election_pdf_and_refund(self):
        # references/federal/irs/2025/i3800--2025.pdf pp. 9–11, i1120h--2025.pdf p. 7.
        # $400 gross election - $240 against tax leaves $160 net, all refundable.
        data = election_sample()
        review = review_text(**data)
        self.assertIn("Attach Form 3468", str(review["open_items"]))
        self.assertNotIn("unused business credit", review["text"])
        self.assertEqual(review["lines"]["25"], "160.00")
        pdf = PdfReader(BytesIO(review_pdf(**data)))
        values = {(k.split(".")[0], k.split(".")[-1]): v.get("/V") for k, v in pdf.get_fields().items()}
        for field in (44, 45, 47, 49):
            self.assertEqual(values["topmostSubform[0]", f"f1_{field}[0]"], "160.00")
        self.assertEqual(values["Form3800", "f4_12[0]"], "TEST12345678")
        for field, amount in ((18, 400), (19, 240), (20, 160), (168, 400), (169, 240), (170, 160)):
            self.assertEqual(values["Form3800", f"f4_{field}[0]"], f"{amount}.00")
        data["inputs"]["elective_payment"] = "400"
        with self.assertRaisesRegex(ValueError, "23f"):
            review_pdf(**data)

    def test_election_registration_and_allocation(self):
        for line in ("1d", "1v", "4a"):
            item = dict(row(line, 400, 0), registration="TEST12345678")
            pages, forms, unused = compute([item], "0", 0, 0, elective_payment="400")
            self.assertEqual((forms, unused, pages[3][170]), (["Form 3468"], 0, 400))
            for bad in ("", "123", "TEST1234567!", "1234567890123"):
                with self.assertRaisesRegex(ValueError, "registration"):
                    compute([dict(item, registration=bad)], "0", 0, 0)
        with self.assertRaisesRegex(ValueError, "registration"):
            compute([item, dict(item, line="1v")], "0", 0, 0)
        with self.assertRaisesRegex(ValueError, "aggregate"):
            compute([dict(item, applied="100"), row("4b", 100, 0)], "100", 0, 100,
                    elective_payment="300")

    def test_limit_and_class_order(self):
        # 31000 - 1000 FTC = 30000. 25% of 5000 = 1250. 28750 available.
        rows = [row("1e", 28000, 28000), row("3", 500, 500), row("4b", 800, 250)]
        pages, forms, unused = compute(rows, "31000", 1000, 28750)
        self.assertEqual((pages[0][18], pages[1][9], pages[1][20]), ("1250.00", "500.00", "250.00"))
        self.assertEqual(unused, 550)
        self.assertEqual(forms, ["Form 5884", "Form 8826", "Form 8844"])
        rows[1]["applied"] = "400"
        rows[2]["applied"] = "350"
        with self.assertRaisesRegex(ValueError, "line 3 applied"):
            compute(rows, "31000", 1000, 28750)

    def test_attachment(self):
        data = credit_sample()
        data["form_3800"] = [row("1e", 12, 12), row("4b", 8, 8)]
        # Line 20 tax 240 less FTC 10 leaves 230, allowing the full 12 + 8.
        review = review_text(**data)
        self.assertNotIn("Attach Form 3800", str(review["open_items"]))
        self.assertIn("Attach Form 8826", str(review["open_items"]))
        self.assertFalse(review["ready_for_review"])
        reader = PdfReader(BytesIO(review_pdf(**data)))
        self.assertEqual(len(reader.pages), 11)
        fields = {k.split(".")[-1]: v.get("/V") for k, v in reader.get_fields().items()
                  if k.startswith("Form3800.")}
        for name, amount in {"f1_16":230, "f1_22":12, "f2_21":20, "f3_45":12,
                             "f4_25":8, "f4_169":20}.items():
            self.assertEqual(fields[name + "[0]"], f"{amount}.00")

    def test_invalid_detail(self):
        item = row("1e", 20, 20)
        for rows in ([item, item], [dict(item, reviewed=False)], [dict(item, line="1a")],
                     [row("1e", 21, 21)], [row("1e", 20, 22)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                compute(rows, "240", 10, 20)
