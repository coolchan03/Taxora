"""Form 1065 page 1 line 26, BBA AAR imputed underpayment (2025 i1065 line 26: the IU, estimated
interest and estimated penalties). Synthetic; the IU workpaper reproduces 301.6225-1(h) Example 3
(IU 144.00 at 40 percent)."""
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
