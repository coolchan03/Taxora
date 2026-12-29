import hashlib
import json
import re
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.reference_files import reference_path
from taxora.state_registry import jurisdiction_status
from taxora.state_vt_in111 import compute_in111, tax_on_income

ROOT = Path(__file__).resolve().parent.parent


class PinnedSourceTests(unittest.TestCase):
    def test_official_pins_and_registry_built(self):
        pins = json.loads((ROOT / "data" / "vt-2025-sources-sha256.json").read_text(encoding="utf-8"))["files"]
        by_name = {row["file"]: row for row in pins}
        for name in ("IN-111-2025.pdf", "IN-111-Instr-2025.pdf", "TaxRateSched-2025.pdf", "VermontTaxTables-2025.pdf",
                     "IN-112-2025.pdf", "IN-113-2025.pdf", "IN-152-2025.pdf", "CO-411-2025.pdf", "BI-471-2025.pdf"):
            self.assertIn(name, by_name)
            self.assertTrue(by_name[name]["url"].startswith("https://tax.vermont.gov/"))
        form = reference_path("state-local", "US-VT", "2025", "IN-111-2025.pdf")
        if form.exists():
            self.assertEqual(hashlib.sha256(form.read_bytes()).hexdigest(), by_name["IN-111-2025.pdf"]["sha256"])
        self.assertEqual(jurisdiction_status("VT", 2025)["status"], "built")

    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_in111(filing_status="single", federal_agi="0")
            with self.assertRaisesRegex(ValueError, "not active"):
                tax_on_income("single", "0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class VtTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="50000", use_tax="0", reviewed=True)
        base.update(kw)
        return compute_in111(**base)

    def test_printed_table_rows_and_schedule_example(self):
        for st, x, want in (("single", 99, 0), ("single", 150, 5), ("mfj", 5050, 169), ("hoh", 29850, 1000),
                            ("mfj", 85000, 2929), ("single", 75000, 3345)):
            self.assertEqual(tax_on_income(st, str(x)), D(want), (st, x))

    def test_single_and_label(self):
        r = self.run_(withholding="1500", charitable_contributions="30000")
        self.assertEqual((r["7"], r["8"], r["13"], r["29"], r["30"]), (D(37050), D(1241), D(1000), D(1259), D(0)))
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Vermont"))

    def test_minimum_tax_over_150000(self):
        r = self.run_(filing_status="mfj", federal_agi="200000", spouse_exemption=True, modifications="-150000")
        self.assertEqual(r["8"], D(6000))

    def test_official_table_rows(self):
        # 2025 Vermont Tax Tables: Single, Married filing jointly, Married filing separately, Head of household.
        for st, x, want in (("single", 7450, 250), ("mfj", 7450, 250), ("hoh", 46850, 1569), ("single", 74950, 3341),
                            ("mfj", 74950, 2511), ("mfs", 74950, 3606), ("hoh", 74950, 2796)):
            self.assertEqual(tax_on_income(st, str(x)), D(want), (st, x))

    def test_all_750_official_table_rows(self):
        table = reference_path("state-local", "US-VT", "2025", "VermontTaxTables-2025.pdf")
        if not table.exists():
            self.skipTest("pinned Vermont tax table is not in the reference folder")
        import fitz
        tokens = [x.strip() for x in re.split(r"\s+", "\n".join(p.get_text() for p in fitz.open(table))) if x.strip()]
        number = lambda s: re.fullmatch(r"\d{1,3}(?:,\d{3})*|\d+", s) is not None
        rows, i = 0, 0
        while i < len(tokens) - 5:
            if number(tokens[i]) and number(tokens[i + 1]) and all(number(tokens[i + k]) for k in range(2, 6)):
                low, high = int(tokens[i].replace(",", "")), int(tokens[i + 1].replace(",", ""))
                if 0 <= low < high <= 100000 and high - low == 100:
                    expected = [D(int(tokens[i + k].replace(",", ""))) for k in range(2, 6)]
                    got = [tax_on_income(st, str(low + 50)) for st in ("single", "mfj", "mfs", "hoh")]
                    self.assertEqual(got, expected, low)
                    rows += 1
                    i += 6
                    continue
            i += 1
        self.assertEqual(rows, 750)

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(residency="part-year"),
                   dict(amended=True), dict(filing_status="x"), dict(age_blind_boxes=3),
                   dict(spouse_exemption=True), dict(credit_to_estimated="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
