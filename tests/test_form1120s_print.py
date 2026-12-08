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


    def test_page_one_totals_reconcile_when_components_are_present(self):
        lines = {"1a": "100.00", "1b": "5.00", "1c": "95.00", "2": "10.00",
                 "3": "85.00", "4": "0.00", "5": "5.00", "6": "90.00",
                 **{str(n): "0.00" for n in range(7, 21)}, "21": "0.00", "22": "90.00",
                 "23a": "0.00", "23b": "0.00", "23c": "0.00",
                 "24a": "100.00", "24b": "0.00", "24c": "0.00", "24d": "0.00",
                 "24z": "100.00", "25": "0.00", "26": "0.00", "27": "99.00"}
        with self.assertRaises(p.PrintError) as ctx:
            p.render_page1(lines, tax_year=2025, entity_name="X", ein="00-0000000", fileable=True)
        self.assertIn("27", str(ctx.exception))


class K1PrintTests(unittest.TestCase):
    def test_k1_values_refused_with_empty_caption_table(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({"1": "100"}, shareholder="Synthetic Holder", tax_year=2025,
                        entity_name="X", ein="00-0000000", captions={})

    def test_k1_renders_with_verified_printed_captions(self):
        text = p.render_k1({"1": "100"}, shareholder="Synthetic Holder", tax_year=2025,
                           entity_name="X", ein="00-0000000")
        self.assertIn("Ordinary business income (loss)", text)
        self.assertIn("100.00", text)

    def test_k1_verified_table_covers_boxes_1_to_13_and_codes_15_16(self):
        keys = [k for k, _ in p.K1_LINES]
        self.assertEqual(keys[:16], ["1", "2", "3", "4", "5a", "5b", "6", "7", "8a", "8b", "8c",
                                     "9", "10", "11", "12", "13"])
        self.assertEqual(len(keys), 61)

    def test_k1_box17_codes_have_printed_captions(self):
        caps = dict(p.K1_LINES)
        self.assertEqual(caps["17A"], "Investment income")
        self.assertEqual(caps["17V"], "Section 199A information")
        self.assertEqual(caps["17BA"], "Domestic research or experimental expenditures")
        self.assertEqual(caps["17ZZ"], "Other")

    def test_k1_box17_codes_exclude_reserved_letters(self):
        keys = [k for k, _ in p.K1_LINES if k.startswith("17")]
        for reserved in ("17S", "17T", "17W", "17X", "17Y", "17Z", "17AD", "17AE", "17AF", "17AG",
                         "17AH", "17AI", "17AK", "17AL", "17AM", "17AO", "17AQ", "17AR", "17AX",
                         "17AY", "17AZ", "17BB", "17BC", "17BD"):
            self.assertNotIn(reserved, keys)
        self.assertEqual(len(keys), 33)

    def test_k1_box17_code_renders_with_amount(self):
        text = p.render_k1({"17ZZ": "7.5"}, shareholder="S", tax_year=2025,
                           entity_name="X", ein="00-0000000")
        self.assertIn("Other", text)
        self.assertIn("7.50", text)

    def test_k1_box13_credit_codes_render_with_printed_captions(self):
        text = p.render_k1({"13A": "10", "13BC": "2"}, shareholder="S", tax_year=2025,
                           entity_name="X", ein="00-0000000")
        self.assertIn("Zero-emission nuclear power production credit", text)
        self.assertIn("Eligible credits from transferor(s) under section 6418", text)
        self.assertIn("10.00", text)

    def test_k1_box10_other_income_codes_render_with_printed_captions(self):
        text = p.render_k1({"10A": "10", "10ZZ": "2"}, shareholder="S", tax_year=2025,
                           entity_name="X", ein="00-0000000")
        self.assertIn("Other portfolio income (loss)", text)
        self.assertIn("Other income (loss)", text)

    def test_k1_box12_deduction_codes_render_with_printed_captions(self):
        text = p.render_k1({"12A": "10", "12ZZ": "2"}, shareholder="S", tax_year=2025,
                           entity_name="X", ein="00-0000000")
        self.assertIn("Cash contributions (60%)", text)
        self.assertIn("Other deductions", text)

    def test_k1_box15_and_16_code_rows_render_with_printed_captions(self):
        text = p.render_k1({"15A": "10", "16E": "2"}, shareholder="S", tax_year=2025,
                           entity_name="X", ein="00-0000000")
        self.assertIn("Post-1986 depreciation adjustment", text)
        self.assertIn("Repayment of loans from shareholders", text)
        self.assertIn("10.00", text)

    def test_k1_box15_and_16_codes_are_exactly_a_to_f(self):
        keys = [k for k, _ in p.K1_LINES]
        self.assertEqual([k for k in keys if k.startswith("15")], [f"15{c}" for c in "ABCDEF"])
        self.assertEqual([k for k in keys if k.startswith("16")], [f"16{c}" for c in "ABCDEF"])

    def test_k1_code_or_checkbox_box_refused(self):
        # Boxes 14 through 19 need codes, checkboxes or statements; not built, so refused.
        with self.assertRaises(p.PrintError):
            p.render_k1({"15": "5"}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000")

    def test_k1_missing_caption_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({"2": "5"}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                        captions={"1": "Ordinary business income (loss)"})


class K1CheckboxTests(unittest.TestCase):
    def test_checkbox_captions_are_printed_2025_text(self):
        self.assertEqual(dict(p.K1_CHECKBOXES)["14"], "Schedule K-3 is attached if checked")
        self.assertEqual(dict(p.K1_CHECKBOXES)["18"], "More than one activity for at-risk purposes*")
        self.assertEqual(dict(p.K1_CHECKBOXES)["19"], "More than one activity for passive activity purposes*")

    def test_checkbox_states_render_x_or_blank(self):
        text = p.render_k1({}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                           checkboxes={"14": True, "18": False, "19": None})
        self.assertIn("[X]", text)
        self.assertIn("[ ]", text)
        self.assertIn("MISSING", text)
        self.assertIn("* See attached statement", text)

    def test_unknown_checkbox_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                        checkboxes={"20": True})

    def test_non_bool_checkbox_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                        checkboxes={"14": "yes"})

    def test_box14_amount_still_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({"14": "5"}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000")

    def test_no_checkbox_block_when_not_supplied(self):
        text = p.render_k1({"1": "1"}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000")
        self.assertNotIn("[X]", text)
        self.assertNotIn("* See attached", text)


class AttachmentTests(unittest.TestCase):
    def test_attachments_listed(self):
        text = p.render_page1({}, tax_year=2025, entity_name="X", ein="00-0000000", fileable=True,
                              attachments=["Form 1125-A", "Schedule K-1 (one per shareholder)"])
        self.assertIn("Attachments", text)
        self.assertIn("Form 1125-A", text)
        self.assertIn("Schedule K-1 (one per shareholder)", text)

    def test_k1_attachments_listed(self):
        text = p.render_k1({"1": "1"}, shareholder="S", tax_year=2025,
                           entity_name="X", ein="00-0000000", attachments=["Form 7203"])
        self.assertIn("Attachments", text)
        self.assertIn("Form 7203", text)

    def test_duplicate_attachment_entry_is_refused(self):
        with self.assertRaises(p.PrintError) as ctx:
            p.render_page1({}, tax_year=2025, entity_name="X", ein="00-0000000",
                           fileable=True, attachments=["Form 7203", "Form 7203"])
        self.assertIn("Duplicate attachment", str(ctx.exception))

    def test_blank_attachment_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_page1({}, tax_year=2025, entity_name="X", ein="00-0000000", fileable=True, attachments=[""])


if __name__ == "__main__":
    unittest.main()
