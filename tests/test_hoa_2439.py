"""references/federal/irs/2025/i8949--2025.pdf p.5, f1120sd--2025.pdf line 10,
i1120h--2025.pdf p.7 line 23d, f2439--2021-11.pdf shareholder instructions.
"""
from io import BytesIO
import unittest
from pypdf import PdfReader, PdfWriter

from taxora import form2439
from taxora.hoa_pdf import FORM, review_pdf, review_text
from tests.test_hoa_pdf import sample


def fund_sample():
    data = sample()
    data["inputs"].update(interest="900", capital_gain="100", capital_gain_credit="21")
    data["items"][1]["amount"] = "900"
    data["items"].append(dict(label="Synthetic fund", amount="100", category="fund_gain"))
    doc = PdfWriter()
    doc.append(PdfReader(FORM.parent / "f2439--2021-11.pdf"), pages=[2])
    doc.update_page_form_field_values(doc.pages[0], {"f1_10[0]":"100.00", "f1_14[0]":"21.00",
        "f1_1[0]":"25", "f1_6[0]":"Synthetic Fund", "f1_7[0]":"00-1111111",
        "f1_8[0]":data["identity"]["ein"], "f1_9[0]":"Synthetic HOA"}, auto_regenerate=False)
    buffer = BytesIO()
    doc.write(buffer)
    data["form_2439"] = [dict(gain="100", tax="21", box="F", ein=data["identity"]["ein"],
                              reviewed=True, copy=form2439.capture_copy(buffer.getvalue(), 1))]
    return data


class FundTests(unittest.TestCase):
    def test_saved_copy_and_loss_offset(self):
        from taxora.ui_session import ReturnSession
        from tests.test_ui_session import snapshot
        data = fund_sample()
        data["form_2439"][0]["box"] = "L"
        data["schedule_d"] = dict(direct_only=True, short_proceeds="100", short_basis="150",
                                  long_proceeds="0", long_basis="0", distributions="0")
        data["inputs"]["capital_gain"] = "50"
        base = dict(inputs=data["inputs"], form="1120-H")
        session = ReturnSession()
        session.load("synthetic.taxora", 2025, "1120-H", snapshot(base, year=2025))
        session.set_hoa_review(data)
        saved = snapshot(session.begin_save().data, 2, 2025)
        reopened = ReturnSession()
        reopened.load("synthetic.taxora", 2025, "1120-H", saved)
        pdf = PdfReader(BytesIO(reopened.hoa_pdf()))
        self.assertTrue(pdf.pages[-1].images)
        self.assertTrue(any(key.startswith("Form8949L1.") for key in pdf.get_fields()))
        # (950 - 100 - 100) x 30% - 221 = 4.
        self.assertEqual(pdf.get_form_text_fields()["f1_46[0]"], "4.00")

    def test_full_return(self):
        data = fund_sample()
        # (1000 - 100 - 100) x 30% - 200 - 21 = 19. Basis increases by 100 - 21.
        result = review_text(**data)
        self.assertEqual(result["lines"]["24"], "19.00")
        self.assertIn("basis increase 79.00", result["text"])
        pdf = PdfReader(BytesIO(review_pdf(**data)))
        self.assertEqual(len(pdf.pages), 4)
        values = {(k.split(".")[0], k.split(".")[-1]): v.get("/V") for k, v in pdf.get_fields().items()}
        self.assertEqual(values["topmostSubform[0]", "f1_42[0]"], "21.00")
        self.assertEqual(values["ScheduleD", "f1_36[0]"], "100.00")
        self.assertEqual(values["Form8949F1", "f2_03[0]"], "From Form 2439")
        self.assertEqual(values["Form8949F1", "f2_10[0]"], "100.00")
        self.assertEqual(values["Form8949F1", "f2_95[0]"], "100.00")
        self.assertEqual(values["Form8949F1", "c2_1[2]"], "/3")
        self.assertTrue(pdf.pages[-1].images)

    def test_invalid_notices(self):
        data = fund_sample()
        original = data["form_2439"][0]
        for changes in (dict(reviewed=False), dict(box="D"), dict(ein="00-9999999"),
                        dict(copy="broken"), dict(tax="22"), dict(gain="99")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                review_text(**dict(data, form_2439=[dict(original, **changes)]))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            review_pdf(**dict(data, form_2439=[original, original]))
        with self.assertRaises(ValueError):
            form2439.capture_copy(b"not a PDF", 1)
