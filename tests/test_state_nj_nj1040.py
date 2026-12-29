import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_nj_nj1040 import compute_nj1040, excess_contributions, pension_exclusion, tax_on_taxable_income


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "nj-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 4)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((tax_on_taxable_income, dict(filing_status="single", taxable_income="0")),
                           (pension_exclusion, dict(filing_status="single", total_income="0", pension_income="0")),
                           (excess_contributions, {}), (compute_nj1040, dict(filing_status="single"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NjTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", wages="60000", reviewed=True)
        base.update(kw)
        return compute_nj1040(**base)

    def test_printed_table_rows(self):
        for st, income, tax in (("single", 39875, 713), ("mfj", 39875, 628), ("single", 49, 0), ("single", 50, 1),
                                ("hoh", 39950, 630), ("single", 100000, 4244)):
            self.assertEqual(tax_on_taxable_income(filing_status=st, taxable_income=str(income)), D(tax), (st, income))

    def test_property_tax_deduction_or_credit(self):
        r = self.run_(property_taxes="9000", property_tax_eligible=True)
        self.assertEqual((r["39"], r["41"], r["56"], r["42"]), (D(59000), D(9000), D(0), D(50000)))
        r = self.run_(property_taxes="300", property_tax_eligible=True)
        self.assertEqual((r["41"], r["56"]), (D(0), D(50)))

    def test_credits(self):
        r = self.run_(filing_status="mfj", wages="45000", dependent_children=2, children_5_or_under=1,
                      federal_eic="1000", federal_care_credit="600", medical_expenses="1900")
        # 45,000 - 5,000 exemptions - 1,000 medical = 39,000 -> 800 child credit, 40% care
        self.assertEqual((r["13"], r["31"], r["42"]), (D(5000), D(1000), D(39000)))
        self.assertEqual((r["58"], r["64"], r["65"]), (D(400), D(240), D(800)))

    def test_threshold_and_pension(self):
        # The $10,000/$20,000 threshold decides whether a return must be filed; it does not zero the tax.
        # Single 9,000: line 42 8,000 -> table row 8,000-8,050 -> 112; 10,000: line 42 9,000 -> 126.
        self.assertEqual(self.run_(wages="9000")["43"], D(112))
        self.assertEqual(self.run_(wages="10000")["43"], D(126))
        f = lambda st, inc: pension_exclusion(filing_status=st, total_income=inc, pension_income="80000")
        self.assertEqual((f("single", "100000"), f("mfj", "125000"), f("mfs", "150000"), f("hoh", "150001")),
                         (D(75000), D(40000), D(10000), D(0)))

    def test_other_jurisdictions(self):
        # 60,000 of income, 59,000 taxable; tax = 59,000 table row (59,025 x 5.525% - 1,492.50 = 1,768.63)
        row = dict(name="Y", income="30000", tax_paid="5000")
        r = self.run_(other_jurisdictions=[row])
        self.assertEqual((r["43"], r["coj1-3"], r["44"], r["45"]), (D(1769), D(50), D(885), D(884)))
        # column A: 50,000 -> 50,025 x 5.525% - 1,492.50 = 1,271.38; half is 636; balance 635; saves 249
        r = self.run_(other_jurisdictions=[row], property_taxes="9000", property_tax_eligible=True)
        self.assertEqual((r["41"], r["43"], r["44"], r["45"]), (D(9000), D(1271), D(636), D(635)))
        # all income taxed elsewhere at a high rate: no balance either way, so the $50 credit is better
        r = self.run_(other_jurisdictions=[dict(row, income="60000", tax_paid="9000")], property_taxes="9000",
                      property_tax_eligible=True)
        self.assertEqual((r["41"], r["56"], r["45"]), (D(0), D(50), D(0)))

    def test_part_year(self):
        r = self.run_(wages="30000", pensions="20000", months_nj_resident=6, whole_year_income="90000",
                      whole_year_taxable_income="29000", pension_exclusion_eligible=True, federal_eic="600",
                      dependent_children=1, children_5_or_under=1, property_taxes="100", property_tax_eligible=True)
        # exclusion limit 75,000 x 6/12; exemption 2,500 x 6/12; 40% of 300; 1,000 x 6/12; $50 x 6/12
        self.assertEqual((r["28a"], r["30"], r["58"], r["65"], r["56"]), (D(20000), D(1250), D(120), D(500), D(25)))

    def test_unclaimed_exclusion_and_lines(self):
        r = self.run_(wages="3000", interest="60000", pensions="10000", pension_exclusion_eligible=True,
                      use_unclaimed_exclusion=True, other_deductions={"37a": "500", "37c": "1000"}, donations={"70": "5"},
                      withholding="100")
        self.assertEqual((r["28a"], r["28b"], r["29"], r["37c"], r["38"]), (D(10000), D(65000), D(0), D(1000), D(2500)))
        self.assertEqual((r["68"], r["80"]), (D(100), D(95)))

    def test_excess_contributions(self):
        r = excess_contributions(ui_wf_swf=["184.02", "100"], disability=["380.42"], family_leave=["300", "300"], reviewed=True)
        self.assertEqual((r["59"], r["60"], r["61"]), (D(100), D(0), D(54)))
        with self.assertRaisesRegex(ValueError, "one employer"):
            excess_contributions(ui_wf_swf=["184.03"], reviewed=True)

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(filing_status="mfs", children_5_or_under=0, federal_care_credit="1"),
                   dict(property_taxes="1", other_state_credit="1"), dict(months_nj_resident=6),
                   dict(months_nj_resident=0), dict(other_deductions={"38": "1"}),
                   dict(other_jurisdictions=[{"name": "X", "income": "60001", "tax_paid": "1"}]), dict(apply_to_estimates="1"),
                   dict(business="-1"), dict(college_dependents=1)):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
