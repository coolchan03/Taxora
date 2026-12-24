import unittest
from decimal import Decimal as D

from taxora.form6765_research_credit import qre_summary, research_credit


def reg(**kw):
    base = dict(method="regular", qres="450000", basic_research_payments="40000", base_period_amount="10000",
                fixed_base_percentage="0.03", average_gross_receipts="5000000", reviewed=True)
    base.update(kw)
    return research_credit(**base)


def asc(**kw):
    base = dict(method="asc", qres="450000", basic_research_payments="40000", base_period_amount="10000",
                prior_three_year_qres="600000", reviewed=True)
    base.update(kw)
    return research_credit(**base)


class Form6765Tests(unittest.TestCase):
    def test_section_f(self):
        s = qre_summary(wages="300000", supplies="50000", computer_rental="0", contract_research="100000")
        self.assertEqual(s["line48"], D("450000.00"))

    def test_regular_credit(self):
        r = reg()
        self.assertEqual(r["line8"], D("150000.00"))
        self.assertEqual(r["line9"], D("300000.00"))
        self.assertEqual(r["line10"], D("225000.00"))
        self.assertEqual(r["line12"], D("255000.00"))   # 30,000 + 225,000
        self.assertEqual(r["line13"], D("51000.00"))
        self.assertEqual(reg(elect_280c=True)["line13"], D("40290.00"))

    def test_asc_with_and_without_prior_qres(self):
        r = asc()
        self.assertEqual((r["line19"], r["line22"], r["line23"], r["line24"], r["line25"]),
                         (D("6000.00"), D("100000.00"), D("350000.00"), D("49000.00"), D("55000.00")))
        self.assertEqual(asc(elect_280c=True)["line26"], D("43450.00"))
        n = asc(prior_three_year_qres=None)
        self.assertEqual(n["line24"], D("27000.00"))
        self.assertEqual(n["line25"], D("33000.00"))

    def test_section_c_and_form_3800_routing(self):
        r = reg(wages_also_in_8932="1000", flow_through_credit="2000")
        self.assertEqual(r["line28"], D("50000.00"))
        self.assertEqual(r["line30"], D("52000.00"))
        self.assertEqual((r["form3800_line"], r["form3800_amount"]), ("1c", D("52000.00")))
        self.assertEqual(reg(eligible_small_business=True)["form3800_line"], "4i")

    def test_estate_trust_allocation(self):
        r = reg(entity="estate_or_trust", allocated_to_beneficiaries="20000")
        self.assertEqual(r["line32"], D("31000.00"))

    def test_payroll_election(self):
        s = reg(entity="partnership_or_s_corporation", eligible_small_business=True, payroll_election=True, payroll_amount="250000")
        self.assertEqual(s["line36"], D("51000.00"))      # smaller of line 28 (51,000) or line 34 (250,000)
        self.assertEqual(s["schedule_k_credit"], D("0.00"))
        o = reg(eligible_small_business=True, payroll_election=True, payroll_amount="250000", gbc_carryforward="40000")
        self.assertEqual(o["line36"], D("40000.00"))

    def test_refusals(self):
        cases = (dict(fixed_base_percentage="0.17"), dict(controlled_group=True), dict(method="x"), dict(qres="-1"),
                 dict(payroll_election=True, payroll_amount="1"), dict(allocated_to_beneficiaries="5"),
                 dict(eligible_small_business=True, payroll_election=True, payroll_amount="600000"),
                 dict(eligible_small_business=True, payroll_election=True, payroll_amount="0"), dict(reviewed=False))
        for kw in cases:
            with self.assertRaises(ValueError, msg=str(kw)):
                reg(**kw)


class Form6765RevisionTests(unittest.TestCase):
    """Owner decision (KNOWN_ISSUES.md V1-6765): 2025 uses the Rev. December 2024 Form 6765 only."""

    def test_module_cites_december_2024_revision(self):
        import taxora.form6765_research_credit as m
        self.assertIn("Rev. December 2024", m.__doc__)
        self.assertNotIn("Rev. December 2025", m.__doc__)

    def test_field_map_cites_december_2024_revision(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        text = (root / "data/pdf_field_maps/6765-2025.json").read_text(encoding="utf-8")
        self.assertIn("Rev. December 2024", text)
        self.assertNotIn("Rev. December 2025", text)


if __name__ == "__main__":
    unittest.main()
