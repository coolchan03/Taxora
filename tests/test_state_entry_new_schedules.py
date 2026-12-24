"""The state entry screens reach the schedules added on 2026-12-24 through named boxes (no typed JSON)."""
import unittest

from taxora import entry_states, release_scope

BASE = {"filing_status": "single", "federal_agi": "100000", "reviewed": "1"}


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NewScheduleBoxes(unittest.TestCase):
    def test_boxes_reach_each_schedule(self):
        c = entry_states.compute
        r = c("CT CT-1040", {**BASE, "amt_schedule.lines.1": "700000", "amt_schedule.federal_line7": "171706"})
        self.assertEqual(r["9"], r["ct_6251"]["23"])
        r = c("CT CT-1040", {**BASE, "ct2210.prior_year_tax": "1000"})
        self.assertEqual(r["29"], r["ct_2210"]["17"])
        r = c("MN Form M1", {**BASE, "m15.prior_year_tax": "1000", "m15.regular_method.paid.a": "2025-06-16"})
        self.assertEqual((r["27"], r["schedule_m15"]["17A"].isoformat()), (r["schedule_m15"]["22"], "2025-06-16"))
        r = c("MN Form M1", {**BASE, "m1mt.lines.2": "300000"})
        self.assertEqual(r["11"], r["schedule_m1mt"]["29"])
        r = c("WI Form 2", {"federal_taxable_income": "48400", "schedule_nr_lines.1.a": "30000", "schedule_nr_lines.1.c": "30000",
                            "schedule_nr_lines.5.a": "20000", "schedule_nr_lines.5.b": "20000", "reviewed": "1"})
        self.assertEqual((r["4"], r["5"]), (28400, 20000))
        r = c("AR AR1000F", {"filing_status": "1", "income.8.a": "120000", "payments.39a.amount": "1000",
                             "ar2210.prior_year_tax": "2000", "ar2210.paid.D.1.date": "2026-02-14", "reviewed": "1"})
        self.assertEqual(r["52b"], r["ar2210"]["17"])
        r = c("NY IT-201", {**BASE, "it2105_9.prior_year_tax": "20000", "it2105_9.regular_method.payments.1.date": "2025-04-26",
                            "it2105_9.regular_method.payments.1.amount": "3000"})
        self.assertEqual(r["81"], r["it2105_9"]["penalty"])
        r = c("NY IT-201", {"filing_status": "single", "federal_agi": "65000", "reviewed": "1",
                            "it112r.1.column_a.1": "65000", "it112r.1.column_b.1": "20000", "it112r.1.line24a": "900"})
        self.assertEqual((r["41"], r["it112r"][0]["34"]), (900, 900))
        r = c("NY IT-201", {"filing_status": "single", "federal_agi": "5000", "reviewed": "1",
                            "it214.same_residence_six_months": "1", "it214.property_taxes": "900"})
        self.assertEqual(r["67"], 75)
        r = c("NY IT-201", {**BASE, "it272.students.1.expenses": "12000", "it272.students.1.undergraduate": "1",
                            "it272.students.1.dependent_on_this_return": "1"})
        self.assertEqual(r["68"], 400)
        r = c("DC D-40", {**BASE, "schedule_elc.1.amount_paid": "18000", "schedule_elc.1.claimed_as_your_dependent": "1",
                          "schedule_elc.1.under_4_on_sept_30": "1", "schedule_elc.1.licensed_facility": "1"})
        self.assertEqual(r["schedule_u"]["r2"], 1200)
        yes = {f"schedule_n.{k}": "1" for k in ("dc_resident", "age_18_to_30", "parent_of_minor_living_elsewhere",
                                                 "court_ordered_support", "order_in_effect_183_days",
                                                 "paid_through_government_unit", "paid_all_support_due")}
        r = c("DC D-40", {"filing_status": "single", "federal_agi": "20000", "reviewed": "1", "schedule_n.children": "1", **yes})
        self.assertEqual(r["schedule_u"]["r1"], 4328)
        months = {f"schedule_hsr.1.m{m}": "1" for m in range(1, 13)}
        r = c("DC D-40", {"filing_status": "single", "federal_agi": "60000", "reviewed": "1", "schedule_hsr.1.adult": "1", **months})
        self.assertEqual(r["25"], 1125)
        r = c("CO DR 0104CR", {"reviewed": "1", "dr0104cn.federal_agi": "80000", "dr0104cn.children_born_2020_or_later": "1",
                               "dr0104cn.children_born_2009_to_2019": "1"})
        self.assertEqual(r["1"], 609)
        r = c("CO DR 0104CR", {"reviewed": "1", "dr0347.federal_agi": "45000", "dr0347.children.1.year_of_birth": "2020",
                               "dr0347.children.1.expenses": "4000", "dr0347.earned_income": "45000",
                               "dr0347.federal_1040_line18": "2000", "dr0347.federal_2441_line11": "600"})
        self.assertEqual(r["2"], 300)
        r = c("CO DR 0104CR", {"reviewed": "1", "dr0104tn.lines.1": "15000", "dr0104tn.federal_agi": "15000",
                               "dr0104tn.qualifying_children": "1", "dr0104tn.checklist_met": "1"})
        self.assertEqual(r["9"], 2164)
        fa = {"nd1fa.elected_farm_income": "90000", "nd1fa.base_taxable_income.y2022": "30000",
              "nd1fa.base_taxable_income.y2023": "40000", "nd1fa.base_taxable_income.y2024": "50000",
              "nd1fa.base_tax.y2022": "330", "nd1fa.base_tax.y2023": "0", "nd1fa.base_tax.y2024": "56"}
        r = c("ND ND-1", {"filing_status": "single", "federal_agi": "150000", "federal_taxable_income": "150000",
                               "reviewed": "1", **fa})
        self.assertEqual(r["20"], 1804)
        r = c("NY IT-201", {"filing_status": "single", "federal_agi": "5000", "reviewed": "1", "it209.earned_income": "5000",
                            **{f"it209.eligibility.{k}": "1" for k in ("full_year_resident", "age_18", "noncustodial_child_under_18",
                                                                       "support_order_through_scu", "support_paid_in_full", "valid_ssn")}})
        self.assertEqual(r["66"], 960)
        r = c("CA Form 540", {**BASE, "ftb5805.prior_year_tax": "3000", "ftb5805.regular_method.estimated_payments.b": "500"})
        self.assertEqual(r["113"], r["ftb_5805"]["penalty"])
        r = c("WI Form 1", {**BASE, "exemptions": "1", "use_tax": "0", "withholding": "1000", "schedule_u.short_method.days_paid_early": "0"})
        self.assertEqual(r["44"], r["schedule_u"]["interest"])
        r = c("MO Form MO-1041", {"nonresident": "1", "beneficiary_percents": "40", "reviewed": "1",
                                  "monrf.part1.1.f": "50000", "monrf.part1.5.f": "50000", "monrf.part1.5.m": "50000",
                                  "monrf.form5802_line5b": "20000"})
        self.assertEqual(r["10"], r["monrf"]["P5_9"])
