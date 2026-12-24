"""Form 4136 (2024) column (d) and line 17 (taxora/form4136_2024.py).

Sources: f4136--2024.pdf rates and CRNs; i4136--2024.pdf allowable types of use, the type of use 5
claim rates (line 11, line 14a), line 13c taxed at $.244, the registration and certificate items and
the Form 720 Schedule C first-claim rule for lines 10 and 12. Figures are synthetic and hand-checked.
"""
import unittest
from decimal import Decimal as D

from taxora.diagnostics import DiagnosticError
from taxora.form4136_2024 import compute


def claim(*rows, **kw):
    q = {"reviewed": True, "rows": list(rows)}
    q.update(kw)
    return q


class Form4136Of2024(unittest.TestCase):
    def test_rows_rates_and_total(self):
        r = compute(claim({"row": "1b", "gallons": "500"},                      # 500 x .183 = 91.50
                          {"row": "3a", "gallons": "1000", "use_type": "8"},    # 1,000 x .243 = 243.00
                          {"row": "3a", "gallons": "200", "use_type": "2"},     # 200 x .243 = 48.60
                          {"row": "11c", "gallons": "300.5", "use_type": "5"},  # bus rate 300.5 x .109 = 32.75
                          {"row": "14a", "gallons": "100", "use_type": "5"}))   # bus rate 100 x .124 = 12.40
        self.assertEqual([x["credit"] for x in r["rows"]],
                         [D("91.50"), D("243.00"), D("48.60"), D("32.75"), D("12.40")])
        self.assertEqual(r["lines"]["3"], D("291.60"))
        self.assertEqual(r["17"], D("428.25"))
        self.assertEqual(r["rows"][3]["crn"], "421")
        self.assertTrue(any("Bus" in s for s in r["statements"]))

    def test_registered_lines_and_line_10_rules(self):
        line12 = {"row": "12c", "gallons": "1000"}              # 1,000 GGE x .50 = 500.00
        with self.assertRaisesRegex(DiagnosticError, "registration number"):
            compute(claim(line12, form720_claimed_first=True))
        with self.assertRaisesRegex(DiagnosticError, "Form 720, Schedule C"):
            compute(claim(line12, registration_numbers={"12": "AL-000000"}))
        r = compute(claim(line12, registration_numbers={"12": "AL-000000"}, form720_claimed_first=True))
        self.assertEqual(r["17"], D("500.00"))
        mix = {"row": "10a", "gallons": "250"}                  # 250 x 1.00 = 250.00
        with self.assertRaisesRegex(DiagnosticError, "certificates"):
            compute(claim(mix, registration_numbers={"10": "AB-000000"}, form720_claimed_first=True))
        r = compute(claim(mix, registration_numbers={"10": "AB-000000"}, form720_claimed_first=True,
                          certificates_attached=True))
        self.assertEqual(r["17"], D("250.00"))
        with self.assertRaisesRegex(DiagnosticError, "no claim"):
            compute(claim({"row": "1a", "gallons": "1"}, registration_numbers={"6": "UV-1"}))

    def test_line_13c_taxed_at_244(self):
        regs = {"13": "CC-000000"}
        r = compute(claim({"row": "13c", "gallons": "1000"}, registration_numbers=regs))
        self.assertEqual(r["17"], D("218.00"))
        r = compute(claim({"row": "13c", "gallons": "1000", "taxed_at_244": True}, registration_numbers=regs))
        self.assertEqual(r["17"], D("243.00"))

    def test_refusals(self):
        for rows, msg in (([{"row": "3a", "gallons": "10"}], "type of use"),
                          ([{"row": "3a", "gallons": "10", "use_type": "1"}], "type of use"),
                          ([{"row": "1a", "gallons": "10", "use_type": "2"}], "no type of use"),
                          ([{"row": "10d", "gallons": "10"}], "SAF"),
                          ([{"row": "12d", "gallons": "10"}], "reserved"),
                          ([{"row": "17", "gallons": "10"}], "not a 2024"),
                          ([{"row": "1a", "gallons": "0"}], "positive"),
                          ([{"row": "1a", "gallons": "1.2345"}], "three decimals"),
                          ([{"row": "1a", "gallons": "1"}, {"row": "1a", "gallons": "2"}], "twice")):
            with self.subTest(rows=rows), self.assertRaisesRegex(DiagnosticError, msg):
                compute(claim(*rows))
        with self.assertRaisesRegex(DiagnosticError, "reviewed true"):
            compute({"reviewed": False, "rows": [{"row": "1a", "gallons": "1"}]})
        with self.assertRaisesRegex(DiagnosticError, "dye"):
            compute(claim({"row": "1a", "gallons": "1"}, dye_explanation_lines=["1"]))


if __name__ == "__main__":
    unittest.main()
