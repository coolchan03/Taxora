"""Attachment sequence gate (item 103). Synthetic data; catalog from the 2025 Form 1040 forms.

Sources: references/federal/irs/2025 f1040s1, f1040s1a, f1040s2, f1040s3, f1040sa, f1040sb,
f1040sc, f1040sd, f8949, f1040se, f1040sse, f1040s8 (printed "Attachment Sequence No." values).
"""
import unittest

from taxora.attachment_sequence import CATALOG_ORDER, validate_attachment_sequence
from taxora.form1040_print import ATTACHMENT_TITLES

PRINTED_SEQUENCE_NO = {"Schedule 1": "01", "Schedule 1-A": "1A", "Schedule 2": "02", "Schedule 3": "03",
    "Schedule A": "07", "Schedule B": "08", "Schedule C": "09", "Schedule D": "12", "Form 8949": "12A",
    "Schedule E": "13", "Schedule SE": "17", "Schedule 8812": "47"}


class AttachmentSequenceTests(unittest.TestCase):
    def test_catalog_codes_match_printed_sequence_numbers(self):
        self.assertEqual({k: ATTACHMENT_TITLES[k][0] for k in PRINTED_SEQUENCE_NO}, PRINTED_SEQUENCE_NO)
        self.assertEqual(CATALOG_ORDER, list(ATTACHMENT_TITLES))

    def test_unique_nonnegative_in_catalog_order_passes(self):
        validate_attachment_sequence([
            {"sequence": 0, "name": "Schedule 1"},
            {"sequence": 1, "name": "Schedule 2"},
            {"sequence": 2, "name": "Schedule D"},
            {"sequence": 3, "name": "Form 8949"},
        ])

    def test_duplicate_sequence_refused(self):
        with self.assertRaises(ValueError):
            validate_attachment_sequence([{"sequence": 1}, {"sequence": 1}])

    def test_negative_or_non_integer_refused(self):
        with self.assertRaises(ValueError):
            validate_attachment_sequence([{"sequence": -1}])
        with self.assertRaises(ValueError):
            validate_attachment_sequence([{"sequence": True}])

    def test_out_of_catalog_order_refused(self):
        with self.assertRaises(ValueError):
            validate_attachment_sequence([
                {"sequence": 0, "name": "Schedule D"},
                {"sequence": 1, "name": "Schedule 1"},
            ])

    def test_unknown_named_attachment_refused(self):
        with self.assertRaises(ValueError):
            validate_attachment_sequence([{"sequence": 0, "name": "Schedule Z"}])


if __name__ == "__main__":
    unittest.main()
