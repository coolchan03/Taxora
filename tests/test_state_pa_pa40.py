import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_pa_pa40 import compute_pa40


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
