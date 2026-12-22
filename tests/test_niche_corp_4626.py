"""Hand-checked synthetic tests for Form 4626 (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form4626
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


def year(income, months=12, **extra):
    return {"amounts": {"1a": income, **extra}, "months": months}


class F4626Tests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"]
                for i in json.loads((DATA / "irs-niche-2025-pdf-sha256.json").read_text())["files"]}
        for name, digest in form4626.SOURCES.items():
            self.assertEqual(pins[name], digest, name)

    def test_part_i_average_annualizes_short_year(self):
        # 600M for 6 months annualizes to 1,200M; (1,200M + 900M) / 2 = 1,050M.
        out = form4626.applicable_corporation(years=[year("600000000", 6), year("900000000")], fpmg=False)
        self.assertEqual(out["7"], D("1050000000.00"))
        self.assertTrue(out["applicable"])

    def test_exactly_one_billion_and_fpmg(self):
        out = form4626.applicable_corporation(years=[year("1000000000")], fpmg=False)
        self.assertFalse(out["applicable"])
        rows = [year("1200000000", **{"10b": "-1150000000", "11a": "0", "11b": "1"})]
        out = form4626.applicable_corporation(years=rows, fpmg=True)
        self.assertEqual((out["15"], out["applicable"]), (D("50000001.00"), False))

    def test_part_ii(self):
        # 1f = 2,000,000; 2g = 300,000 from Part III; 2n = -500,000; 4 = 1,800,000.
        # FSNOL = min(5,000,000, 80% x 1,800,000 = 1,440,000); 6 = 360,000; 7 = 54,000.
        # Part VI: 100,000 - 40,000 = 60,000 into 2e raises 4 to 1,860,000; FSNOL 1,488,000; 6 = 372,000.
        # 7 = 55,800; FTC = 1,000 + min(20,000, 15% x 60,000 = 9,000) = 10,000; 9 = 45,800; 13 = 45,800 - 30,000.
        out = form4626.corporate_amt(
            determined_previously=True, fpmg=False, reviewed=True,
            part_ii={"afs": {"1a": "2000000", "2n": "-500000"}, "certain_taxes": {"2": "300000"},
                     "cfc_adjustment": {"1": "100000", "2": "-40000"}, "fsnol_carryover": "5000000",
                     "domestic_foreign_taxes": {"1a": "1000"}, "cfc_foreign_taxes": {"3a": "20000"},
                     "regular_tax": "25000", "base_erosion_tax": "5000"})["part_ii"]
        self.assertEqual([out[k] for k in ("4", "5", "6", "7", "8", "9", "13")],
                         [D(v) for v in ("1860000", "1488000", "372000", "55800", "10000", "45800", "15800")])

    def test_refusals(self):
        base = dict(determined_previously=True, fpmg=False, reviewed=True)
        for part_ii in (None, {"afs": {"2b": "1"}, "regular_tax": "0"},
                        {"afs": {"2g": "1"}, "certain_taxes": {}, "regular_tax": "0"},
                        {"afs": {}, "cfc_foreign_taxes": {}, "regular_tax": "0"}):
            with self.assertRaises(DiagnosticError):
                form4626.corporate_amt(part_ii=part_ii, **base)
        with self.assertRaises(DiagnosticError):
            form4626.corporate_amt(determined_previously=False, fpmg=False, reviewed=True,
                                   years=[year("1")], part_ii={"afs": {}, "regular_tax": "0"})
        with self.assertRaises(DiagnosticError):
            form4626.applicable_corporation(years=[year("1", 13)], fpmg=False)


if __name__ == "__main__":
    unittest.main()
