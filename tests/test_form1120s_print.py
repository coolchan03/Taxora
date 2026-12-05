import unittest

from taxora import form1120s_print as p


class Page1CaptionTests(unittest.TestCase):
    def test_captions_are_printed_2025_text(self):
        caps = dict(p.PAGE1_LINES)
        self.assertEqual(caps["1a"], "Gross receipts or sales")
        self.assertEqual(caps["22"], "Ordinary business income (loss). Subtract line 21 from line 6")
        self.assertEqual(caps["26"], "Amount owed. If line 24z is smaller than the total of lines 23c and 25, enter amount owed")

    def test_no_invented_keys(self):
        keys = [k for k, _ in p.PAGE1_LINES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertNotIn("28b", keys)  # refund routing lines are not in scope


class RenderPage1Tests(unittest.TestCase):
    def test_renders_caption_and_value(self):
        text = p.render_page1({"22": "1234.5"}, tax_year=2025, entity_name="Synthetic Co", ein="00-0000000", fileable=True)
        self.assertIn("Ordinary business income (loss). Subtract line 21 from line 6", text)
        self.assertIn("1234.50", text)
        self.assertIn("MISSING", text)
        self.assertIn("incomplete", text)

    def test_draft_banner_when_not_fileable(self):
        text = p.render_page1({}, tax_year=2025, entity_name="Synthetic Co", ein="00-0000000", fileable=False)
        self.assertTrue(text.startswith("DRAFT"))

    def test_unknown_line_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_page1({"99": "1"}, tax_year=2025, entity_name="X", ein="00-0000000", fileable=True)

    def test_missing_caption_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_page1({"22": "1"}, tax_year=2025, entity_name="X", ein="00-0000000",
                           fileable=True, captions={"1a": "Gross receipts or sales"})


class K1PrintTests(unittest.TestCase):
    def test_k1_values_refused_without_verified_captions(self):
        # The K-1 caption table is empty until verified against the printed 2025 K-1.
        with self.assertRaises(p.PrintError):
            p.render_k1({"1": "100"}, shareholder="Synthetic Holder", tax_year=2025, entity_name="X", ein="00-0000000")

    def test_k1_renders_with_supplied_captions(self):
        caps = {"1": "Ordinary business income (loss)"}
        text = p.render_k1({"1": "100"}, shareholder="Synthetic Holder", tax_year=2025,
                           entity_name="X", ein="00-0000000", captions=caps)
        self.assertIn("Ordinary business income (loss)", text)
        self.assertIn("100.00", text)

    def test_k1_missing_caption_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({"2": "5"}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                        captions={"1": "Ordinary business income (loss)"})


class AttachmentTests(unittest.TestCase):
    def test_attachments_listed(self):
        text = p.render_page1({}, tax_year=2025, entity_name="X", ein="00-0000000", fileable=True,
                              attachments=["Form 1125-A", "Schedule K-1 (one per shareholder)"])
        self.assertIn("Attachments", text)
        self.assertIn("Form 1125-A", text)
        self.assertIn("Schedule K-1 (one per shareholder)", text)

    def test_blank_attachment_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_page1({}, tax_year=2025, entity_name="X", ein="00-0000000", fileable=True, attachments=[""])


if __name__ == "__main__":
    unittest.main()
