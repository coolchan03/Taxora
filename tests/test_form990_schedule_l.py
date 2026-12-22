"""Hand-checked synthetic tests for Schedule L (Form 990)."""
import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990_schedule_l import part3, part4, schedule_l

D = Decimal
LOANS = [{"name": "Synthetic A", "original": "5000", "balance": "1200", "owed_to_organization": True},
         {"name": "Synthetic B", "original": "900", "balance": "300", "owed_to_organization": False}]
PART_X = {"5": "1000", "6": "200", "22": "300"}


class ScheduleLTests(unittest.TestCase):
    def test_totals_and_tie(self):
        out = schedule_l(reviewed=True, loans=LOANS, part_x_lines=PART_X,
                         section_4958_tax="250", tax_reimbursed="100")
        self.assertEqual(out["II_total_balance"], D("1500.00"))
        self.assertEqual(out["II_total_original"], D("5900.00"))
        self.assertEqual(out["I_3"], D("100.00"))
        ez = schedule_l(reviewed=True, loans=LOANS, form_990ez=True)
        self.assertEqual(ez["II_owed_to_organization"], D("1200.00"))

    def test_refusals(self):
        for kw in ({"loans": LOANS}, {"loans": LOANS, "part_x_lines": dict(PART_X, **{"6": "0"})},
                   {"loans": LOANS, "part_x_lines": dict(PART_X, **{"22": "0"})},
                   {"tax_reimbursed": "1", "form_990ez": True},
                   {"loans": [dict(LOANS[0], balance="-1")], "form_990ez": True},
                   {"form_990ez": True, "reviewed": False}):
            with self.subTest(kw=kw), self.assertRaises(DiagnosticError):
                schedule_l(**{"reviewed": True, **kw})


class ScheduleLParts3And4Tests(unittest.TestCase):
    GRANT = {"name": "Synthetic G", "relationship": "child of director", "amount": "50",
             "type": "scholarship", "purpose": "study", "recipient_501c3": False}

    def test_part3(self):
        out = part3([self.GRANT, dict(self.GRANT, recipient_501c3=True)], reviewed=True)
        self.assertEqual((len(out["rows"]), len(out["excluded_501c3"])), (1, 1))  # any amount counts
        with self.assertRaises(DiagnosticError):
            part3([self.GRANT], school=True, reviewed=True)  # names not allowed for a school

    def test_part4_thresholds(self):
        def p(payments=(), family=False, jv=None):
            return {"name": "Synthetic P", "relationship": "key employee", "description": "services",
                    "revenue_share": False, "family_compensation": family, "payments": list(payments),
                    "joint_venture": jv}
        jv = {"invested": "10000", "organization_percent": "11", "person_percent": "10"}
        # Revenue 2,000,000: single-transaction limit is 20,000.
        out = part4([p(["100000"]), p(["100000.01"]), p(["20000"]), p(["20000.01"]),
                     p(["10000.01"], family=True), p(jv=dict(jv, person_percent="11")), p(jv=jv)],
                    total_revenue="2000000", reviewed=True)
        self.assertEqual([r["c"] for r in out["rows"]],
                         [D("100000.00"), D("100000.01"), D("20000.01"), D("10000.01"), D("10000.00")])
        self.assertEqual(len(out["below_thresholds"]), 2)


if __name__ == "__main__":
    unittest.main()
