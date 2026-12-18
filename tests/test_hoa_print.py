"""Printed summary tests for Form 1120-H (2025). Synthetic values only."""
import unittest

from taxora.hoa_print import LINES, render


def full(**changes):
    values = {key: "0.00" for key, _ in LINES}
    values.update(changes)
    return values


class PrintTests(unittest.TestCase):
    def test_every_printed_line_appears_once_in_order(self):
        text = render(full(), tax_year=2025, entity_name="Synthetic HOA", ein="00-0000000", fileable=True)
        positions = [text.index(f"{key:>4}  ") for key, _ in LINES]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(len(positions), len(LINES))

    def test_missing_line_prints_missing_not_zero(self):
        values = full()
        del values["22"]
        text = render(values, tax_year=2025, entity_name="Synthetic HOA", ein="00-0000000", fileable=True)
        line22 = [l for l in text.splitlines() if l.startswith("  22 ")][0]
        self.assertIn("MISSING", line22)
        self.assertIn("One or more lines are MISSING", text)

    def test_values_are_exact_money(self):
        text = render(full(**{"8": "1000.10", "24": "242.96"}), tax_year=2025,
                      entity_name="Synthetic HOA", ein="00-0000000", fileable=True)
        self.assertIn("1000.10", text)
        self.assertIn("242.96", text)

    def test_draft_banner_when_not_fileable(self):
        text = render(full(), tax_year=2025, entity_name="Synthetic HOA", ein="00-0000000", fileable=False)
        self.assertTrue(text.startswith("DRAFT - NOT FOR FILING"))

    def test_no_banner_when_fileable(self):
        text = render(full(), tax_year=2025, entity_name="Synthetic HOA", ein="00-0000000", fileable=True)
        self.assertFalse(text.startswith("DRAFT"))

    def test_labels_match_the_printed_form(self):
        labels = dict(LINES)
        self.assertEqual(labels["22"], "Total tax. Subtract line 21 from line 20")
        self.assertEqual(labels["25"], "Overpayment. Subtract line 22 from line 23g")


if __name__ == "__main__":
    unittest.main()
