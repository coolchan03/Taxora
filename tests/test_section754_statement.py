"""Section 754 election statement (synthetic)."""
import datetime
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.section754_statement import election_statement

D = datetime.date
BASE = dict(partnership_name="Sample Partners LLC", address="100 Example Way, Springfield, ST 00000",
            ein="00-0000001", tax_year_ends=D(2025, 12, 31), return_filed_on=D(2026, 9, 1),
            due_date_with_extensions=D(2026, 9, 15), election_already_in_effect=False)


class Election754(unittest.TestCase):
    def test_statement(self):
        r = election_statement(**BASE)
        self.assertTrue(r["timely"])
        self.assertIn("hereby elects under section 754 to apply the provisions of section 734(b) and section 743(b)",
                      r["statement"])
        self.assertIn("EIN 00-0000001", r["statement"])

    def test_late_existing_and_refusals(self):
        r = election_statement(**dict(BASE, return_filed_on=D(2026, 9, 16)))
        self.assertFalse(r["timely"])
        self.assertIsNone(r["statement"])
        self.assertIn("301.9100", r["note"])
        self.assertIsNone(election_statement(**dict(BASE, election_already_in_effect=True))["statement"])
        for kw in ({"ein": "000000001"}, {"partnership_name": " "}, {"tax_year_ends": "2025-12-31"}):
            with self.assertRaises(WorkpaperError):
                election_statement(**dict(BASE, **kw))


if __name__ == "__main__":
    unittest.main()
