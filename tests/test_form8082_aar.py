"""Form 8082 BBA AAR workpaper (synthetic)."""
import unittest

from taxora import imputed_underpayment
from taxora.form8082_aar import prepare
from taxora.individual_payroll import WorkpaperError, digest


def iu(adjs):
    q = {"reviewed_year": 2023, "highest_rate_percent": "37", "adjustments": adjs,
         "scope": dict.fromkeys(imputed_underpayment.SCOPE, True), "source_id": "ws-iu", "reviewed": True}
    return imputed_underpayment.calculate(q, digest(q))


def adj(aid, sub, amount):
    return {"adjustment_id": aid, "grouping": "residual", "subgroup": sub, "credit_kind": None, "amount": amount}


def item(n, c, d, amount=True, treatment=False):
    return {"description": f"Schedule K, line {n}", "amount_changed": amount, "treatment_changed": treatment,
            "previously_reported": c, "correct_amount": d, "explanation": "Unrecorded sales found on review."}


def request(**kw):
    q = {"reviewed_year_begins": "2023-01-01", "reviewed_year_end": "2023-12-31", "return_filed_date": "2024-09-10",
         "aar_date": "2025-08-01", "notice_of_administrative_proceeding_date": None,
         "items": [item(1, "10000.00", "11000.00")],
         "imputed_underpayment_result": iu([adj("a", "ordinary", "1000.00")]), "push_out": False,
         "estimated_interest": "45.00", "estimated_penalties": "0.00", "penalty_explanation": None,
         "no_form_8980_modifications": True, "source_id": "ws-8082", "reviewed": True}
    q.update(kw)
    return q


def run(q):
    return prepare(q, digest(q))


class Form8082Tests(unittest.TestCase):
    def test_partnership_pays(self):
        out = run(request())
        self.assertTrue(out["item_b_results_in_imputed_underpayment"])
        self.assertFalse(out["item_c2_form_8986_furnished"])
        self.assertEqual(out["iu_payment_schedule"], {"1": "370.00", "2": "45.00", "3": "0.00", "4": "415.00"})
        self.assertEqual(out["form_1065_line_26"], "415.00")
        self.assertEqual(out["part_ii_pages"][0][0]["e"], "1000.00")
        self.assertEqual(out["aar_deadline"], "2027-09-10")

    def test_push_out_and_negative_adjustments(self):
        out = run(request(push_out=True, estimated_interest="0.00"))
        self.assertEqual(out["form_1065_line_26"], "0.00")
        self.assertTrue(out["item_c1_push_out_election"] and out["item_c2_form_8986_furnished"])
        self.assertIn("Form 8985", out["attachments"])
        neg = iu([adj("a", "ordinary", "1000.00"), adj("b", "deduction", "-50.00")])
        out = run(request(imputed_underpayment_result=neg))
        self.assertTrue(out["item_c2_form_8986_furnished"])
        self.assertEqual(out["form_1065_line_26"], "415.00")
        zero = iu([adj("b", "deduction", "-50.00")])
        out = run(request(imputed_underpayment_result=zero, estimated_interest="0.00"))
        self.assertFalse(out["item_b_results_in_imputed_underpayment"])
        self.assertIsNone(out["iu_payment_schedule"])

    def test_pages_of_four_and_deadline_from_due_date(self):
        items = [item(i, "0.00", f"{i}.00") for i in range(1, 6)]
        out = run(request(items=items, return_filed_date="2024-02-01", aar_date="2027-03-15"))
        self.assertEqual([len(p) for p in out["part_ii_pages"]], [4, 1])
        self.assertEqual(out["part_ii_pages"][1][0]["line"], "8")
        self.assertEqual(out["aar_deadline"], "2027-03-15")
        t = item(1, "5.00", "5.00", amount=False, treatment=True)
        self.assertEqual(run(request(items=[t]))["part_ii_pages"][0][0]["e"], "0.00")

    def test_modified_imputed_underpayment(self):
        q = {"reviewed_year": 2023, "highest_rate_percent": "37", "adjustments": [adj("a", "ordinary", "1000.00")],
             "modifications": [{"partner_id": "C", "kind": "tax_exempt", "grouping": "residual",
                                "subgroup": "ordinary", "amount": "400.00"}],
             "scope": dict.fromkeys(imputed_underpayment.SCOPE_MOD, True), "source_id": "ws-iu", "reviewed": True}
        modified = imputed_underpayment.calculate(q, digest(q))
        out = run(request(imputed_underpayment_result=modified, no_form_8980_modifications=False))
        self.assertTrue(out["item_e_modifications"])
        self.assertEqual(out["form_1065_line_26"], "267.00")
        self.assertIn("Form 8980", out["attachments"])

    def test_refusals(self):
        cases = [
            (request(aar_date="2027-09-13"), "period ended"),
            (request(notice_of_administrative_proceeding_date="2025-07-01"), "notice of administrative"),
            (request(items=[item(1, "1.00", "1.00")]), "exactly when"),
            (request(items=[item(1, "1.00", "2.00", amount=False)]), "Check amount"),
            (request(items=[]), "at least one"),
            (request(push_out=True), "push-out"),
            (request(estimated_penalties="10.00"), "Explain"),
            (request(no_form_8980_modifications=False), "must match"),
            (request(reviewed_year_begins="2017-01-01", reviewed_year_end="2017-12-31"), "after 2017"),
            (request(imputed_underpayment_result={}), "Attach"),
        ]
        for q, msg in cases:
            with self.subTest(msg=msg), self.assertRaisesRegex(WorkpaperError, msg):
                run(q)


if __name__ == "__main__":
    unittest.main()
