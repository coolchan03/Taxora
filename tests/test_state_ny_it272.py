"""Hand-checked tests for New York Form IT-272 (2025), taxora/state_ny_it272.py, from the pinned form and IT-272-I."""
import unittest
from decimal import Decimal as D

from taxora import release_scope

KID = {"undergraduate": True, "dependent_on_this_return": True}


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IT272(unittest.TestCase):
    def test_parts_2_and_3(self):
        from taxora.state_ny_it272 import compute_it272
        # 12,000 limited to 10,000, plus 3,000: line 3 13,000, Part 3: 4% = 520.
        r = compute_it272(students=[dict(KID, expenses="12000"), dict(KID, expenses="3000")], reviewed=True)
        self.assertEqual((r["students"][0]["I"], r["3"], r["7"], r["credit"]), (D("10000"), D("13000"), D("520"), D("520")))
        # Under 5,000: the lesser of line 3 and 200; graduate tuition doesn't count.
        r = compute_it272(students=[dict(KID, expenses="150"), dict(KID, expenses="9000", undergraduate=False)],
                          reviewed=True)
        self.assertEqual((r["3"], r["5"], r["credit"]), (D("150"), D("150"), D("150")))
        r = compute_it272(students=[dict(KID, expenses="4999")], reviewed=True)
        self.assertEqual(r["5"], D("200"))
        r = compute_it272(students=[dict(KID, expenses="4999")], claimed_as_dependent=True, reviewed=True)
        self.assertEqual(r["credit"], D("0"))
        with self.assertRaisesRegex(ValueError, "line D"):
            compute_it272(students=[{"expenses": "100", "undergraduate": True}], reviewed=True)

    def test_worksheet_1(self):
        from taxora.state_ny_it272 import compute_it272
        st = [dict(KID, expenses="8000")]
        r = compute_it272(students=st, elect_itemized=True, filing_status="single", ny_agi="90000", reviewed=True)
        self.assertEqual((r["credit"], r["worksheet1"]["5"]), (D("0"), D("8000")))
        # Over $100,000: 8,000 x (6,000 / 24,000 = 0.2500) = 2,000.
        r = compute_it272(students=st, elect_itemized=True, filing_status="single", ny_agi="120000",
                          it196_line45="24000", it196_line47="6000", reviewed=True)
        self.assertEqual((r["worksheet1"]["4"], r["worksheet1"]["5"]), (D("0.2500"), D("2000")))

    def test_it201_line_68(self):
        from taxora.state_ny_it201 import compute_it201
        r = compute_it201(filing_status="mfj", federal_agi="90000", reviewed=True,
                          it272={"students": [dict(KID, expenses="12000"), dict(KID, expenses="3000")]})
        self.assertEqual(r["68"], D("520"))
        r = compute_it201(filing_status="mfj", federal_agi="90000", reviewed=True,
                          it272={"students": [dict(KID, expenses="12000")], "elect_itemized": True})
        self.assertEqual((r["68"], r["it272"]["worksheet1"]["5"]), (D("0"), D("10000")))


if __name__ == "__main__":
    unittest.main()
