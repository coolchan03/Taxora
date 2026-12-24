"""Form 8990 joined to Form 1120-S page 1 line 13 (synthetic facts; ATS scenario 5 page 1).

Hand checks from the 2025 Form 8990 (Rev. 12-2025) lines 5-31 and Part III lines 38-42 and the
December 2025 Instructions for Form 8990 (line 6 for an S corporation is Schedule K line 18 with
all business interest allowed; the limit and carryforward stay with the corporation).
"""
from decimal import Decimal as D
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_form1120s_return import ats5  # noqa: E402

from taxora.form1120s_interest import limit  # noqa: E402
from taxora.form1120s_return import build  # noqa: E402
from taxora.individual_payroll import WorkpaperError  # noqa: E402


def raw(**over):
    out = {"current_business_interest": "100000", "floor_plan_interest": "0", "carryforward_from_2024": "0",
           "business_interest_income": "0", "excepted_interest_expense": "2000",
           "avg_gross_receipts": "40000000", "tax_shelter": False, "adjustments": {}}
    out.update(over)
    return out


class Limit(unittest.TestCase):
    def test_binding_limit(self):
        # line 6 = final K line 18 50,000 - final line 22 45,000 + line 22 with all interest 20,000.
        r = limit(raw(), full_page={"22": D("20000")}, k18_final=D("50000"), line22_final=D("45000"),
                  line11_default=D("10000"))
        lines = r["lines"]
        self.assertEqual(lines["6"], "25000.00")
        self.assertEqual(lines["22"], "135000.00")       # 25,000 + 100,000 interest + 10,000 depreciation
        self.assertEqual(lines["26"], "40500.00")        # 30%
        self.assertEqual(lines["30"], "40500.00")
        self.assertEqual(lines["31"], "59500.00")        # carried by the corporation to 2026
        self.assertEqual(r["line13"], D("42500.00"))     # allowed + excepted interest
        self.assertEqual(r["part_iii"]["41"], D("0.00"))

    def test_binding_limit_2024(self):
        # Form 8990 (Rev. December 2022) for 2024: line 11 is reserved, so the 10,000 of depreciation isn't added
        # back: ATI 125,000, line 26 37,500 allowed, 62,500 carried forward.
        r = limit(raw(), full_page={"22": D("20000")}, k18_final=D("50000"), line22_final=D("45000"),
                  line11_default=D("10000"), tax_year=2024)
        self.assertEqual((r["lines"]["11"], r["lines"]["22"], r["lines"]["26"], r["lines"]["31"]),
                         ("0.00", "125000.00", "37500.00", "62500.00"))
        self.assertEqual(r["line13"], D("39500.00"))

    def test_excess_business_interest_income(self):
        r = limit(raw(current_business_interest="1000", business_interest_income="5000",
                      excepted_interest_expense="0"),
                  full_page={"22": D("20000")}, k18_final=D("20000"), line22_final=D("20000"),
                  line11_default=D("0"))
        self.assertEqual(r["part_iii"]["42"], D("4000.00"))   # line 25 - lines 1-3
        self.assertEqual(r["line13"], D("1000.00"))

    def test_small_business_takes_the_carryforward(self):
        r = limit(raw(avg_gross_receipts="1000000", carryforward_from_2024="7000", excepted_interest_expense="0"),
                  full_page={"22": D("0")}, k18_final=D("0"), line22_final=D("0"), line11_default=D("0"))
        self.assertTrue(r["small_business"])
        self.assertEqual(r["line13"], D("107000.00"))

    def test_refusals(self):
        for line in ("8", "9", "10", "14", "19"):
            with self.assertRaises(ValueError):
                limit(raw(adjustments={line: "1"}), full_page={"22": D("0")}, k18_final=D("0"),
                      line22_final=D("0"), line11_default=D("0"))


class InTheReturn(unittest.TestCase):
    def q(self):
        q = ats5()
        del q["page1"]["interest"]
        q["form_8990"] = raw(current_business_interest="13220", excepted_interest_expense="0")
        return q

    def test_ats5_with_form_8990(self):
        r = build(self.q())
        f = r["form_8990"]
        # Schedule K line 18 80,032 + interest 13,220 + page 1 line 14 depreciation 1,019 = ATI 94,271.
        self.assertEqual(f["lines"]["6"], "80032.00")
        self.assertEqual(f["lines"]["22"], "94271.00")
        self.assertEqual(f["lines"]["26"], "28281.30")
        self.assertEqual(f["line13"], D("13220.00"))      # not binding: page 1 unchanged
        # Part III: line 39 = 28,281.30 - 13,220 = 15,061.30; line 41 = 94,271 x 15,061.30 / 28,281.30.
        self.assertEqual(f["part_iii"]["41"], D("50204.33"))
        self.assertEqual(r["k1_box17_163j"], {"SH1": {"AA": "25102.17"}, "SH5": {"AA": "25102.16"}})

    def test_interest_and_form_8990_both_given(self):
        q = self.q()
        q["page1"]["interest"] = "13220"
        with self.assertRaisesRegex(WorkpaperError, "figured from form_8990"):
            build(q)

    def test_binding_limit_must_match_the_allocation(self):
        q = self.q()
        q["form_8990"]["adjustments"] = {"17": "80000"}   # non-business income: ATI 14,271, limit 4,281.30
        with self.assertRaisesRegex(WorkpaperError, "after the Form 8990 limit"):
            build(q)


if __name__ == "__main__":
    unittest.main()
