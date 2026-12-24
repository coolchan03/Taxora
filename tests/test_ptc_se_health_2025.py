"""Pub. 974 (2025) self-employed health insurance deduction with the premium tax credit (taxora/ptc_se_health_2025.py).
Hand-checked against Worksheets W and X and the Iterative and Simplified Calculation Methods (pages 47-56)."""
import unittest
from decimal import Decimal as D

from taxora.form1040_from_data import FromDataError, form1040_from_data
from taxora.ptc_se_health_2025 import iterative

ZERO = {k: "0" for k in ("1z", "2b", "3a", "3b", "4b", "5b", "6b", "13b", "25d", "26", "30")}


def setup(business, se_tax_deduction, a, b, f):
    kw = dict(filing_status="single", itemized=False, lines=dict(ZERO, **{"12e": "15750"}),
              schedule1={"part1": {"3": business}, "part2": {"15": se_tax_deduction}},
              premium_tax_credit={"mfs_exception": False, "family_size": 1, "region": "48",
                                  "dependents_modified_agi": "0", "calculation": "monthly",
                                  "months": [{"a": a, "b": b, "f": f}] * 12, "reviewed": True})
    return kw


class Pub974(unittest.TestCase):
    def test_iterative_method_settles(self):
        # No APTC: Worksheet W line 17 = 9,600. Step 2 PTC 5,700; Step 3 deduction 3,900; then 4,392, 4,356; at
        # 4,356 AGI is 75,000 - 5,299 - 4,356 = 65,345 (401%, 0.085): 8b = 463, (e) = 437 x 12 = 5,244 and
        # 9,600 - 5,244 = 4,356 again (Step 6).
        se = {"specified_premiums": "9600", "aptc_attributable": "0", "business_income": "75000",
              "specified_months": list(range(1, 13)), "special_deductions": False}
        r = iterative(se=se, **setup("75000", "5299", "800", "900", "0"))
        self.assertEqual(r["trace"]["pub974"]["method"], "iterative")
        self.assertEqual((r["form1040"]["11a"], r["trace"]["schedule1"]["lines"]["17"], r["form1040"]["31"]),
                         ("65345.00", "4356.00", "5244.00"))

    def test_simplified_method_when_the_iterative_swings(self):
        # APTC 4,800. W: 3 = 3,600, 15 = 55,761, 16 = 3,600, 19 = 52,161. X: 8 = 60,000 - 4,239 - 3,600 = 52,161;
        # 343%, 339%, 335% -> line 25 = 1,625; 30 = 31 = 5,225. The iterative method swings between 3,180 and 3,204
        # (348% and 349%), so the simplified method is used: Step 2 PTC 5,520, Step 3 deduction 8,400 - 5,520 =
        # 2,880; Step 4: AGI 52,881 (351%, 0.0728), 8b = 321, (e) = 429 x 12 = 5,148, net PTC 348.
        se = {"specified_premiums": "8400", "aptc_attributable": "4800", "business_income": "60000",
              "specified_months": list(range(1, 13)), "special_deductions": False}
        kw = setup("60000", "4239", "700", "750", "400")
        r = iterative(se=se, **kw)
        p = r["trace"]["pub974"]
        self.assertEqual((p["method"], p["worksheet_x"]["25"], p["worksheet_x"]["31"], p["step2_ptc"]),
                         ("simplified", D(1625), D("5225.00"), D("5520.00")))
        self.assertTrue(p["iterative_did_not_settle"])
        self.assertEqual((r["form1040"]["11a"], r["trace"]["schedule1"]["lines"]["17"], r["form1040"]["31"]),
                         ("52881.00", "2880.00", "348.00"))
        with self.assertRaises(FromDataError):
            iterative(se=se, method="iterative", **kw)

    def test_special_instructions_student_loan_interest(self):
        # Pub. 974 (2025) pages 56-58. (1) Without the deduction the simplified method gives 2,880 (test above).
        # (2) Student loan interest of 2,000 is fully deductible at that modified AGI (52,881). (4) Worksheet Y: line 3
        # = 52,161 - 2,000 = 50,161; 330%, 326%, 322% -> line 14 = 1,625; line 16 = 1,625 + 3,600 = 5,225 = lines 20
        # and 22. Then the iterative method from 5,225 settles at 2,928: AGI 60,000 - 4,239 - 2,928 - 2,000 = 50,833
        # (337%), PTC 5,472, and 8,400 - 5,472 = 2,928 again; net PTC 672.
        se = {"specified_premiums": "8400", "aptc_attributable": "4800", "business_income": "60000",
              "specified_months": list(range(1, 13)), "special_deductions": "student_loan"}
        kw = setup("60000", "4239", "700", "750", "400")
        kw["schedule1"]["options"] = {"student_loan": {"interest_paid": "2000"}}
        r = iterative(se=se, **kw)
        p = r["trace"]["pub974"]
        self.assertEqual((p["rounds"][0]["se_health_used"], p["worksheet_y"]["14"], p["worksheet_y"]["22"]),
                         (D("2880.00"), D(1625), D("5225.00")))
        lines = r["trace"]["schedule1"]["lines"]
        self.assertEqual((r["form1040"]["11a"], lines["17"], lines["21"], r["form1040"]["31"]),
                         ("50833.00", "2928.00", "2000.00", "672.00"))
        with self.assertRaises(FromDataError):   # the option without the flag
            iterative(se=dict(se, special_deductions=False), **kw)

    def test_special_instructions_ira_then_student_loan_with_worksheet_z(self):
        # IRA 3,000 (covered by a plan, under the phase-out) comes first in the Pub. 974 list. Round 1: 2,880 (as
        # above); IRA 3,000; Worksheet Y line 3 = 52,161 - 3,000 = 49,161 -> line 22 = 5,225; round 2 settles at 2,784;
        # student loan interest 2,000; Worksheet Z line 1 = 49,161, line 3 = 47,161 -> line 22 = 5,225. Final round:
        # AGI 60,000 - 4,239 - 2,532 - 3,000 - 2,000 = 48,229 (320%), PTC 5,868, 8,400 - 5,868 = 2,532; net PTC 1,068.
        se = {"specified_premiums": "8400", "aptc_attributable": "4800", "business_income": "60000",
              "specified_months": list(range(1, 13)), "special_deductions": ["student_loan", "ira"]}
        kw = setup("60000", "4239", "700", "750", "400")
        kw["schedule1"]["options"] = {
            "student_loan": {"interest_paid": "2000"},
            "ira": dict(you=dict(covered=True, age_50=False, contribution="3000"), earned_wages="0",
                        earned_self_employment="55761")}
        r = iterative(se=se, **kw)
        p = r["trace"]["pub974"]
        self.assertEqual([(x["deduction"], x["se_health_used"]) for x in p["rounds"]],
                         [("ira", D("2880.00")), ("student_loan", D("2784.00"))])
        self.assertEqual((p["worksheet_y"]["3"], p["worksheets_z"][0]["1"], p["worksheets_z"][0]["3"]),
                         (D("49161.00"), D("49161.00"), D("47161.00")))
        lines = r["trace"]["schedule1"]["lines"]
        self.assertEqual((r["form1040"]["11a"], lines["17"], lines["20"], lines["21"], r["form1040"]["31"]),
                         ("48229.00", "2532.00", "3000.00", "2000.00", "1068.00"))

    def test_refusals(self):
        kw = setup("60000", "4239", "700", "750", "400")
        se = {"specified_premiums": "8400", "aptc_attributable": "4800", "business_income": "60000",
              "specified_months": list(range(1, 13)), "special_deductions": False}
        for bad in (dict(se, special_deductions=True), dict(se, one_business=False), dict(se, specified_months=[13])):
            with self.assertRaises(FromDataError):
                iterative(se=bad, **kw)
        # Form 1040 alone still refuses Form 8962 with a Schedule 1 line 17 amount.
        kw["schedule1"]["part2"]["17"] = "1000"
        with self.assertRaises(FromDataError):
            form1040_from_data(**kw)


if __name__ == "__main__":
    unittest.main()
