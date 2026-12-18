"""Form 1120 page 1 lines 2, 8, 9, 19 and 20 from their supporting forms (i1120--2025 line
instructions; Form 1125-A, Schedule D (Form 1120), Form 4797, Form 4562). Synthetic amounts."""
import unittest
from decimal import Decimal as D

from taxora import form1120_sources
from taxora.form1120_chain import compute
from tests.test_form1120_return import build, tiny

PAGE = dict(gross_receipts="500000", returns_allowances="0", payments="27972", nol_deduction="0",
            special_deductions="0", dividends="0", interest="2000", gross_rents="0",
            gross_royalties="0", other_income="1000", officer_compensation="60000",
            salaries="100000", repairs="0", bad_debts="0", rents="12000", taxes_licenses="8000",
            interest_expense="0", depletion="0", advertising="5000", pension_plans="0",
            employee_benefits="0", energy_efficient_buildings="0", other_deductions="20000")


def sources():
    return {
        # Line 6 = 20,000 + 150,000 + 30,000 + 0 + 10,000 = 210,000; line 8 = 210,000 - 15,000.
        "form_1125a": {"line1": "20000", "line2": "150000", "line3": "30000", "line4": "0",
                       "line5": "10000", "line7": "15000"},
        # Gain 60,000 + 40,000 - 50,000 = 50,000: 40,000 recapture (line 17), 10,000 section
        # 1231 gain to Schedule D line 11.
        "form_4797": {"sales": [{"description": "Lathe", "acquired": "2020-03-01",
                                 "sold": "2025-06-30", "price": "60000", "depreciation": "40000",
                                 "cost": "50000", "selling_expense": "0", "reported": True}],
                      "ordinary_only": True, "prior_1231_losses": "0"},
        # Short-term loss 3,000 against long-term 10,000: line 17 = 7,000 = line 18.
        "schedule_d": {"short_proceeds": "5000", "short_basis": "8000", "long_proceeds": "0",
                       "long_basis": "0", "distributions": "0", "direct_only": True},
        # 5-year property, half-year: 20% of 10,000 = 2,000 (Form 4562 line 22).
        "form_4562": {"reviewed": True, "assets": [{"id": "Truck", "placed": "2025-07-01", "years": 5,
                                                    "basis": "10000", "treatment": "ineligible"}]},
        # Line 11 = 305,000 + 2,000 + 7,000 + 40,000 + 1,000 = 355,000; other deductions
        # 207,000 -> 148,000 before contributions; 10% = 14,800 of 16,000 available; 1,200 over.
        "charitable": {"contributions": "10000", "carryforward_in": "6000",
                       "section_249_deduction": "0"},
    }


class Form1120SourceLines(unittest.TestCase):
    def test_page1_lines_from_supporting_forms(self):
        page, detail = form1120_sources.apply(PAGE, sources())
        r = compute(**page)
        form1120_sources.check(r, detail)
        self.assertEqual((r["2"], r["8"], r["9"], r["20"], r["19"]),
                         (D("195000.00"), D("7000.00"), D("40000.00"), D("2000.00"), D("14800.00")))
        self.assertEqual(detail["charitable"]["carryforward_out"], D("1200.00"))
        # Line 27 = 207,000 + 14,800 = 221,800; line 28 = 355,000 - 221,800 = 133,200;
        # tax 21% = 27,972 = payments.
        self.assertEqual((r["11"], r["27"], r["28"], r["31"], r["35"]),
                         (D("355000.00"), D("221800.00"), D("133200.00"), D("27972.00"), D("0.00")))

    def test_section_249_is_added_back_to_the_limit_base(self):
        s = sources()
        s["charitable"]["section_249_deduction"] = "2000"  # base 150,000 -> limit 15,000
        page, detail = form1120_sources.apply(PAGE, s)
        self.assertEqual(page["charitable_contributions"], "15000.00")

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "don't enter it too"):
            form1120_sources.apply(dict(PAGE, depreciation="1"), {"form_4562": sources()["form_4562"]})
        with self.assertRaisesRegex(ValueError, "give schedule_d"):
            form1120_sources.apply(PAGE, {"form_4797": sources()["form_4797"]})
        with self.assertRaisesRegex(ValueError, "NOL"):
            form1120_sources.apply(dict(PAGE, nol_deduction="1"), {"charitable": sources()["charitable"]})
        older = {k: v for k, v in PAGE.items() if k not in ("gross_rents", "gross_royalties",
                 "officer_compensation", "repairs", "bad_debts", "rents", "interest_expense",
                 "depletion", "pension_plans", "employee_benefits", "energy_efficient_buildings")}
        with self.assertRaisesRegex(ValueError, "full 2025 page 1 entry"):
            form1120_sources.apply(older, {"charitable": sources()["charitable"]})
        with self.assertRaisesRegex(ValueError, "sources may give"):
            form1120_sources.apply(PAGE, {"form_8990": {}})

    def test_return_set_takes_cost_of_goods_sold_from_form_1125a(self):
        q = tiny()
        del q["page1"]["cost_of_goods_sold"]
        q["sources"] = {"form_1125a": {"line1": "0", "line2": "50000", "line3": "0", "line4": "0",
                                       "line5": "0", "line7": "0"}}
        out = build(q)
        self.assertEqual(out["page1"]["2"], D("50000.00"))
        self.assertEqual(out["sources"]["form_1125a"]["8"], D("50000.00"))
        self.assertEqual(out["page1"]["28"], build(tiny())["page1"]["28"])


if __name__ == "__main__":
    unittest.main()
