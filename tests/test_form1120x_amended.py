import unittest
from decimal import Decimal as D

from taxora.form1120x_amended import amend

BASE = {"1": "1000000", "2": "800000", "4": "42000", "5a": "0", "5b": "40000", "5c": "0", "5e": "0", "5f": "0", "5g": "0"}


def run(**kw):
    corrected = dict(BASE, **kw.pop("c", {}))
    base = dict(original=dict(BASE), corrected=corrected, paid_with_original_line6="0", reviewed=True)
    base.update(kw)
    return amend(**base)


class Form1120XTests(unittest.TestCase):
    def test_tax_due_after_added_income(self):
        r = run(c={"1": "1100000", "4": "63000"}, paid_with_original_line6="2000")
        self.assertEqual(r["columns"]["3"]["c"], D("300000.00"))
        self.assertEqual(r["columns"]["3"]["b"], D("100000.00"))
        self.assertEqual(r["line7"], D("42000.00"))
        self.assertEqual(r["line10"], D("21000.00"))
        self.assertEqual(r["line11"], D("0.00"))

    def test_overpayment_must_be_allocated(self):
        r = run(c={"4": "30000"}, credited_to_estimated="4000", refunded="6000")
        self.assertEqual(r["line11"], D("10000.00"))
        with self.assertRaises(ValueError):
            run(c={"4": "30000"}, refunded="8000")

    def test_prior_overpayment_reduces_line9(self):
        r = run(c={"4": "30000"}, prior_overpayment_line8="2000", refunded="8000")
        self.assertEqual(r["line9"], D("38000.00"))

    def test_questions_explanation_and_carryback(self):
        r = run(question_a="yes", election_a="Election under section 168(k)(7)", question_b="no",
                explanation="Amended Schedule K", carryback_claim=True)
        self.assertEqual(r["question_a"], {"answer": True, "election": "Election under section 168(k)(7)"})
        self.assertEqual(r["question_b"], {"answer": False, "election": None})
        self.assertEqual(r["explanation"], "Amended Schedule K")
        self.assertTrue(r["carryback_claim"])
        base = run()
        self.assertEqual(base["question_a"], {"answer": None, "election": None})
        self.assertIsNone(base["explanation"])
        self.assertFalse(base["carryback_claim"])

    def test_question_refusals_and_form_4466_route(self):
        for kw in (dict(quick_refund_of_estimated_tax=True), dict(question_a="yes"),
                   dict(question_a="no", election_a="X"), dict(question_b="maybe"),
                   dict(explanation="x" * 121), dict(carryback_claim="yes"),
                   dict(quick_refund_of_estimated_tax="yes")):
            with self.assertRaises(ValueError):
                run(**kw)
        try:
            run(quick_refund_of_estimated_tax=True)
        except ValueError as exc:
            self.assertIn("Form 4466", str(exc))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            run(reviewed=False)
        with self.assertRaises(ValueError):
            amend(original={"1": "1"}, corrected=BASE, reviewed=True)
        with self.assertRaises(ValueError):
            run(prior_overpayment_line8="99999999")
        with self.assertRaises(ValueError):
            run(c={"5b": "-1"})


if __name__ == "__main__":
    unittest.main()
