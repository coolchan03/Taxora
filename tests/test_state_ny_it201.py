import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_ny_it201 import (city_household_credit, city_tax, compute_it201, household_credit, state_tax)


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "ny-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 8)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((state_tax, dict(filing_status="single", ny_agi="0", taxable_income="0")),
                           (city_tax, dict(filing_status="single", taxable_income="0")),
                           (household_credit, dict(filing_status="single", federal_agi="0")),
                           (city_household_credit, dict(filing_status="single", federal_agi="0")),
                           (compute_it201, dict(filing_status="single", federal_agi="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NyTests(unittest.TestCase):
    def test_printed_table_rows(self):
        for income, single, joint, hoh in ((20, 1, 1, 1), (14000, 607, 561, 567), (64950, 3409, 3241, 3325)):
            for st, tax in (("single", single), ("mfj", joint), ("hoh", hoh)):
                got = state_tax(filing_status=st, ny_agi="70000", taxable_income=str(income))
                self.assertEqual(got, D(tax), (st, income))
        for st, tax in (("single", 2393), ("mfj", 2308), ("hoh", 2369)):
            self.assertEqual(city_tax(filing_status=st, taxable_income="64950"), D(tax), st)

    def test_recapture_worksheets(self):
        t = lambda st, agi, inc: state_tax(filing_status=st, ny_agi=agi, taxable_income=inc)
        # joint worksheet 1: flat 5.5% once AGI reaches 157,650
        self.assertEqual(t("mfj", "160000", "100000"), D(5500))
        # half way: schedule 5,168 plus half of (5,500 - 5,168)
        self.assertEqual(t("mfj", "132650", "100000"), D(5334))
        # joint worksheet 2: taxable 200,000 = 8,553 + 6% of 38,450 = 10,860; + 333 + 807
        self.assertEqual(t("mfj", "250000", "200000"), D(12000))
        self.assertEqual(t("single", "30000000", "20000000"), D(2180000))

    def test_household_credits(self):
        self.assertEqual(household_credit(filing_status="mfj", federal_agi="21000", dependents=2), D(90))
        self.assertEqual(household_credit(filing_status="hoh", federal_agi="4000", dependents=7), D(195))
        self.assertEqual(household_credit(filing_status="single", federal_agi="28001"), D(0))
        self.assertEqual(city_household_credit(filing_status="mfs", federal_agi="16000"), D(25))

    def test_nyc_return(self):
        r = compute_it201(filing_status="single", federal_agi="73000", nyc_resident=True, state_withholding="3500",
                          nyc_withholding="2500", reviewed=True)
        # taxable 65,000: state 600 + 5.5% of 51,100 = 3,411 (3,410.5); city schedule 1,813 + 3.876% of 15,000
        self.assertEqual((r["38"], r["39"], r["47a"]), (D(65000), D(3411), D(2394)))
        self.assertEqual((r["69"], r["69a"]), (D(63), D(142)))
        self.assertEqual(r["77"], D(400))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(filing_status="mfj", claimed_dependent=True), dict(nyc_one_spouse_only=True),
                   dict(apply_to_estimates="1"), dict(subtractions="1"), dict(use_tax="-1")):
            base = dict(filing_status="single", federal_agi="0", reviewed=True)
            base.update(kw)
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_it201(**base)
