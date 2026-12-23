import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_il_il1040 import compute_il1040, exemption_allowance, il_eitc, schedule_icr, schedule_nr


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "il-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 7)
        for f in data["files"]:
            self.assertEqual(len(f["sha256"]), 64)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_il1040(filing_status="single", federal_agi="0")
            with self.assertRaisesRegex(ValueError, "not active"):
                exemption_allowance(filing_status="single", federal_agi="0", base_income="0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IlTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="50000", use_tax="0", reviewed=True)
        base.update(kw)
        return compute_il1040(**base)

    def test_single(self):
        r = self.run_(withholding="2500")
        self.assertEqual((r["10"], r["11"], r["12"], r["37"], r["41"]), (D(2850), D(47150), D(2334), D(166), D(0)))

    def test_joint_with_boxes_and_subtractions(self):
        r = self.run_(filing_status="mfj", federal_agi="90000", retirement_social_security="10000", age_65_boxes=2,
                      dependents_amount="5700", other_state_credit="999999", use_tax="10")
        self.assertEqual((r["9"], r["10"], r["19"], r["41"]), (D(80000), D(13400), D(0), D(10)))

    def test_agi_limit_and_dependent_chart(self):
        self.assertEqual(self.run_(federal_agi="250001", age_65_boxes=1)["10"], D(0))
        self.assertEqual(self.run_(federal_agi="250000")["10"], D(2850))
        f = lambda st, base, n: exemption_allowance(filing_status=st, federal_agi="1000", base_income=base,
                                                    claimed_as_dependent=n)["10a"]
        self.assertEqual((f("single", "2850", 1), f("single", "2851", 1)), (D(2850), D(0)))
        self.assertEqual((f("mfj", "2851", 1), f("mfj", "5700", 2), f("mfj", "5701", 2)), (D(2850), D(5700), D(0)))

    def test_penalty_exceeds_overpayment(self):
        r = self.run_(withholding="2400", penalty="100")
        self.assertEqual((r["32"], r["37"], r["41"]), (D(66), D(0), D(34)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(part_year_or_nonresident=True),
                   dict(filing_status="x"), dict(refund_requested="1"), dict(age_65_boxes=2),
                   dict(federal_agi="300000", icr_credit="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IlScheduleTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="40000", use_tax="0", reviewed=True)
        base.update(kw)
        return compute_il1040(**base)

    def test_schedule_nr(self):
        r = self.run_(nr=dict(illinois_total_income="10000"), eitc_inputs=dict(federal_eitc="1000",
                      child_under_12=True))
        # 10,000 / 40,000 = .250; exemption 2,850 x .25 = 713; 9,287 x 4.95% = 460
        self.assertEqual((str(r["NR-48"]), int(r["11"]), int(r["12"])), ("0.250", 9287, 460))
        self.assertEqual((int(r["29"]), int(r["30"])), (50, 20))
        self.assertEqual(int(self.run_(nr=dict(illinois_total_income="90000"))["NR-48"]), 1)
        self.assertEqual(int(self.run_(nr=dict(illinois_total_income="0"))["12"]), 0)

    def test_icr(self):
        r = self.run_(icr=dict(property_tax="4000", k12_expenses="5000", volunteer_credit="500"))
        self.assertEqual(int(r["16"]), 200 + 750 + 500)
        self.assertEqual(int(r["19"]), int(r["14"]) - 1450)

    def test_refusals(self):
        for kw in (dict(part_year_or_nonresident=True), dict(nr_is_nonresident=True),
                   dict(nr=dict(illinois_total_income="1"), nr_is_nonresident=True, icr=dict(property_tax="1")),
                   dict(federal_agi="300000", icr=dict(k12_expenses="500")), dict(icr=dict(volunteer_credit="100")),
                   dict(icr=dict(property_tax="1"), icr_credit="1"), dict(eitc_inputs=dict(federal_eitc="1"), eitc="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)

    def test_switch_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn in (schedule_nr, schedule_icr, il_eitc):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**({"federal_eitc": "0"} if fn is il_eitc else
                          {"illinois_total_income": "0", "base_income_line_9": "0", "exemption_line_10": "0"}
                          if fn is schedule_nr else {"filing_status": "single", "federal_agi": "0", "tax_line_14": "0"}))
