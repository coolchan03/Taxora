"""Form 8866 (Rev. 12-2025) for a pass-through entity (synthetic, hand-checked): line 6 = line 2 x 37% for an
individual-held entity; line 2 of 10,000 for 2022 gives 3,700, and its first accrual period at 7% to March 15,
2024 gives 268.86 (the same daily compounding as tests/test_form8697_smim.py)."""
from decimal import Decimal as D
import unittest

from taxora.form8866_passthrough import passthrough
from taxora.individual_payroll import WorkpaperError
from test_form8697_smim import P


def year(**over):
    out = {"year_ended": "2022-12-31", "return_due_date": "2023-03-15", "line2": "10000", "accrual_periods": P}
    out.update(over)
    return out


class Form8866(unittest.TestCase):
    def test_line_6_and_interest(self):
        r = passthrough(years=[year()], held_by_individuals=True, recomputation_year_due_date="2026-03-15")
        c = r["columns"][0]
        self.assertEqual(c["6"], D("3700.00"))
        self.assertEqual(c["accrual"][0]["interest"], D("268.86"))
        self.assertEqual(r["10"], c["7"])
        r = passthrough(years=[year(line2="-10000")], held_by_individuals=False,
                        recomputation_year_due_date="2026-03-15")
        self.assertEqual((r["columns"][0]["6"], r["10"]), (D("-2100.00"), D("0.00")))
        self.assertGreater(r["9a"], D("0"))

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            passthrough(years=[year(), year(), year()], held_by_individuals=True,
                        recomputation_year_due_date="2026-03-15")

    def test_form1065_line_25(self):
        from taxora.form1065_return import build
        from test_form1065_return import return_input
        q = return_input()
        q["form_8866"] = {"years": [year()], "held_by_individuals": True, "recomputation_year_due_date": "2026-03-15"}
        q["tax_payment"]["25"] = f"{passthrough(**q['form_8866'])['10']:.2f}"
        self.assertEqual(build(q)["forms"]["form_8866"]["10"], passthrough(**q["form_8866"])["10"])
        self.assertIn("Rev. November 2018", build(q, tax_year=2024)["forms"]["form_8866"]["source"])


if __name__ == "__main__":
    unittest.main()


class Form1120SLine23c(unittest.TestCase):
    def test_look_back_interest_on_line_23c(self):
        from test_form1120s_return import ats5, rebuild
        q = ats5()
        q["form_8866"] = {"years": [year()], "held_by_individuals": True, "recomputation_year_due_date": "2026-03-15"}
        owed = passthrough(**q["form_8866"])["10"]
        with self.assertRaises(WorkpaperError):    # line 23c other taxes is 0 in the ATS scenario
            rebuild(q)
        q["page1"]["other_line23c_taxes"] = f"{owed:.2f}"
        self.assertEqual(rebuild(q)["page1"]["23c"], owed)

    def test_look_back_interest_on_line_23c_2024(self):
        # i1120s (2024), line 23c, has the same "From Form 8866" entry; Form 8866 (Rev. November 2018).
        from test_form1120s_return import ats5_2024
        from taxora.form1120s_return import build
        q = ats5_2024()
        q["form_8866"] = {"years": [year(accrual_periods=P[:2])], "held_by_individuals": True,
                          "recomputation_year_due_date": "2025-03-15"}
        owed = passthrough(**q["form_8866"])["10"]
        q["page1"]["other_line23c_taxes"] = f"{owed:.2f}"
        self.assertEqual(build(q, tax_year=2024)["page1"]["23c"], owed)
