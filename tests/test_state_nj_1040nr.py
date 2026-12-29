import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_nj_1040nr import allocate_wages, compute_1040nr
from taxora.state_nj_nj1040 import tax_on_taxable_income


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_1040nr(filing_status="single", income_everywhere={}, income_new_jersey={})
            with self.assertRaisesRegex(ValueError, "not active"):
                allocate_wages(wages="1")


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
        self.assertEqual(self.run_(months_nonresident=6, dependents=1, whole_year_income="90000")["30"], D(1250))
        # 10,000 - 1,000 exemption = 9,000 -> tax table 126; the filing threshold does not zero the tax.
        self.assertEqual(self.run_(income_everywhere={"15": "10000"})["40"], D(126))

    def test_lines_and_wage_allocation(self):
        r = self.run_(credits={"43": "10", "45": "20"}, other_payments={"52": "3000"}, donations={"61a": "5"},
                      other_deductions={"37a": "1000"}, income_everywhere={"15": "60000", "22": "20000"},
                      pension_exclusion_eligible=True)
        self.assertEqual((r["29A"], r["39"], r["41-percent"], r["46"], r["57"], r["61"]),
                         (D(60000), D(58000), "33.33", D(30), D(3000), D(5)))
        # 260 days worked, 65 of them outside New Jersey: 195 / 260 of 104,000
        r = allocate_wages(wages="104000", nonworking_days="105", days_outside_new_jersey="65", reviewed=True)
        self.assertEqual((r["72"], r["74"], r["75"]), (D(260), D(195), D(78000)))
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            allocate_wages(wages="1", nonworking_days="300", days_outside_new_jersey="66", reviewed=True)

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(filing_status="x"), dict(months_nonresident=0),
                   dict(income_everywhere={"99": "1"}), dict(income_new_jersey={"22": "1"}),
                   dict(months_nonresident=5), dict(apply_to_next_year="1"), dict(college_dependents=1)):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
