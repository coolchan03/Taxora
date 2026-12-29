import hashlib
import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.reference_files import reference_path
from taxora.state_registry import jurisdiction_status
from taxora.state_ut_tc40 import compute_tc40

ROOT = Path(__file__).resolve().parent.parent


class PinnedSourceTests(unittest.TestCase):
    def test_official_pins_and_registry_built(self):
        pins = json.loads((ROOT / "data" / "ut-2025-sources-sha256.json").read_text(encoding="utf-8"))["files"]
        by_name = {row["file"]: row for row in pins}
        for name in ("tc-40.pdf", "tc-40inst.pdf", "tc-40a.pdf", "tc-40b.pdf", "tc-40s.pdf", "tc-40w.pdf",
                     "tc-20.pdf", "tc-20s.pdf", "tc-65.pdf"):
            self.assertIn(name, by_name)
            self.assertTrue(by_name[name]["url"].startswith("https://files.tax.utah.gov/"))
        form = reference_path("state-local", "US-UT", "2025", "tc-40.pdf")
        if form.exists():
            self.assertEqual(hashlib.sha256(form.read_bytes()).hexdigest(), by_name["tc-40.pdf"]["sha256"])
        self.assertEqual(jurisdiction_status("UT", 2025)["status"], "built")

    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_tc40(filing_status="single", federal_agi="0", federal_deduction="0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class UtTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="50000", federal_deduction="15750", use_tax="0",
                    reviewed=True)
        base.update(kw)
        return compute_tc40(**base)

    def test_single_and_label(self):
        r = self.run_(withholding="2000")
        self.assertEqual((r["10"], r["16"], r["19"], r["20"], r["22"], r["42"]),
                         (D(2250), D(945), D(413), D(532), D(1718), D(282)))
        self.assertFalse(r["21"])
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Utah"))

    def test_exempt_and_dependents(self):
        r = self.run_(federal_agi="15750")
        self.assertEqual((r["21"], r["22"]), (True, D(0)))
        self.assertFalse(self.run_(federal_agi="15751")["21"])
        self.assertEqual(self.run_(filing_status="hoh", dependents=2)["11"], D(4222))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(residency="nonresident"), dict(residency="x"),
                   dict(tc40b={"1": {"total": "50000"}}), dict(additions="5", income_changes={"57": {"amount": "5"}}),
                   dict(income_changes={"99": {"amount": "5"}}), dict(credit_facts={"retirement_people": 1, "social_security": "5"}),
                   dict(residency="part_year", tc40b={"1": {"total": "5"}}),
                   dict(credit_facts={"infants": 1}, federal_agi="50001"), dict(filing_status="x"), dict(dependents=-1),
                   dict(state_income_tax_deducted="20000"), dict(refund_subtractions="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)

    def test_credits(self):
        r = self.run_(filing_status="mfj", dependents=2, federal_agi="60000", federal_deduction="31500", income_changes={"57": {"amount": "1000"}, "71": {"amount": "500"}},
                      credit_facts={"children_under_6": 2, "federal_eitc": "1000", "utah_wages": "150", "health_premiums": "30000", "farm_gallons": 100},
                      other_states=[{"state": "ID", "income": "15000", "tax": "500"}])
        # child: 2,000 - 10% x (61,000 - 1,000 - 54,000) = 1,400; EITC 200, held to 150 of wages; health 1,350, cap 900
        self.assertEqual({k: v for k, v in r["tc40a"].items()}, {"p1_57": D(1000), "p2_71": D(500), "p3_AT": D(1400), "p3_AM": D(150), "p3_23": D(900), "p5_47": D(39), "p4_17": r["tc40s"]["1_7"]})
        # 60,500 x .045 = 2,722.5 -> 2,723; credit 35,722 x .06 = 2,143 less (60,500 - 36,426) x .013 = 313: 1,830; tax 893; 25% of it is 223
        self.assertEqual((r["22"], r["tc40s"]["1_7"], r["27"]), (D(893), D(223), D(0)))

    def test_at_home_parent_credit(self):
        r = self.run_(federal_agi="40000", credit_facts={"infants": 1, "at_home_wages": "2000", "at_home_gross": "1000"})
        self.assertEqual(r["tc40a"]["p4_01"], D(100))
        for facts in ({"infants": 1}, {"infants": 1, "at_home_wages": "2500", "at_home_gross": "501"}):
            with self.assertRaises(ValueError, msg=str(facts)):
                self.run_(federal_agi="40000", credit_facts=facts)

    def test_social_security_and_retirement(self):
        r = self.run_(federal_agi="60000", credit_facts={"social_security": "20000"})
        self.assertEqual(r["24"], D(750))        # 900 - 2.5% x 6,000
        self.assertEqual(self.run_(federal_agi="30000", credit_facts={"retirement_people": 1})["24"], D(325))

    def test_nonresident(self):
        r = self.run_(residency="nonresident", tc40b={"1": {"utah": "20000", "total": "48000"}, "2": {"total": "2000"}})
        self.assertEqual((r["tc40b"]["39"], r["25"]), (D("0.4000"), D(687)))     # 1,718 x .4 = 687.2

    def test_tc40w_rows_set_line_33(self):
        rows = [{"kind": "W-2", "ein": "87-1234567", "utah_id": "12345678002WTH", "ssn": "567-89-0123",
                 "wages": "32519.85", "withholding": "767.99"}]
        r = self.run_(tc40w_rows=rows)
        self.assertEqual((r["33"], r["38"], r["42"]), (D(768), D(768), D(0)))
        with self.assertRaises(ValueError):
            self.run_(withholding="768", tc40w_rows=rows)
