"""references/federal/irs/2025/f3800--2025.pdf pp. 1–4 and i3800--2025.pdf pp. 6–10."""
from io import BytesIO
import unittest
from pypdf import PdfReader

from taxora.hoa_3800 import compute
from taxora.hoa_pdf import review_pdf, review_text
from tests.test_hoa_pdf import credit_sample


def row(line, amount, applied):
    return dict(line=line, amount=str(amount), applied=str(applied), reviewed=True)


class BusinessCreditTests(unittest.TestCase):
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
