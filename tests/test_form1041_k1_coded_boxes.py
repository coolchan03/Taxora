"""Schedule K-1 (Form 1041) 2025 coded boxes 9, 12, 13 and 14 (taxora/form1041_k1_coded_boxes.py).

Synthetic values checked by hand against the f1041sk1--2025.pdf page 2 code list and the
i1041sk1--2025.pdf box 9 statement note.
"""
import unittest

from taxora.form1041_k1_coded_boxes import BOX_CODES, coded_boxes


class CodedBoxesTests(unittest.TestCase):
    def args(self, **kw):
        a = dict(
            totals={"9": {"A": "300.00", "B": "100.00"}, "12": {"A": "50.00"},
                    "13": {"A": "1000.00", "ZZ": "25.00"}, "14": {"A": "40.00"}},
            by_beneficiary={
                "9": {"A": {"B": "200.00", "C": "100.00"}, "B": {"B": "100.00", "C": "0.00"}},
                "12": {"A": {"B": "50.00", "C": "0.00"}},
                "13": {"A": {"B": "600.00", "C": "400.00"}, "ZZ": {"B": "25.00", "C": "0.00"}},
                "14": {"A": {"B": "40.00", "C": "0.00"}}},
            box9_activity_statement=[
                {"activity": "Rental 1", "code": "A", "beneficiary": "B", "amount": "200.00"},
                {"activity": "Rental 1", "code": "A", "beneficiary": "C", "amount": "100.00"},
                {"activity": "Rental 1", "code": "B", "beneficiary": "B", "amount": "100.00"}],
            reviewed=True)
        a.update(kw)
        return a

    def test_allocations_by_beneficiary_and_code(self):
        out = coded_boxes(**self.args())
        self.assertEqual(out["B"]["9"], {"A": __import__("decimal").Decimal("200.00"),
                                         "B": __import__("decimal").Decimal("100.00")})
        self.assertEqual(out["C"]["9"], {"A": __import__("decimal").Decimal("100.00"),
                                         "B": __import__("decimal").Decimal("0.00")})
        self.assertEqual(out["B"]["13"], {"A": __import__("decimal").Decimal("600.00"),
                                          "ZZ": __import__("decimal").Decimal("25.00")})
        self.assertEqual(out["C"]["13"]["A"], __import__("decimal").Decimal("400.00"))
        self.assertEqual(out["C"]["14"]["A"], __import__("decimal").Decimal("0.00"))
        self.assertEqual(BOX_CODES["9"]["C"], "Amortization")
        self.assertIn("ZZ", BOX_CODES["14"])

    def test_box9_detail_requires_activity_rows(self):
        with self.assertRaisesRegex(ValueError, "activity statement"):
            coded_boxes(**self.args(box9_activity_statement=None))
        rows = self.args()["box9_activity_statement"]
        with self.assertRaisesRegex(ValueError, "adds up"):
            coded_boxes(**self.args(box9_activity_statement=rows[:-1]))
        bad = [dict(r) for r in rows]
        bad[0]["activity"] = ""
        with self.assertRaisesRegex(ValueError, "activity name"):
            coded_boxes(**self.args(box9_activity_statement=bad))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(reviewed="yes")):
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, "reviewed"):
                coded_boxes(**self.args(**kw))
        a = self.args(); a["totals"]["13"]["R2"] = "1.00"
        a["by_beneficiary"]["13"]["R2"] = {"B": "1.00", "C": "0.00"}
        with self.assertRaisesRegex(ValueError, "not on the 2025 form"):
            coded_boxes(**a)
        a = self.args(); a["totals"]["9"]["A"] = "301.00"
        with self.assertRaisesRegex(ValueError, "add up"):
            coded_boxes(**a)
        a = self.args(); a["totals"]["14"]["A"] = "-1.00"
        with self.assertRaises(ValueError):
            coded_boxes(**a)
        a = self.args(); a["by_beneficiary"]["14"]["A"] = {"B": "40.00"}
        with self.assertRaisesRegex(ValueError, "same beneficiaries"):
            coded_boxes(**a)
        a = self.args(); a["totals"]["11"] = {"A": "1.00"}; a["by_beneficiary"]["11"] = {"A": {"B": "1.00"}}
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            coded_boxes(**a)


if __name__ == "__main__":
    unittest.main()
