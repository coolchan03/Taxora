"""Hand-checked tests for Virginia 2025 Form 760C (taxora/state_va_760c.py) and its link to Form 760 line 32.

Form and instructions: 760c-2025.pdf and 2025-760c-instructions.pdf, pinned in data/va-2025-sources-sha256.json.
Daily rate .00025 (9% a year); installments due May 1, June 15, September 15, 2025 and January 15, 2026.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_va_760c import compute_760c
from taxora.state_va_form760 import compute_760


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form760C(unittest.TestCase):
    def test_nothing_paid(self):
        # 4 = 90% of 10,000 = 9,000; 7 = 2,250 each; unpaid to May 1, 2026: 365, 320, 228 and 106 days (the form's maximums).
        r = compute_760c(line1="10000")
        self.assertEqual([r[f"22{c}_1"] for c in "ABCD"], [365, 320, 228, 106])
        # 2,250 x 365 x .00025 = 205.31; x 320 = 180.00; x 228 = 128.25; x 106 = 59.63; total 573.19.
        self.assertEqual([r["24" + c] for c in "ABCD"], [D("205.31"), D("180.00"), D("128.25"), D("59.63")])
        self.assertEqual(r["25"], 573)

    def test_late_payment_pays_the_earlier_underpayment(self):
        # The instructions' line 13 example: column A short by 500, and a 1,000 payment made on May 15 for the first
        # installment, applied 500 in A (late) and 500 in B (timely). 4 = lesser of 9,000 and 8,000; 7 = 2,000 each.
        r = compute_760c(line1="10000", prior_year_tax="8000", payments=[
            ["2025-04-30", "1500"], ["2025-05-15", "1000", "A"], ["2025-09-15", "2000"], ["2026-01-15", "2000"]])
        self.assertEqual((r["10A"], r["11A"], r["10B"], r["11B"]), (1500, 500, 0, 2000))
        self.assertEqual([a for _w, a in r["12A"]] + [a for _w, a in r["12B"]], [500, 500])
        self.assertEqual((r["13A"], r["14A"], r["13B"], r["14B"], r["14C"], r["14D"]), (1500, 500, 500, 1500, 0, 0))
        # A: 500 x 14 days x .00025 = 1.75; B: 1,500 unpaid to May 1, 2026 (320 days) = 120.00. Exception 1
        # (2,000, 4,000, 6,000, 8,000 against 1,500, 2,500, 4,500, 6,500) is not met.
        self.assertEqual([r["24" + c] for c in "ABCD"], [D("1.75"), D("120.00"), D("0.00"), D("0.00")])
        self.assertEqual((r["15A"], r["15B"], r["16"], r["25"]), (1500, 2500, [2000, 4000, 6000, 8000], 122))

    def test_overpayment_pays_an_earlier_column(self):
        # 7 = 2,250. Nothing paid in A; 4,500 paid June 1 counts in B and its 2,250 overpayment, dated June 15,
        # pays A: 2,250 x 45 days x .00025 = 25.31.
        r = compute_760c(line1="10000", payments=[["2025-06-01", "4500"], ["2025-09-15", "2250"], ["2026-01-15", "2250"]])
        self.assertEqual((r["11A"], r["11B"], r["table"][0][0].isoformat()), (2250, -2250, "2025-06-15"))
        self.assertEqual((r["22A_1"], r["24A"], r["25"]), (45, D("25.31"), 25))

    def test_exceptions(self):
        # Exception 3: nothing earned by August 31, so the annualized tax is 0 for A-C; only D is charged:
        # 4 = 4,500, 7 = 1,125; 1,125 x 106 x .00025 = 29.81.
        r = compute_760c(line1="5000", exception3={"vagi": ["0", "0", "0"], "standard_deduction": "8750", "exemptions": "930"})
        self.assertEqual((r["20A"], r["20C"], r["24D"], r["25"]), ("Exception 3", "Exception 3", D("29.81"), 30))
        # Exception 2: 20,000 - 8,750 - 930 = 10,320; tax 120 + 5% of 5,320 = 386; 25%, 50%, 75%, 100% = 97, 193, 290, 386.
        r = compute_760c(line1="5000", payments=[["2025-05-01", "1125"]],
                         exception2={"vagi": "20000", "deductions": "8750", "exemptions": "930"})
        self.assertEqual((r["17_tax"], r["17"]), (386, [97, 193, 290, 386]))
        self.assertEqual([r["20" + c] for c in "ABCD"], ["Exception 2"] * 4)
        self.assertEqual(r["25"], 0)
        # Exception 4 at 90% of the tax on actual income: 30,000 - 8,750 - 930 = 20,320 -> 720 + 5.75% of 3,320 = 911; 90% = 820.
        r = compute_760c(line1="5000", payments=[["2025-05-01", "900"]],
                         exception4={"vagi": ["30000", "30000", "30000"], "standard_deduction": "8750", "exemptions": "930"})
        self.assertEqual((r["19fA"], r["19gA"], r["20A"]), (911, 820, "Exception 4"))

    def test_small_amounts_and_installments(self):
        self.assertIn("exception", compute_760c(line1="150"))
        # 7 = 225 each; withholding 800 = 200 a quarter; 25 x 4 = 100, $150 or less.
        self.assertIn("exception", compute_760c(line1="1000", withholding="800"))
        r = compute_760c(line1="10000", installments=2)
        self.assertEqual([r["7" + c] for c in "ABCD"], [0, 0, 4500, 4500])
        with self.assertRaises(ValueError):
            compute_760c(line1="10000", installments=5)

    def test_form760_line_32(self):
        base = dict(filing_status=1, federal_agi="150000", reviewed=True)
        plain = compute_760(**base)
        r = compute_760(**base, form760c={})
        self.assertEqual(r["form760c"]["1"], plain["line18"])
        self.assertEqual(r["line32"], r["form760c"]["25"])
        self.assertEqual(r["line35"], plain["line35"] + r["line32"])
        with self.assertRaises(ValueError):
            compute_760(**base, form760c={"line1": "5"})

    def test_screen_boxes(self):
        from taxora import entry_states
        key = next(k for k in entry_states.FORMS if k.startswith("VA") and "760" in k and "PY" not in k and "760C" not in k)
        r = entry_states.compute(key, {"filing_status": "1", "federal_agi": "150000", "reviewed": "1",
                                       "form760c.payments.1.date": "2025-05-01", "form760c.payments.1.amount": "1000",
                                       "form760c.payments.2.date": "2025-06-01", "form760c.payments.2.amount": "500",
                                       "form760c.payments.2.installment": "A"})
        self.assertEqual((r["form760c"]["10A"], r["form760c"]["table"][0][1], r["line32"]), (1000, 500, r["form760c"]["25"]))
