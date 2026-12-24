"""Hand-checked tests for Oklahoma 2025 Form 511-TX (taxora/state_ok_511tx.py), 511-TX-2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class OK511TX(unittest.TestCase):
    def test_instruction_examples(self):
        from taxora.state_ok_511tx import compute_511tx
        # Bill: $5,000 of wages out of $20,000 taxed $546 there: 5,000 x 546 / 20,000 = 136.50 -> 137
        r = compute_511tx(oklahoma_agi="20000", oklahoma_tax="500",
                          states=[{"state": "KS", "personal_services": "5000", "other_state_income": "20000", "other_state_tax": "546"}])
        f = r["forms"][0]
        self.assertEqual((f["3"], f["5"], f["6"], f["7"]), (D("25.00"), 125, 137, 125))   # limited to 25% of $500
        # Beth: 22,500 x 754 / 30,000 = 565.50 -> 566
        r = compute_511tx(oklahoma_agi="40000", oklahoma_tax="1200",
                          states=[{"state": "TX", "personal_services": "22500", "other_state_income": "30000", "other_state_tax": "754"}])
        self.assertEqual((r["forms"][0]["6"], r["total"]), (566, 566))
        with self.assertRaisesRegex(ValueError, "nonresident"):
            compute_511tx(oklahoma_agi="1", oklahoma_tax="1", states=[], nonresident=True)

    def test_on_form_511_and_511nr(self):
        from taxora.state_ok_511 import compute_511, compute_511nr
        two = [{"state": "KS", "personal_services": "20000", "other_state_income": "40000", "other_state_tax": "1000"},
               {"state": "MO", "personal_services": "10000", "other_state_income": "10000", "other_state_tax": "300"}]
        r = compute_511(filing_status="single", line_1_federal_agi="100000", reviewed=True, other_states=two)
        self.assertEqual((r["16"], r["511tx"]["total"]), (r["511tx"]["total"], sum(f["7"] for f in r["511tx"]["forms"])))
        self.assertEqual(r["18"], max(0, r["14"] - r["15"] - r["16"] - r["17"]))
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_511(filing_status="single", line_1_federal_agi="100000", line_16_credit_for_tax_paid_to_another_state_511_tx="5",
                        reviewed=True, other_states=two)
        with self.assertRaisesRegex(ValueError, "nonresident"):
            compute_511nr(filing_status="single", line_1_oklahoma_source_income="50000", line_2_federal_agi="100000",
                          reviewed=True, other_states=two)
        p = compute_511nr(filing_status="single", residency="part_year", line_1_oklahoma_source_income="50000",
                          line_2_federal_agi="100000", reviewed=True, other_states=two[:1])
        self.assertEqual(p["19"], p["511tx"]["total"])
        from taxora.entry_states import compute
        s = compute("OK Form 511", {"filing_status": "single", "line_1_federal_agi": "100000", "reviewed": "1",
                                    "other_states.1.state": "KS", "other_states.1.personal_services": "20000",
                                    "other_states.1.other_state_income": "40000", "other_states.1.other_state_tax": "1000"})
        self.assertEqual(s["16"], 500)   # the smaller of the tax share and 20,000 x 1,000 / 40,000


if __name__ == "__main__":
    unittest.main()
