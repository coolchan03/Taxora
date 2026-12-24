"""Hand-checked tests for Oregon 2025 Form OR-10 (taxora/state_or_or10.py) and its link to Form OR-40 line 44.

Form and instructions: form-or-10_101-031_2025.pdf and form-or-10-instructions_101-031-1_2025.pdf, pinned in
data/or-2025-sources-sha256.json. Daily rates .000247 (2025) and .000219 (2026).
"""
import unittest
from datetime import date
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_or_form40 import compute_or40
from taxora.state_or_or10 import compute_or10, interest_worksheet


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class FormOR10(unittest.TestCase):
    def test_instructions_examples(self):
        # Catelyn (examples 1-3): installments of 5,000, withholding 3,000 a period, payments of 1,200 on May 23,
        # 1,300 on June 6, 2,500 on July 17 and 1,500 on August 14. Balance -500 on September 15; interest 19 + 3 + 11.
        rows = interest_worksheet(installments=[D(5000)] * 3 + [D(0)], withholding=[D(3000)] * 4,
                                  payments=[(date(2025, 5, 23), D(1200)), (date(2025, 6, 6), D(1300)),
                                            (date(2025, 7, 17), D(2500)), (date(2025, 8, 14), D(1500))])
        sept = [r for r in rows if r["date"] == date(2025, 9, 15)]
        self.assertEqual(sept[-1]["balance"], -500)
        self.assertEqual([(r["days"], r["interest"]) for r in rows if r["interest"]], [(38, 19), (14, 3), (31, 11)])

    def test_nothing_paid_across_the_rate_change(self):
        # 10 = 9,000; 3 = 2,250 each. 2,250 x 61 days (to June 15) = 34; 1 day on June 16 = 1; 4,500 x 90 = 100;
        # 1 day on September 15 = 1; 6,750 x 107 (to December 31) = 178; at .000219: 6,750 x 14 = 21; 1 day = 1;
        # 9,000 x 90 (to April 15) = 177. Total 513.
        r = compute_or10(line1="10000")
        got = [(x["days"], x["interest"]) for x in r["worksheet"] if x["days"]]
        self.assertEqual(got, [(61, 34), (1, 1), (90, 100), (1, 1), (107, 178), (14, 21), (1, 1), (90, 177)])
        self.assertEqual(r["4"], 513)

    def test_required_annual_payment_and_exceptions(self):
        # 3 = 12,000 - 1,000 = 11,000; 6 = 9,900; 9 = 8,000 - 500 = 7,500, so 10 = 7,500.
        r = compute_or10(line1="12000", line2="1000", prior_line7="8000", prior_line8="500",
                         payments=[["2025-04-15", "1875"], ["2025-06-16", "1875"], ["2025-09-15", "1875"],
                                   ["2026-01-15", "1875"]])
        self.assertEqual((r["w3"], r["w6"], r["w9"], r["2"], r["3A"], r["4"]), (11000, 9900, 7500, 7500, 1875, 0))
        self.assertIn("exception", compute_or10(line1="5000", line4="4100"))
        self.assertEqual(compute_or10(line1="50000", exception=2)["1"], 2)
        with self.assertRaises(ValueError):
            compute_or10(line1="50000", exception=6)
        with self.assertRaises(ValueError):
            compute_or10(line1="50000", payments=[["2026-04-15", "1"]])

    def test_part_year_installments(self):
        # Two periods required: withholding of 2,000 goes 1,000 to each of them.
        r = compute_or10(line1="10000", line4="2000", required_installments={"C": "3000", "D": "3000"})
        held = [x["amount"] for x in r["worksheet"] if x["event"] == "withholding"]
        self.assertEqual(held, [0, 0, 1000, 1000])

    def test_or40_line_44(self):
        base = dict(filing_status="single", federal_agi="200000", reviewed=True)
        plain = compute_or40(**base)
        r = compute_or40(**base, or10={})
        self.assertEqual((r["or10"]["w1"], r["44"]), (plain["31"], r["or10"]["4"]))
        self.assertEqual(r["45"], plain["45"] + r["44"])
        with self.assertRaises(ValueError):
            compute_or40(**base, underpayment_interest="5", or10={})
        self.assertEqual(compute_or40(**base, or10={"exception": 3})["44a"], 3)

    def test_screen_boxes(self):
        from taxora import entry_states
        r = entry_states.compute("OR Form OR-40", {"filing_status": "single", "federal_agi": "200000", "reviewed": "1",
                                                   "or10.payments.1.date": "2025-04-15", "or10.payments.1.amount": "1000"})
        self.assertEqual((r["or10"]["worksheet"][2]["amount"], r["44"]), (1000, r["or10"]["4"]))
