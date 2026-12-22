import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_nj_1040nr import compute_1040nr
from taxora.state_nj_nj1040 import tax_on_taxable_income


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_1040nr(filing_status="single", income_everywhere={}, income_new_jersey={})


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Nj1040nrTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", income_everywhere={"15": "80000"}, income_new_jersey={"15": "20000"},
                    reviewed=True)
        base.update(kw)
        return compute_1040nr(**base)

    def test_percentage(self):
        r = self.run_(withholding="1000")
        tax = tax_on_taxable_income(filing_status="single", taxable_income="79000")
        self.assertEqual((r["30"], r["39"], r["40"], r["41"]), (D(1000), D(79000), tax, D("0.2500")))
        self.assertEqual(r["42"], (tax * D("0.25")).quantize(D(1), "ROUND_HALF_UP"))
        self.assertEqual(r["64"], D(1000) - r["42"])
        self.assertEqual(self.run_(months_nonresident=6, dependents=1)["30"], D(1250))
        self.assertEqual(self.run_(income_everywhere={"15": "10000"})["40"], D(0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(filing_status="x"), dict(months_nonresident=0),
                   dict(income_everywhere={"99": "1"}), dict(apply_to_next_year="1"), dict(college_dependents=1)):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
