"""Cross-check of Form 2441 (2025) lines against PolicyEngine-US, pinned at commit
ab596b0733d1d9794b9f273103c1a84025ab19fe (AGPL-3.0; archive kept under Taxora/.artifacts/upstream).

Only parameter values and the limit formulas were read, to compare numbers. No PolicyEngine code is
copied here. Parameters compared (policyengine_us/parameters/gov/irs/credits/cdcc/):
  max.yaml 3000 per dependent; eligibility/max.yaml 2 dependents; phase_out/start.yaml 15000;
  phase_out/increment.yaml 2000; phase_out/rate.yaml 0.01; phase_out/max.yaml 0.35;
  phase_out/min.yaml 0.20 (2025; the amended 2026 structure is not in effect for 2025);
  preceding_credits.yaml = foreign tax credit only (Form 8978 not modeled).
Formulas: cdcc_limit = max(cap - dependent_care_assistance_exclusion, 0);
cdcc_credit_limit = max(income_tax_before_credits - preceding credits, 0).
"""
import math
import unittest
from decimal import Decimal

from taxora.form2441 import decimal_for_agi, credit
from taxora.form2441_part3 import part3
from taxora.form2441_worksheet import credit_limit


def pe_rate(agi):
    """PolicyEngine phase-out: 0.35 reduced by 0.01 per full or partial 2000 above 15000, floor 0.20."""
    agi = Decimal(agi)
    if agi <= 15000:
        return Decimal("0.35")
    increments = math.ceil((agi - 15000) / 2000)
    return max(Decimal("0.20"), Decimal("0.35") - Decimal("0.01") * increments)


class PolicyEngineCrossCheck(unittest.TestCase):
    def test_line8_decimal_matches_policyengine_phase_out(self):
        for agi in ("0", "15000", "15000.01", "17000", "17000.01", "19999.99", "20000",
                    "43000", "43000.01", "60000", "250000"):
            with self.subTest(agi=agi):
                self.assertEqual(decimal_for_agi(Decimal(agi)), pe_rate(agi))

    def test_line27_cap_matches_policyengine_per_dependent_max(self):
        # max 3000 per dependent, limited to 2 dependents.
        for persons, cap in ((1, "3000.00"), (2, "6000.00"), (3, "6000.00")):
            with self.subTest(persons=persons):
                r = part3(benefits_12="0", qualified_16="0", earned_18="0",
                          qualifying_persons=persons, column_d_total_30="0")
                self.assertEqual(r["27"], cap)

    def test_line29_matches_policyengine_cdcc_limit(self):
        # PE cdcc_limit = max(cap - dependent care exclusion, 0). Exclusion here is line 24 + line 25.
        r = part3(benefits_12="2000", qualified_16="5000", earned_18="50000", qualifying_persons=1,
                  column_d_total_30="4000")
        exclusion = Decimal(r["24"]) + Decimal(r["25"])
        pe_limit = max(Decimal("3000") - exclusion, Decimal("0"))
        self.assertEqual(Decimal(r["29"]), pe_limit)

    def test_line10_matches_policyengine_credit_limit(self):
        # PE cdcc_credit_limit = max(income tax before credits - foreign tax credit, 0).
        for tax, ftc in (("4000.00", "150.00"), ("250.00", "300.00"), ("300.00", "300.00")):
            with self.subTest(tax=tax, ftc=ftc):
                pe = max(Decimal(tax) - Decimal(ftc), Decimal("0"))
                r = credit_limit(form1040_line18=tax, schedule3_line1=ftc)
                self.assertEqual(Decimal(r["10"]), pe)

    def test_credit_uses_policyengine_rate_and_cap(self):
        # AGI 60,000, one qualifying person, expenses 5,000, earned 50,000: rate 0.20, line 3 = 3000.
        out = credit(qualified_expenses="5000", qualifying_persons=1, earned_income="50000",
                     agi="60000", tax_limit="1000")
        self.assertEqual(out["3"], "3000.00")
        self.assertEqual(out["8"], format(pe_rate("60000"), ".2f"))
        self.assertEqual(out["9a"], "600.00")
        self.assertEqual(out["11"], "600.00")


if __name__ == "__main__":
    unittest.main()
