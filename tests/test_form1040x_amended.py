import unittest
from decimal import Decimal as D

from taxora.form1040x_amended import amend

BASE = {"1": "80000", "2": "30000", "4a": "0", "4b": "0", "6": "5700", "7": "0", "10": "0", "12": "6000", "13": "0",
        "14": "0", "15": "0"}


def run(**kw):
    corrected = dict(BASE, **kw.pop("c", {}))
    original = dict(BASE, **kw.pop("a", {}))
    base = dict(original=original, corrected=corrected, reviewed=True)
    base.update(kw)
    return amend(**base)


class Form1040XTests(unittest.TestCase):
    def test_additional_income_creates_balance_due(self):
        r = run(c={"1": "90000", "6": "7900"})
        cols = r["columns"]
        self.assertEqual(cols["1"]["B"], D("10000.00"))
        self.assertEqual(cols["3"]["C"], D("60000.00"))
        self.assertEqual(cols["5"]["C"], D("60000.00"))
        self.assertEqual(cols["11"]["B"], D("2200.00"))
        self.assertEqual(r["line19"], D("6000.00"))
        self.assertEqual(r["line20"], D("1900.00"))
        self.assertEqual(r["line21"], D("0.00"))

    def test_refund_split_between_refund_and_applied(self):
        r = run(c={"6": "5000"}, refunded_line22="500", applied_line23="500")
        self.assertEqual(r["line21"], D("1000.00"))
        with self.assertRaises(ValueError):
            run(c={"6": "5000"}, refunded_line22="500", applied_line23="400")

    def test_prior_overpayment_reduces_new_refund(self):
        r = run(c={"6": "5000"}, overpayment_line18="300", refunded_line22="700")
        self.assertEqual(r["line19"], D("5700.00"))
        self.assertEqual(r["line21"], D("700.00"))

    def test_taxable_income_floors_at_zero_only_in_column_c(self):
        r = run(c={"1": "20000", "2": "30000"}, a={"1": "20000", "2": "30000"}, refunded_line22="300")
        self.assertEqual(r["columns"]["5"]["C"], D("0.00"))
        self.assertEqual(r["columns"]["5"]["A"], D("-10000.00"))

    def test_optional_boxes_dependents_counts_and_explanation(self):
        r = run(filing_status="mfj", presidential_fund_self=True, presidential_fund_spouse=True,
                nol_carryback=True, general_business_credit_carryback=True, explanation="Corrected wages and withholding",
                dependents=[{"first_name": "Kid", "last_name": "One", "ssn": "123-45-6789", "relationship": "daughter",
                             "lived_more_than_half": True, "child_tax_credit": True}],
                more_than_four_dependents=True, dependent_children_original=1, dependent_children_correct=2,
                other_dependents_original=0, other_dependents_correct=1, refunded_line22="300")
        self.assertEqual(r["filing_status"], "mfj")
        self.assertEqual(r["presidential_fund"], {"self": True, "spouse": True})
        self.assertEqual(r["carryback"], {"nol": True, "general_business_credit": True})
        self.assertTrue(r["write_carryback_claim"])
        self.assertEqual(r["explanation"], "Corrected wages and withholding")
        self.assertEqual(r["dependents"][0]["last_name"], "One")
        self.assertTrue(r["dependents"][0]["lived_more_than_half"])
        self.assertTrue(r["more_than_four_dependents"])
        self.assertEqual(r["dependent_counts"]["children"], {"A": 1, "B": 1, "C": 2})
        self.assertEqual(r["dependent_counts"]["other"], {"A": 0, "B": 1, "C": 1})
        base = run(refunded_line22="300")
        self.assertIsNone(base["filing_status"])
        self.assertEqual(base["dependent_counts"], {"children": None, "other": None})

    def test_optional_field_refusals(self):
        for kw in (dict(filing_status="widow"), dict(presidential_fund_spouse=True),
                   dict(filing_status="single", presidential_fund_spouse=True),
                   dict(dependents=[{"first_name": "A", "last_name": "B", "ssn": "1", "relationship": "C"}] * 5),
                   dict(dependents=[{"first_name": "A", "last_name": "", "ssn": "1", "relationship": "C"}]),
                   dict(dependents=[{"first_name": "A", "last_name": "B", "ssn": "1", "relationship": "C", "bad": 1}]),
                   dict(dependent_children_original=1), dict(dependent_children_original=-1, dependent_children_correct=1),
                   dict(explanation="x" * 121), dict(nol_carryback="yes")):
            with self.assertRaises(ValueError):
                run(refunded_line22="300", **kw)

    def test_refusals(self):
        with self.assertRaises(ValueError):
            run(reviewed=False)
        with self.assertRaises(ValueError):
            amend(original={"1": "1"}, corrected=BASE, reviewed=True)
        with self.assertRaises(ValueError):
            run(overpayment_line18="99999")
        with self.assertRaises(ValueError):
            run(refunded_line22="5")


if __name__ == "__main__":
    unittest.main()
