"""Section 1446 installments (synthetic)."""
import unittest

from taxora.form1446_installments import calculate, due_dates
from taxora.individual_payroll import WorkpaperError, digest

Z = {"ordinary": "0", "gain_28_rate": "0", "unrecaptured_1250": "0", "adjusted_net_capital_gain": "0"}


def ecti(*ordinary):
    return [dict(Z, ordinary=o) for o in ordinary]


def q(**kw):
    x = {"tax_year": 2025, "year_start_month": 1, "full_twelve_month_year": True, "publicly_traded_partnership": False,
         "method": "annualized", "annualization_option": "standard", "form_8842_filed": False,
         "partners": [{"partner_id": "F1", "corporate": False, "cumulative_ecti": ecti("25", "25", "50", "75"),
                       "payments": ["0"] * 4}],
         "prior_year": None, "source_id": "src-1446", "reviewed": True}
    x.update(kw)
    return x


def run(x):
    return calculate(x, digest(x))


class Installments(unittest.TestCase):
    def test_even_income_matches_reg_example(self):
        # 1.1446-3(e)(4)(i) Example 1: $100 of ECTI at 37% is $37 of tax, $9.25 each installment.
        m = run(q())
        self.assertEqual([i["required"] for i in m["installments"]], ["9.25", "18.50", "27.75", "37.00"])
        p = q()
        p["partners"][0]["payments"] = ["9.25", "9.25", "0", "9.25"]
        m = run(p)
        # the reg subtracts what was paid, so the missed third installment carries into the fourth
        self.assertEqual([i["required"] for i in m["installments"]], ["9.25", "9.25", "9.25", "18.50"])
        self.assertEqual([i["shortfall"] for i in m["installments"]], ["0.00", "0.00", "9.25", "9.25"])
        self.assertTrue(any("underpaid" in r for r in m["review"]))

    def test_uneven_income_and_corporate_rate(self):
        x = q(partners=[{"partner_id": "C1", "corporate": True, "cumulative_ecti": ecti("0", "0", "60", "120"),
                         "payments": ["0", "0", "18.90", "14.70"]},
                        {"partner_id": "F1", "corporate": False,
                         "cumulative_ecti": [dict(Z, adjusted_net_capital_gain="100")] * 4,
                         "payments": ["20.00", "20.00", "0", "0"]}])
        m = run(x)
        # C1: 0, 0, 60*2*21% = 25.20 x 75% = 18.90, 120*4/3*21% = 33.60 - 18.90 = 14.70
        # F1: 400*20%*25% = 20, 50% of 80 = 40 less 20, 200*20%*75% = 30 less 40 -> 0, 133.33*20% = 26.67 less 40 -> 0
        self.assertEqual(m["by_partner"]["C1"][2]["installment"], "18.90")
        self.assertEqual(m["by_partner"]["C1"][3]["installment"], "14.70")
        self.assertEqual([r["installment"] for r in m["by_partner"]["F1"]], ["20.00", "20.00", "0.00", "0.00"])
        self.assertEqual(m["total_required"], "73.60")

    def test_certificate_reductions_follow_example_4(self):
        # 1.1446-6(e) Example 4 shape at today's 37%: annualized ECTI 5,000; a 4,500 certified NOL for the
        # first installment and 3,600 after the updated certificate; full amounts come off annualized ECTI.
        x = q()
        p = x["partners"][0]
        p["cumulative_ecti"] = ecti("1250", "1250", "2500", "3750")
        p["payments"] = ["46.25", "0", "0", "0"]
        cut = [dict(Z, ordinary=a) for a in ("4500", "3600", "3600", "3600")]
        p["reductions"] = [{"by_kind": c, "de_minimis_no_tax": False} for c in cut]
        m = run(x)
        self.assertEqual([r["installment"] for r in m["by_partner"]["F1"]][:2], ["46.25", "212.75"])
        p["reductions"][0]["de_minimis_no_tax"] = True
        self.assertEqual(run(x)["by_partner"]["F1"][0]["installment"], "0.00")
        p["reductions"][1]["by_kind"] = dict(Z, ordinary="5000.01")
        with self.assertRaises(WorkpaperError):
            run(x)

    def test_safe_harbor_dates_and_refusals(self):
        prior = {"total_1446_tax": "1000.01", "twelve_months": True, "return_timely_filed": True,
                 "ecti_at_least_half_of_current": True}
        x = q(method="prior_year_safe_harbor", prior_year=prior)
        x["partners"][0]["payments"] = ["300.00", "200.00", "250.00", "0"]
        m = run(x)
        self.assertEqual([i["required"] for i in m["installments"]], ["250.00", "250.01", "250.00", "250.00"])
        self.assertEqual([i["shortfall"] for i in m["installments"]], ["0.00", "0.01", "0.01", "250.01"])
        self.assertEqual(due_dates(2025, 1), ["2025-04-15", "2025-06-16", "2025-09-15", "2025-12-15"])
        self.assertEqual(due_dates(2025, 7)[3], "2026-06-15")
        for x in (q(publicly_traded_partnership=True), q(full_twelve_month_year=False),
                  q(annualization_option="option_1"),
                  q(method="prior_year_safe_harbor", prior_year=dict(prior, return_timely_filed=False)),
                  q(partners=[]),
                  q(partners=[{"partner_id": "F1", "corporate": False, "cumulative_ecti": ecti("1", "1", "1", "1"),
                               "payments": ["0"] * 3}])):
            with self.assertRaises(WorkpaperError):
                run(x)


if __name__ == "__main__":
    unittest.main()
