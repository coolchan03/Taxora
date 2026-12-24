import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_pa_pa40 import compute_pa40, schedule_sp


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_pa40(taxpayer={})


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class PaTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(taxpayer={"1a": "50000"}, use_tax="0", reviewed=True)
        base.update(kw)
        return compute_pa40(**base)

    def test_wages_refund_and_due(self):
        r = self.run_(withholding="1600")
        self.assertEqual((r["9"], r["12"], r["29"], r["30"]), (D(50000), D(1535), D(65), D(65)))
        r = self.run_(withholding="1500", penalties="3")
        self.assertEqual((r["26"], r["28"]), (D(35), D(38)))

    def test_booklet_line_4_example(self):
        r = self.run_(joint=True, taxpayer={"4": "1000"}, spouse={"4": "31000"})
        self.assertEqual(r["4"], D(32000))

    def test_spouse_loss_not_offset_and_no_class_offset(self):
        r = self.run_(joint=True, taxpayer={"5": "9000", "4": "-500"}, spouse={"5": "-4000", "4": "-700", "2": "100"})
        self.assertEqual((r["5"], r["4"], r["9"]), (D(9000), D(-1200), D(9100)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(spouse={}), dict(deductions="50001"),
                   dict(taxpayer={"2": "-1"}), dict(taxpayer={"1a": "1", "1b": "2"}), dict(taxpayer={"9": "1"}),
                   dict(withholding="2000", allocation={"31": "1"})):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class PaScheduleSpAndResidencyTests(unittest.TestCase):
    def sp(self, income, **kw):
        return schedule_sp(eligibility_income={"1": str(income)}, tax_line_12="307", reviewed=True, **kw)

    def test_table(self):
        for income, kw, pct in ((6500, {}, "1"), (6501, {}, "0.9"), (6750, {}, "0.9"), (8750, {}, "0.1"),
                                (8751, {}, "0"), (13000, dict(married=True), "1"),
                                (22600, dict(married=True, dependent_children=1), "0.9")):
            self.assertEqual(self.sp(income, **kw)["15"], D(pct), (income, kw))
        self.assertEqual(self.sp(6600)["16"], D(276))  # 307 x .9 = 276.30

    def test_nonresident_and_sp_on_return(self):
        r = compute_pa40(taxpayer={"1a": "7000"}, residency="nonresident", pa_source_amounts_confirmed=True,
                         nonresident_withholding="10", use_tax="0", sp=dict(eligibility_income={"1": "7000"}),
                         reviewed=True)
        self.assertEqual((r["12"], r["21"], r["18"]), (D(215), D(172), D(10)))

    def test_refusals(self):
        base = dict(taxpayer={"1a": "7000"}, use_tax="0", reviewed=True)
        for kw in (dict(residency="x"), dict(residency="part_year"), dict(nonresident_withholding="1"),
                   dict(residency="nonresident", pa_source_amounts_confirmed=True, resident_credit="1"),
                   dict(sp=dict(eligibility_income={"1": "1"})),
                   dict(sp=dict(eligibility_income={"1": "7000"}), sp_forgiveness_credit="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_pa40(**base, **kw)
        for kw in (dict(claimed_as_dependent=True), dict(dependent_children=10)):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.sp(1, **kw)
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                self.sp(1)
