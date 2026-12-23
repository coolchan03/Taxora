import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_oh_it1040 import compute_it1040, exemption_per_person, nonbusiness_tax, schedule_of_credits_lines


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "oh-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)
        for f in data["files"]:
            self.assertEqual(len(f["sha256"]), 64)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: compute_it1040(filing_status="single", federal_agi="0"),
                         lambda: nonbusiness_tax("0"), lambda: exemption_per_person("0")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class OhTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="70450", exemptions=1, use_tax="0", reviewed=True)
        base.update(kw)
        return compute_it1040(**base)

    def test_booklet_bracket_example(self):
        self.assertEqual(nonbusiness_tax("68050"), D(1497))  # booklet example
        self.assertEqual((nonbusiness_tax("26050"), nonbusiness_tax("26051"), nonbusiness_tax("110000")),
                         (D(0), D(342), D(2707)))  # 2394.32 + 312.50

    def test_exemption_table(self):
        self.assertEqual([exemption_per_person(x) for x in ("40000", "40001", "80001", "750000")],
                         [D(2400), D(2150), D(1900), D(0)])

    def test_single_return(self):
        r = self.run_(withholding="1600")  # 70450 - 2150 = 68300; 342 + 42250 x .0275 = 1503.88 -> 1504
        self.assertEqual((r["4"], r["7"], r["8a"], r["9"], r["23"]), (D(2150), D(68300), D(1504), D(0), D(96)))

    def test_joint_credits(self):
        r = self.run_(filing_status="mfj", federal_agi="49300", exemptions=2, both_spouses_have_qualifying_income=True,
                      retirement_income="8001", age_65_or_older=True)
        # exemptions 2150 x 2 = 4300; line 7 45000; tax 342 + 18950 x .0275 = 863.13 -> 863; reduced MAGI 45000
        # credits 200 + 50 = 250; line 11 613; joint 15% = 91.95 -> 92; total 342
        self.assertEqual((r["8a"], r["C11"], r["C12"], r["9"], r["20"]), (D(863), D(613), D(92), D(342), D(521)))

    def test_exemption_credit(self):
        r = self.run_(federal_agi="29000", exemptions=1)  # reduced 26600: under 30000
        self.assertEqual(r["C9"], D(20))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(exemptions=None), dict(claimed_as_dependent=True), dict(business_income="1"),
                   dict(withholding="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class OhCreditTests(unittest.TestCase):
    def test_lines(self):
        r = schedule_of_credits_lines(filing_status="mfj", magi="30000", child_care={"line_9c": "600", "line_11": "480"},
                                      displaced_worker=(("1200", "100"),), campaign="300", federal_eic="1000",
                                      home_school=("400", "100"), scholarship=("900", "200"), tuition="2000")
        self.assertEqual([int(r[k]) for k in ("C6", "C7", "C8", "C13", "C14", "C15", "C16")],
                         [120, 400, 100, 300, 350, 950, 1000])
        self.assertEqual(int(schedule_of_credits_lines(filing_status="single", magi="19999",
                                                       child_care={"line_9c": "600", "line_11": "480"})["C6"]), 600)
        self.assertEqual(int(schedule_of_credits_lines(filing_status="single", magi="40000",
                                                       child_care={"line_9c": "1", "line_11": "480"})["C6"]), 0)

    def test_on_return_and_refusals(self):
        r = compute_it1040(filing_status="single", federal_agi="60000", exemptions=1, use_tax="0",
                           credit_inputs=dict(federal_eic="100"), reviewed=True)
        self.assertEqual(int(r["9"]), 30)
        with self.assertRaises(ValueError):
            schedule_of_credits_lines(filing_status="single", magi="0", scholarship=("1", "1"))
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                schedule_of_credits_lines(filing_status="single", magi="0")
