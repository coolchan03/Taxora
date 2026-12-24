"""Hand-checked synthetic tests for Form 5227 (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form5227
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"
INCOME = {"1": "10000", "2a": "5000", "10": "20000", "14": "1000", "19": "3000", "24a": "2000", "25a": "1000"}


def split(a, b, c):
    return {"a_excluded": a, "b_nii": b, "c_excluded": c}


class F5227Tests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"]
                for i in json.loads((DATA / "irs-niche-2025-pdf-sha256.json").read_text())["files"]}
        for name, digest in form5227.SOURCES.items():
            self.assertEqual(pins[name], digest, name)

    def test_annuity_trust(self):
        # 24b = 15,000 - 2,000; 25b = 20,000 - 1,000; 26b = 1,000. Ordinary 4,000 + 13,000 less 12,000 = 5,000.
        out = form5227.split_interest_return(
            kind="annuity", income=INCOME, annuity={"1a": "200000", "1b": "12000"}, reviewed=True,
            distributable={"prior": {"a_excluded": "4000"}, "current": split("13000", "19000", "1000"),
                           "distributions": {"a_excluded": "12000"}})
        self.assertEqual([out["part_i"][k] for k in ("8", "13", "24b", "25b", "26b")],
                         [D(v) for v in ("15000", "20000", "13000", "19000", "1000")])
        self.assertEqual(out["schedule_a_part_i"]["3"]["a_excluded"], D("5000.00"))
        self.assertEqual(out["part_v"]["required"], D("12000.00"))

    def test_nimcrut_and_balance_sheet(self):
        # 4b = 5% x (110,000 - 10,000) = 5,000; 6b = 7,000; 7 = min(6,000, 7,000); 8 = 1,000.
        sheet = {c: {"1": "100", "3a": "50", "3b": "10", "14": "40", "20": "100"} for c in ("beginning", "end")}
        out = form5227.split_interest_return(
            kind="unitrust", income={}, distributable={}, balance_sheet=sheet, reviewed=True,
            unitrust={"method": "nimcrut", "4a": "5", "13c": "110000", "19c": "10000", "5a": "6000", "6a": "2000"})
        self.assertEqual((out["part_vi"]["7"], out["part_vi"]["8"], out["part_iv"]["end"]["13"]),
                         (D("6000.00"), D("1000.00"), D("140.00")))

    def test_lead_trust_and_refusals(self):
        out = form5227.split_interest_return(kind="lead", income={"23": "500"}, set_aside={"5a": "100", "7": "450"},
                                             reviewed=True)
        self.assertEqual(out["part_iii"]["b"]["10"], D("150.00"))
        for kw in ({"kind": "lead", "income": {"24a": "1"}},
                   {"kind": "annuity", "income": {}},
                   {"kind": "annuity", "income": {"1": "5"}, "distributable": {}, "annuity": {}},
                   {"kind": "other", "income": {}, "balance_sheet": {"beginning": {"1": "1"}}}):
            with self.assertRaises(DiagnosticError):
                form5227.split_interest_return(reviewed=True, **kw)


if __name__ == "__main__":
    unittest.main()
