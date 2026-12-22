import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_ky_740 import compute_ky740
from taxora.state_registry import jurisdiction_status


class UnverifiedTests(unittest.TestCase):
    def test_not_pinned_and_registry_unsupported(self):
        self.assertFalse((Path(__file__).resolve().parent.parent / "data" / "ky-2025-sources-sha256.json").exists())
        self.assertEqual(jurisdiction_status("KY", 2025)["status"], "unsupported")

    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_ky740(filing_status="single", federal_agi="0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class KyTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="53270", use_tax="0", reviewed=True)
        base.update(kw)
        return compute_ky740(**base)

    def test_single_and_label(self):
        r = self.run_(withholding="2500", federal_care_credit="600")
        self.assertEqual((r["11"], r["12"], r["24"], r["26"], r["41"]), (D(50000), D(2000), D(120), D(1880), D(620)))
        self.assertTrue(r["verification"].startswith("UNVERIFIED"))

    def test_family_size_credit_limit(self):
        r = self.run_(federal_agi="20000", family_size_decimal="0.50")
        self.assertEqual((r["12"], r["21"], r["36"]), (D(669), D(335), D(334)))
        with self.assertRaisesRegex(ValueError, "133 percent"):
            self.run_(federal_agi="20815", family_size_decimal="0.10")

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(part_year_or_nonresident=True),
                   dict(amended=True), dict(filing_status="combined"), dict(family_size=5),
                   dict(family_size_decimal="2"), dict(credit_forward="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
