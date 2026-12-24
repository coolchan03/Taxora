"""Hand-checked synthetic tests for Schedule R (Form 990)."""
import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990_schedule_r import TYPES, part3, part4, part5, part6

D = Decimal
ID = {"name": "Synthetic Entity", "activity": "holding", "domicile": "DE"}


class ScheduleRTests(unittest.TestCase):
    def test_part3_and_4(self):
        p = dict(ID, owns_interest=True, controller="N/A", predominant_income="related",
                 share_income="-10", capital_account="-500", liability_share="2000",
                 disproportionate=False, code_v=None, general_partner=True, profits_percent="40",
                 capital_percent="55")
        row = part3([p], reviewed=True)[0]
        self.assertEqual((row["g"], row["i"], row["k"]), (D("1500.00"), "N/A", D("55.00")))
        self.assertEqual(part3([dict(ID, owns_interest=False)], reviewed=True)[0]["k"], "N/A")
        c = dict(ID, type="C", owns_interest=True, controller="N/A", controlled=True, percent="33.33",
                 total_income="100000", total_assets="10", value_held="1", value_outstanding="3")
        row = part4([c], reviewed=True)[0]
        self.assertEqual((row["f"], row["g"]), (D("33333.33"), D("3.33")))

    def test_part5_thresholds(self):
        orgs = {"C": {"controlled": True, "exempt_not_501c3": False},
                "L": {"controlled": False, "exempt_not_501c3": True}}
        line1 = {k: k in "abr" for k in TYPES}

        def t(org, kind, amount):
            return {"organization": org, "type": kind, "amount": amount, "method": "cost"}
        out = part5(line1=line1, organizations=orgs, filer_501c3=True, reviewed=True, transactions=[
            t("C", "a", "1"), t("C", "b", "30000"), t("C", "b", "20000.01"), t("C", "r", "50000"),
            t("L", "b", "50001"), t("L", "a", "90000")])
        self.assertEqual([(r["a"], r["b"], r["c"]) for r in out["2"]],
                         [("C", "a", D("1.00")), ("C", "b", D("50000.01")), ("L", "b", D("50001.00"))])
        with self.assertRaises(DiagnosticError):  # line 1c answered No
            part5(line1=line1, organizations=orgs, filer_501c3=True, reviewed=True,
                  transactions=[t("C", "c", "1")])

    def test_part6_instruction_example(self):
        y = dict(ID, capital_account="120000", share_revenue="60000", investment_revenue="0",
                 held_for_investment=False, predominant_income="unrelated", all_partners_501c3=False,
                 share_income="60000", disproportionate=False, code_v="5", general_partner=False,
                 profits_percent="10", capital_percent="10")
        out = part6([y], total_assets="1200000", total_revenue="1000000", reviewed=True)
        self.assertEqual(len(out["rows"]), 1)  # 10% of assets
        out = part6([y], total_assets="1200000", total_revenue="1300000", reviewed=True)
        self.assertEqual(out["not_over_5_percent"], ["Synthetic Entity"])  # 4.6% of revenue
        passive = dict(y, held_for_investment=True, investment_revenue="57000")  # 95%
        out = part6([passive], total_assets="1200000", total_revenue="1000000", reviewed=True)
        self.assertEqual(out["investment_exclusion"], ["Synthetic Entity"])


if __name__ == "__main__":
    unittest.main()
