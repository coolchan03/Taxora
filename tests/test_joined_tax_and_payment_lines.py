"""Joined tax and payment lines (synthetic): Form 1065 page 1 line 26, BBA AAR imputed underpayment
(2025 i1065 line 26: the IU, estimated interest and estimated penalties; the IU workpaper reproduces
301.6225-1(h) Example 3, IU 144.00 at 40 percent); Form 1065 line 29 and Form 1120-S line 24d, the elective
payment amount from Form 3800 Part III line 6 column (h)."""
import unittest

from taxora.form1065_return import build
from taxora.imputed_underpayment import SCOPE
from taxora.individual_payroll import WorkpaperError, digest
from test_form1065_return import return_input
from test_imputed_underpayment import adj


def workpaper():
    adjs = [adj("a", "residual", "ordinary", "200.00"), adj("b", "residual", "ltcg", "75.00"),
            adj("c", "residual", "ltcl", "50.00"), adj("d", "residual", "depreciation", "30.00"),
            adj("e", "credit", "credit", "2.00", "credit")]
    return {"reviewed_year": 2019, "highest_rate_percent": "40", "adjustments": adjs,
            "scope": dict.fromkeys(SCOPE, True), "source_id": "ws-aar", "reviewed": True}


class Line26(unittest.TestCase):
    def test_iu_interest_and_penalties(self):
        # 144.00 + 12.50 interest + 0 penalties = 156.50 on line 26; line 28 = 156.50.
        q = return_input()
        w = workpaper()
        q["aar_imputed_underpayment"] = {"workpaper": w, "digest": digest(w), "estimated_interest": "12.50",
                                         "estimated_penalties": "0.00"}
        q["tax_payment"]["26"] = "156.50"
        out = build(q)
        self.assertEqual(str(out["forms"]["aar_line26"]["line26"]), "156.50")
        # The 2024 Form 1065 line 26 and i1065 (2024) are the same; the IU follows Regulations 301.6225-1.
        self.assertEqual(str(build(q, tax_year=2024)["forms"]["aar_line26"]["line26"]), "156.50")
        q["tax_payment"]["26"] = "144.00"
        with self.assertRaises((ValueError, WorkpaperError)):
            build(q)

    def test_line26_without_the_workpaper_is_refused(self):
        q = return_input()
        q["tax_payment"]["26"] = "1.00"
        with self.assertRaises((ValueError, WorkpaperError)):
            build(q)


if __name__ == "__main__":
    unittest.main()


class Line29(unittest.TestCase):
    def test_elective_payment_from_form_3800_part_iii(self):
        # Column (h) of Part III line 6: one line 1c item with 400.00 elected (synthetic).
        q = return_input()
        q["form3800_part3"] = {"items": [{"line": "1c", "passive": "0", "passive_allowed": "0", "nonpassive": "500",
                                          "passive_transfer": "0", "nonpassive_transfer": "0", "epe": "400",
                                          "applied": "0"}]}
        q["tax_payment"]["29"] = "400.00"
        self.assertEqual(str(build(q)["forms"]["form3800_part3"]["totals"]["6"]["h"]), "400.00")
        # The 2024 Form 3800 Part III has the same lines and columns, and the 2024 Form 1065 line 29 reads the same.
        self.assertEqual(str(build(q, tax_year=2024)["forms"]["form3800_part3"]["totals"]["6"]["h"]), "400.00")
        q["tax_payment"]["29"] = "0.00"
        with self.assertRaises((ValueError, WorkpaperError)):
            build(q)


class Form1120SLine24d(unittest.TestCase):
    def test_line_24d_ties_to_form_3800(self):
        from test_form1120s_return import ats5, rebuild
        q = ats5()
        q["form3800_part3"] = {"items": [{"line": "1c", "passive": "0", "passive_allowed": "0", "nonpassive": "500",
                                          "passive_transfer": "0", "nonpassive_transfer": "0", "epe": "400",
                                          "applied": "0"}]}
        with self.assertRaises(WorkpaperError):    # line 24d is 0 in the ATS scenario
            rebuild(q)
        q["page1"]["elective_payment_3800"] = "400"
        self.assertEqual(str(rebuild(q)["form3800_part3"]["totals"]["6"]["h"]), "400.00")

    def test_line_24d_2024(self):
        from test_form1120s_return import ats5_2024
        from taxora.form1120s_return import build
        q = ats5_2024()
        q["form3800_part3"] = {"items": [{"line": "1c", "passive": "0", "passive_allowed": "0", "nonpassive": "500",
                                          "passive_transfer": "0", "nonpassive_transfer": "0", "epe": "400",
                                          "applied": "0"}]}
        q["page1"]["elective_payment_3800"] = "400"
        self.assertEqual(str(build(q, tax_year=2024)["form3800_part3"]["totals"]["6"]["h"]), "400.00")


class Form1120SLine24c(unittest.TestCase):
    def test_line_24c_ties_to_form_4136(self):
        # The HOA fuel sample's Form 4136 credit is 66.90 (tests/test_hoa_4136.py).
        from test_form1120s_return import ats5, rebuild
        from tests.test_hoa_4136 import fuel_sample
        q = ats5()
        q["form_4136"] = fuel_sample()["form_4136"]
        with self.assertRaises(WorkpaperError):    # line 24c is 0 in the ATS scenario
            rebuild(q)
        q["page1"]["fuel_credit"] = "66.90"
        self.assertEqual(str(rebuild(q)["form_4136"]["total"]), "66.90")
        del q["form_4136"]
        self.assertTrue(any("Form 4136" in i for i in rebuild(q)["open_items"]))


class Form1120SLine25(unittest.TestCase):
    def test_line_25_ties_to_form_2220(self):
        # ATS scenario 5 has no line 23c tax, so Form 2220 line 3 is under $500 and the penalty is zero.
        from test_form1120s_return import ats5, rebuild
        q = ats5()
        q["form_2220"] = {"tax_year_begins": "2025-01-01", "tax_year_ends": "2025-12-31", "line_2a": "0",
                          "line_2b": "0", "line_2c": "0", "prior_year": None, "payments": []}
        r = rebuild(q)
        self.assertFalse(r["form_2220"]["required"])
        q["page1"]["estimated_penalty"] = "10"
        with self.assertRaises(WorkpaperError):
            rebuild(q)
        q["page1"]["estimated_penalty"] = "0"
        q["form_2220"]["camt"] = "0"
        with self.assertRaises(WorkpaperError):
            rebuild(q)

    def test_line_25_2024(self):
        from test_form1120s_return import ats5_2024
        from taxora.form1120s_return import build
        q = ats5_2024()
        q["form_2220"] = {"tax_year_begins": "2024-01-01", "tax_year_ends": "2024-12-31", "line_2a": "0",
                          "line_2b": "0", "line_2c": "0", "prior_year": None, "payments": []}
        r = build(q, tax_year=2024)
        self.assertFalse(r["form_2220"]["required"])
        q["form_2220"]["tax_year_begins"] = "2025-01-01"
        q["form_2220"]["tax_year_ends"] = "2025-12-31"
        with self.assertRaisesRegex(WorkpaperError, "beginning in 2024|month in 2024"):
            build(q, tax_year=2024)


class Form1065Line27(unittest.TestCase):
    def test_other_taxes_statement(self):
        q = return_input()
        q["other_taxes_statement"] = [{"purpose": "Prevailing wage and apprenticeship penalty (Form 4255)",
                                       "amount": "250.00"}]
        q["tax_payment"]["27"] = "250.00"
        self.assertEqual(str(build(q)["forms"]["other_taxes_statement"]["total"]), "250.00")
        q["other_taxes_statement"][0]["purpose"] = " "
        with self.assertRaises(WorkpaperError):
            build(q)
