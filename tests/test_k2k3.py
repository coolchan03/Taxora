import unittest
from taxora.k2k3 import caption, validate_items, CAPTIONS
from taxora.individual_payroll import WorkpaperError

def item(**kw):
    base = dict(form="K-2", part="II", line="1", amount="100.00", source="us", country_code="", category="")
    base.update(kw)
    return base

class K2K3CaptionTests(unittest.TestCase):
    def test_k2_part_i_captions_cover_printed_items_1_to_13(self):
        self.assertEqual(caption("K-2", "I", "1"), "Gain on personal property sale")
        self.assertEqual(caption("K-2", "I", "6"), "Section 267A disallowed deduction")
        self.assertEqual(caption("K-2", "I", "13"), "Other international items")

    def test_k3_part_i_includes_form_8865_line_12(self):
        self.assertEqual(caption("K-3", "I", "12"), "Form 8865 information")

    def test_k2_part_ii_gross_income_and_deduction_lines(self):
        self.assertEqual(caption("K-2", "II", "1"), "Sales")
        self.assertEqual(caption("K-2", "II", "24"), "Total gross income (combine lines 1")
        self.assertEqual(caption("K-2", "II", "55"), "Net income (loss) (subtract line 54")

    def test_k3_part_ii_matches_k2_part_ii_line_numbering(self):
        self.assertEqual(caption("K-3", "II", "32"), caption("K-2", "II", "32"))

    def test_k3_part_iii_direct_taxes_line(self):
        self.assertEqual(caption("K-3", "III", "1"), "Direct (section 901 or 903)")

    def test_unknown_part_or_line_is_refused(self):
        with self.assertRaises(WorkpaperError):
            caption("K-2", "III", "1")  # K-2 Part III is not pinned here
        with self.assertRaises(WorkpaperError):
            caption("K-2", "I", "14")
        with self.assertRaises(WorkpaperError):
            caption("K-1", "I", "1")

    def test_captions_table_is_read_only_data(self):
        self.assertIn(("K-2", "I"), CAPTIONS)
        self.assertIn(("K-3", "II"), CAPTIONS)


class K2K3ValidationTests(unittest.TestCase):
    def test_us_source_item_needs_no_country_or_category(self):
        out = validate_items([item(source="us")])
        self.assertEqual(out[0]["amount"], "100.00")

    def test_foreign_item_without_country_code_is_refused(self):
        with self.assertRaises(WorkpaperError):
            validate_items([item(source="foreign", category="general")])

    def test_foreign_item_without_category_is_refused(self):
        with self.assertRaises(WorkpaperError):
            validate_items([item(source="foreign", country_code="XX")])

    def test_foreign_item_with_blank_values_is_refused(self):
        with self.assertRaises(WorkpaperError):
            validate_items([item(source="foreign", country_code="  ", category="general")])

    def test_country_code_must_be_two_uppercase_letters(self):
        with self.assertRaises(WorkpaperError):
            validate_items([item(source="foreign", country_code="xx", category="general")])
        with self.assertRaises(WorkpaperError):
            validate_items([item(source="foreign", country_code="XXX", category="general")])

    def test_category_must_be_a_printed_category(self):
        with self.assertRaises(WorkpaperError):
            validate_items([item(source="foreign", country_code="XX", category="misc")])

    def test_complete_foreign_item_is_accepted_and_normalized(self):
        out = validate_items([item(form="K-3", part="II", line="2", amount="-12.5",
                                   source="foreign", country_code="AA",
                                   category="passive category income")])
        self.assertEqual(out[0]["amount"], "-12.50")
        self.assertEqual(out[0]["country_code"], "AA")

    def test_unknown_line_is_refused_even_for_us_items(self):
        with self.assertRaises(WorkpaperError):
            validate_items([item(form="K-2", part="I", line="99")])

    def test_bad_amount_is_refused(self):
        with self.assertRaises(WorkpaperError):
            validate_items([item(amount="1,000")])

    def test_one_bad_item_refuses_the_whole_batch(self):
        with self.assertRaises(WorkpaperError):
            validate_items([item(), item(source="foreign", category="general")])

    def test_no_foreign_tax_credit_is_computed(self):
        out = validate_items([item(form="K-3", part="III", line="1", amount="50.00",
                                   source="foreign", country_code="AA",
                                   category="general category income")])
        self.assertEqual(set(out[0]), {"form", "part", "line", "amount", "source",
                                       "country_code", "category"})


if __name__ == "__main__":
    unittest.main()
