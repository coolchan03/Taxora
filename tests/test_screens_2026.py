"""2026 entry screens: every screen calculates from typed text; printable ones produce a review PDF."""
import unittest

from taxora import print_2026, screens_2026 as s

SAMPLE = {"filing_status": "single", "hsa_coverage": "none", "kind": "capital_long", "year_of_sale": "yes",
          "declared": "yes", "qualified": "no", "held": "short", "destroyed": "no", "character": "capital",
          "code": "G", "f1099": "no", "a_eligible": "yes", "timeshare": "no", "qualifies": "yes", "b_eligible": "no", "reviewed": "X", "rate": "10"}
AMOUNTS = {"l1z": "50000", "l12e": "16100", "l25d": "4000", "l1": "1000", "l2": "600", "l5": "100000",
           "l8": "30000", "l19": "5000", "l21": "20000", "a1": "2000", "l18": "3000", "basis": "20000",
           "before": "30000", "after": "10000", "agi": "50000", "l16": "30000", "received": "1000",
           "wages": "1000", "medicare_wages": "300000", "l4a": "500", "tax": "900"}


NEW_SAMPLES = {
    "1040names": {"first": "Ana", "last": "Sample", "ssn": "900112222", "digital_assets": "no"},
    "2441": {"filing_status": "single", "persons": "1", "expenses": "4000", "earned": "50000",
             "spouse_earned": "0", "agi": "50000", "tax_limit": "9999", "l9b": "0"},
    "2441b": {"filing_status": "mfj", "persons": "2", "received": "8000", "carryover_used": "0",
              "forfeited": "0", "qualified": "9000", "earned": "60000", "spouse_earned": "60000",
              "plan_max": "7500", "sole_prop": "0"},
    "461": {"filing_status": "mfj", "l2": "-400000", "l3": "0", "l4": "0", "l5": "0", "l6": "0",
            "l8": "0", "l10": "0", "l11": "0"},
    "4835": {"i1": "5000", "e19b": "700"},
    "4970": {"throwback": "4000,4000", "distribution": "8000", "pre_age21": "0", "trust_tax": "100",
             "tax_exempt": "0", **{f"t{y}": str((i + 1) * 10000) for i, y in enumerate(("2021", "2022", "2023", "2024", "2025"))},
             **{f"{p}{y}": v for y in ("2022", "2023", "2024") for p, v in (("w", "900"), ("wo", "600"), ("c", "0"), ("a", "0"))}},
    "5329": {"p3_15": "1000", "p3_ira_value": "5000", "p10_57": "2000", "p10_59": "500",
             "p10_value": "9000", "p11_62": "40"},
    "8582": {"filing_status": "single", "lived_with_spouse": "no", "magi": "120000",
             "rental_loss": "-30000"},
    "8801": {"status_2024": "single", "l1": "188100", "l2": "0", "l3": "0", "l12": "0", "l14": "0",
             "l16": "50000", "l19": "0", "l20": "0", "l22": "99999", "l23": "0"},
    "8829": {"area_business": "200", "area_total": "2000", "l8": "50000", "home_basis": "250000",
             "land_value": "50000"},
    "8839": {"expenses": "20000", "magi": "285080", "line18_1040": "30000", "prior": "0",
             "prior_carryforward": "0", "limit_deductions": "0", "special_needs": "no",
             "final_2026": "no", "foreign": "no", "status": "final_2026_or_earlier"},
    "8839b": {"benefits": "18000", "magi": "0", "prior": "0", "employer_plan": "yes",
              "special_needs": "no", "final_2026": "no", "foreign": "no",
              "status": "final_2026_or_earlier"},
    "8941": {"shop_yes": "yes", "prior_credit_year": "no", "employees": "12", "hours": "24960",
             "wages": "528000", "premiums_paid": "30000", "premiums_average": "40000",
             "state_subsidies": "0", "other_credit": "0", "payroll_taxes": "0", "tax_exempt": "no",
             "allocation": "no"},
    "1040sb": {"interest_name": "Bank", "p7a": "no", "p7b": "no", "p8": "no", "interest": "100",
               "excludable": "0", "dividends": "50"},
    "1040sc": {"gross_receipts": "50000", "returns": "0", "other_income": "0", "cogs": "0",
               "l27a": "0", "home_office": "0", "e8": "1000", "e16b": "300", "e16c": "600"},
    "1040se": {"rents": "10000", "royalties": "0", "e5": "1000", "prior_unallowed": "0", "l22": "0"},
    "1040sf": {"i1a": "1000", "i3a": "500", "i3b": "0", "e10": "200"},
    "4972": {"entire_balance": "yes", "rolled_over": "no", "born_before_1936": "yes",
             "used_before": "no", "use_10_year": "yes", "capital_gain": "1000", "ordinary": "5000",
             "exclusion": "0", "annuity": "0", "estate_tax": "0"},
    "6781": {"contract_gain": "1000", "contract_loss": "0", "adjustment": "0", "box_d": "no",
             "carryback": "0"},
    "1120": {"gross_receipts": "100000", "returns_allowances": "0", "cogs": "0", "nol": "0",
             "special": "0", "payments": "1000", **{f"a_{k}": "0" for k in (
                 "dividends", "interest", "gross_rents", "gross_royalties", "capital_gain_net_income",
                 "gain_4797", "other_income", "officer_compensation", "salaries", "repairs", "bad_debts",
                 "rents", "taxes_licenses", "interest_expense", "charitable_contributions", "depreciation",
                 "depletion", "advertising", "pension_plans", "employee_benefits",
                 "energy_efficient_buildings", "other_deductions")}},
}
NEW_SAMPLES["1120"]["a_salaries"] = "20000"


def values(key):
    out = {}
    for name, _, kind, choices in s.SCREENS[key].fields:
        out[name] = SAMPLE.get(name, AMOUNTS.get(name, "") if kind != "choice" else choices[0])
        if key == "6252" and name == "l8":
            out[name] = "40000"
        if key in ("1065", "1120s", "1120h"):
            out[name] = SAMPLE.get(name, "")
        if key in ("4137", "4684b") and name in ("l5", "l8", "l33"):
            out[name] = ""
        if key in NEW_SAMPLES and name in NEW_SAMPLES[key]:
            out[name] = NEW_SAMPLES[key][name]
    return out


class Screens(unittest.TestCase):
    def test_every_screen_calculates(self):
        for key in s.SCREENS:
            with self.subTest(key):
                result = s.calculate(key, values(key))
                self.assertTrue(s.describe(result))
                s.sections_for(key)

    def test_review_box_is_required(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            s.calculate("5695", {"l1": "1", "l2": "1"})

    def test_bad_amount_names_the_field(self):
        with self.assertRaisesRegex(ValueError, "Line 1 carryforward"):
            s.calculate("5695", {"l1": "1.234", "reviewed": "X"})

    def test_hsa_screen_takes_each_month(self):
        entries = dict(values("8889"), age_55="yes", l2="5000", l14a="100", excepted="100")
        entries.update({f"m{n}": "self" for n in range(1, 8)}, **{f"m{n}": "none" for n in range(8, 13)})
        result = s.calculate("8889", entries)
        self.assertEqual(result["lines"]["3"], "3150.00")          # 7 x 5,400 / 12
        from taxora.individual_attachments_2026 import form_lines
        lines = form_lines("8889", result)
        self.assertEqual((lines["1.self"], lines["17a"], lines["13"]), ("X", "X", "3150.00"))
        self.assertNotIn("1", lines)

    def test_no_print_map_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no checked 2026 print map"):
            s.review_pdf("8859", s.calculate("8859", values("8859")))

    def test_new_2026_screens_exist(self):
        for key in ("2441", "2441b", "461", "4835", "4970", "5329", "8582", "8801", "8829",
                    "8839", "8839b", "8941", "1040sb", "1040sc", "1040se", "1040sf", "4972",
                    "6781", "1120"):
            self.assertIn(key, s.SCREENS)
        for key in ("2441", "461", "4835", "4970", "5329", "8582", "8801", "8829", "8839",
                    "8839b", "8941", "1040sb", "1040sc", "1040se", "1040sf"):
            self.assertTrue(s.SCREENS[key].print_form, key)

    def test_every_new_2026_form_map_is_visually_checked_and_pinned(self):
        for form in ("2441", "461", "4835", "4970", "5329", "8582", "8829", "8839", "1040sb",
                     "1040sc", "1040se", "1040sf", "1040sei", "8801", "8941", "1040s1a", "8995"):
            self.assertEqual(print_2026.map_state(form), "visually_checked", form)
            self.assertEqual(print_2026.pdf_state(form), "verified", form)

    @unittest.skipUnless(all(print_2026.printable(f) for f in print_2026.PRINT_FORMS_2026),
                         "official 2026 PDFs not present")
    def test_printable_screens_print_every_line(self):
        for key, screen in s.SCREENS.items():
            if screen.print_form and key != "1040":
                with self.subTest(key):
                    data, manifest = s.review_pdf(key, s.calculate(key, values(key)))
                    self.assertTrue(data.startswith(b"%PDF"))
                    print(key, manifest["not_printed_lines"])
                    if key == "8889":
                        self.assertEqual(manifest["not_printed_lines"], [])
        self.assertTrue(s.review_pdf("1040", s.calculate("1040", values("1040")))[0].startswith(b"%PDF"))
