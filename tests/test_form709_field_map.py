"""Form 709 page-1 Part II field map (draft). Source: references/federal/irs/2025/f709--2025.pdf.

Checks the structure of the positional draft: lines 1-19 each map to one distinct text field
(the amount column), in printed order. Does not verify the PDF itself.
"""
import unittest

from taxora.form709_field_map import PART2_LINE_TO_FIELD


class Form709FieldMapTests(unittest.TestCase):
    def test_lines_1_to_19_each_have_one_field(self):
        self.assertEqual(sorted(PART2_LINE_TO_FIELD, key=int), [str(i) for i in range(1, 20)])

    def test_fields_are_unique_and_in_printed_order(self):
        fields = [PART2_LINE_TO_FIELD[str(i)] for i in range(1, 20)]
        self.assertEqual(len(set(fields)), 19)
        nums = [int(f.split("f1_")[1].split("[")[0]) for f in fields]
        self.assertEqual(nums, sorted(nums))


if __name__ == "__main__":
    unittest.main()
