"""Kentucky 2025 Form 740: official pinned sources, family size table and calculations (hand-worked)."""
import json
import os
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_ky_740 import compute_ky740, family_size_decimal
from taxora.state_registry import jurisdiction_status

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})


class OfficialSourceTests(unittest.TestCase):
    def test_official_forms_are_pinned_and_registry_built(self):
        # The third-party copies are gone: official revenue.ky.gov 2025 Form 740 and instructions are pinned.
        pins = json.loads((ROOT / "data" / "ky-2025-sources-sha256.json").read_text(encoding="utf-8"))
        urls = [row["url"] for row in pins["files"]]
        self.assertIn("https://revenue.ky.gov/Forms/740%20(2025).pdf", urls)
        self.assertIn("https://revenue.ky.gov/Forms/740%20Packet%20Instructions.pdf", urls)
        self.assertFalse(any("incometaxpro" in url or "zillionforms" in url for url in urls))
        self.assertTrue(all(row["sha256"] and row["bytes"] > 0 for row in pins["files"]))
        self.assertEqual(jurisdiction_status("KY", 2025)["status"], "built")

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
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Kentucky"))
        self.assertIn("https://revenue.ky.gov/Forms/740%20(2025).pdf", r["sources"])

    def test_family_size_credit(self):
        # Single, 20,000 / 15,650 = 1.278: 20% of 669 = 133.80.
        r = self.run_(federal_agi="20000")
        self.assertEqual((r["12"], r["21"], r["36"]), (D(669), D(134), D(535)))
        # The printed table's 133% upper bound for family size 1 is $20,815 (10%); $20,816 gets nothing.
        self.assertEqual(self.run_(federal_agi="20815")["21"], D(70))
        self.assertEqual(self.run_(federal_agi="20816")["21"], D(0))
        # Instruction examples 1 and 2: family of two at 22,650 is 80%, family of four at 33,000 is 90%.
        self.assertEqual(self.run_(federal_agi="22650", family_size=2)["family_size_decimal"], D("0.8"))
        self.assertEqual(self.run_(federal_agi="33000", family_size=4, filing_status="mfj")["family_size_decimal"], D("0.9"))
        self.assertEqual(self.run_(federal_agi="10000", filing_status="mfs", spouse_federal_agi="12000", family_size=2)["family_size_decimal"], D("0.8"))
        with self.assertRaisesRegex(ValueError, "same household"):
            self.run_(spouse_federal_agi="1")

    def test_printed_family_size_table_boundaries(self):
        # Upper bounds read from the 2025 Schedule ITC page 2 Family Size Tax Credit Table.
        table = {
            1: (15650, 16276, 16902, 17528, 18154, 18780, 19406, 19876, 20345, 20815),
            2: (21150, 21996, 22842, 23688, 24534, 25380, 26226, 26861, 27495, 28130),
            3: (26650, 27716, 28782, 29848, 30914, 31980, 33046, 33846, 34645, 35445),
            4: (32150, 33436, 34722, 36008, 37294, 38580, 39866, 40831, 41795, 42760),
        }
        with ON:
            for size, bounds in table.items():
                for percent, upper in zip((100, 90, 80, 70, 60, 50, 40, 30, 20, 10), bounds):
                    with self.subTest(size=size, percent=percent):
                        self.assertEqual(family_size_decimal(upper, size), D(percent) / 100)
                        self.assertEqual(family_size_decimal(upper + 1, size), D("0.1") if percent == 20 else
                                         (D(0) if percent == 10 else D(percent - 10) / 100))
            self.assertEqual(family_size_decimal(42761, 4), 0)

    def test_refundable_credit_and_penalty_lines(self):
        r = self.run_(withholding="1000", rehab_credit="100", pte_credit="50", estimated_tax_penalty="20", interest="5")
        self.assertEqual((r["31c"], r["31g"], r["32"], r["34a"], r["34b"], r["35"], r["36"]),
                         (D(100), D(50), D(1150), D(20), D(5), D(25), D(875)))
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            self.run_(rehab_credit="-1")
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            self.run_(late_payment_penalty="-1")

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(part_year_or_nonresident=True),
                   dict(amended=True), dict(filing_status="combined"), dict(family_size=5),
                   dict(credit_forward="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)


if __name__ == "__main__":
    unittest.main()
