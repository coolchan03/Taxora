import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_or_form40 import compute_or40, federal_tax_subtraction, kids_credit, tax_on_taxable_income


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "or-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((tax_on_taxable_income, dict(filing_status="single", taxable_income="0")),
                           (federal_tax_subtraction, dict(filing_status="single", federal_agi="0",
                                                          federal_tax_liability="0")),
                           (kids_credit, dict(qualifying_income="0", children_under_6=0)),
                           (compute_or40, dict(filing_status="single", federal_agi="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class OrTests(unittest.TestCase):
    def test_printed_table_rows_and_chart(self):
        rows = {20: (2, 2), 50: (4, 4), 1000: (50, 50), 4400: (212, 211), 8800: (509, 421), 11100: (665, 577),
                19500: (1400, 1144), 22200: (1637, 1327), 39000: (3107, 2797), 49900: (4060, 3751)}
        for income, (s, j) in rows.items():
            for st, tax in (("single", s), ("mfj", j)):
                self.assertEqual(tax_on_taxable_income(filing_status=st, taxable_income=str(income)), D(tax),
                                 (st, income))
        self.assertEqual(tax_on_taxable_income(filing_status="mfj", taxable_income="75500"), D(5987))
        self.assertEqual(tax_on_taxable_income(filing_status="single", taxable_income="126000"), D(10726))

    def test_subtraction_phaseout(self):
        f = lambda st, agi: federal_tax_subtraction(filing_status=st, federal_agi=agi, federal_tax_liability="20000")
        self.assertEqual((f("single", "124999"), f("single", "125000"), f("mfs", "140000"), f("mfj", "270000"),
                          f("single", "145000")), (D(8500), D(6800), D(850), D(3400), D(0)))

    def test_kids_credit(self):
        self.assertEqual(kids_credit(qualifying_income="26550", children_under_6=2), D(2100))
        self.assertEqual(kids_credit(qualifying_income="29050", children_under_6=2), D(1050))
        self.assertEqual(kids_credit(qualifying_income="31550", children_under_6=2), D(0))

    def test_return(self):
        r = compute_or40(filing_status="single", federal_agi="60000", federal_tax_liability="5000",
                         withholding="4000", kicker="300", federal_eitc="0", reviewed=True)
        # 60,000 - 5,000 - 2,835 = 52,165; tax 4,065 + 8.75% of 2,165 = 4,254; less 256
        self.assertEqual((r["19"], r["20"], r["31"], r["41"]), (D(52165), D(4254), D(3998), D(302)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(carryforward_credits="1"), dict(apply_to_estimates="1"), dict(claimed_dependent=True),
                   dict(filing_status="mfs", dependents=1, children_under_6=1), dict(additions="-1")):
            base = dict(filing_status="single", federal_agi="0", reviewed=True)
            base.update(kw)
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_or40(**base)
