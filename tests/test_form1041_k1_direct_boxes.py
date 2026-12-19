"""Schedule K-1 (Form 1041) 2025 boxes 9, 10, 11 (taxora/form1041_k1_direct_boxes.py). Synthetic
values, checked by hand. Sources: f1041sk1--2025.pdf and i1041sk1--2025.pdf (box 9, 10, 11 codes)."""
import unittest
from decimal import Decimal as D

from taxora.form1041_k1_direct_boxes import direct_boxes


def run(**kw):
    args = {"box9_total": "1000.00", "box9_by_beneficiary": {"B1": "600.00", "B2": "400.00"},
            "box10_total": "200.00", "box10_by_beneficiary": {"B1": "100.00", "B2": "100.00"},
            "final_year": False, "reviewed": True}
    args.update(kw)
    return direct_boxes(**args)


class K1DirectBoxesTests(unittest.TestCase):
    def test_box_9_and_10_allocate_and_tie(self):
        r = run()
        self.assertEqual(r["B1"]["9"], D("600.00"))
        self.assertEqual(r["B2"]["10"], D("100.00"))

    def test_box_9_total_must_tie(self):
        with self.assertRaisesRegex(ValueError, "box 9"):
            run(box9_by_beneficiary={"B1": "600.00", "B2": "300.00"})

    def test_final_year_box_11_codes(self):
        r = run(final_year=True, box11_totals={"A": "500.00"},
                box11_by_beneficiary={"A": {"B1": "300.00", "B2": "200.00"}})
        self.assertEqual(r["B1"]["11"]["A"], D("300.00"))

    def test_box_11_refused_when_not_final_year(self):
        with self.assertRaisesRegex(ValueError, "final"):
            run(box11_totals={"A": "5.00"}, box11_by_beneficiary={"A": {"B1": "5.00", "B2": "0"}})

    def test_box_11_code_outside_list_refused(self):
        with self.assertRaisesRegex(ValueError, "code G"):
            run(final_year=True, box11_totals={"G": "5.00"},
                box11_by_beneficiary={"G": {"B1": "5.00", "B2": "0"}})

    def test_negative_refused(self):
        with self.assertRaises(ValueError):
            run(box9_by_beneficiary={"B1": "-1.00", "B2": "1001.00"})

    def test_unreviewed_refused(self):
        with self.assertRaises(ValueError):
            run(reviewed=False)

    def test_box_10_beneficiaries_must_match_box_9(self):
        with self.assertRaisesRegex(ValueError, "same beneficiaries"):
            run(box10_by_beneficiary={"B1": "200.00"}, box10_total="200.00")

    def test_coded_boxes_attach_and_can_supply_box_9_single_amount(self):
        rows = [{"activity": "Rental 1", "code": "A", "beneficiary": "B1", "amount": "600.00"},
                {"activity": "Rental 1", "code": "A", "beneficiary": "B2", "amount": "400.00"}]
        r = run(box9_total=None, box9_by_beneficiary=None,
                coded_totals={"9": {"A": "1000.00"}, "12": {"B": "0.00"}},
                coded_by_beneficiary={"9": {"A": {"B1": "600.00", "B2": "400.00"}},
                                      "12": {"B": {"B1": "0.00", "B2": "0.00"}}},
                box9_activity_statement=rows)
        self.assertEqual(r["B1"]["9"], D("600.00"))
        self.assertEqual(r["B1"]["coded"]["9"]["A"], D("600.00"))
        self.assertEqual(r["B2"]["coded"]["12"]["B"], D("0.00"))

    def test_coded_box_9_detail_must_match_box_9_single_amounts(self):
        rows = [{"activity": "Rental 1", "code": "A", "beneficiary": "B1", "amount": "600.00"},
                {"activity": "Rental 1", "code": "A", "beneficiary": "B2", "amount": "300.00"}]
        with self.assertRaisesRegex(ValueError, "must equal the sum"):
            run(coded_totals={"9": {"A": "900.00"}},
                coded_by_beneficiary={"9": {"A": {"B1": "600.00", "B2": "300.00"}}},
                box9_activity_statement=rows)

    def test_coded_boxes_need_matching_beneficiaries(self):
        rows = [{"activity": "Rental 1", "code": "A", "beneficiary": "B1", "amount": "100.00"}]
        with self.assertRaisesRegex(ValueError, "same beneficiaries as boxes 9 and 10"):
            run(coded_totals={"9": {"A": "100.00"}},
                coded_by_beneficiary={"9": {"A": {"B1": "100.00"}}},
                box9_activity_statement=rows)


if __name__ == "__main__":
    unittest.main()
