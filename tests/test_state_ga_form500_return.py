import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ga_form500_return import compute_ga500, compute_ind_cr


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((compute_ga500, dict(filing_status="single", federal_agi="1")),
                           (compute_ind_cr, dict(tax_after_other_credits="1"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Ga500Tests(unittest.TestCase):
    def test_full_year(self):
        r = compute_ga500(filing_status="single", federal_agi="60000.40", qualified_dependents="1",
                          schedule_1_additions={"1": "500"}, schedule_1_subtractions={"7a": "2000"}, withholding="2500",
                          gifts={"34": "10"}, reviewed=True)
        self.assertEqual((r["8"], r["9"], r["s1-14"], r["13"], r["15c"]), (60000, -1500, -1500, 46500, 42500))
        # 5.19% of 42,500 = 2,205.75
        self.assertEqual((r["16"], r["30"], r["46"]), (2206, 294, 284))
        self.assertEqual(compute_ga500(filing_status="mfj", federal_agi="100000", itemized_deductions="30000",
                                       itemized_adjustment="4000", reviewed=True)["15c"], 74000)

    def test_nonresident(self):
        r = compute_ga500(filing_status="single", federal_agi="80000", part_year_or_nonresident=True,
                          schedule_3_total={"1": "80000"}, schedule_3_georgia={"1": "20000"}, reviewed=True)
        # 25% of 12,000 = 3,000; 17,000 x 5.19% = 882.30
        self.assertEqual((r["s3-1b"], r["s3-9"], r["s3-9-digits"], r["s3-13"], r["15a"], r["16"]),
                         (60000, D("25.00"), 2500, 3000, 17000, 882))

    def test_refusals(self):
        base = dict(filing_status="single", federal_agi="50000", reviewed=True)
        for kw in (dict(reviewed=False), dict(filing_status="x"), dict(schedule_1_additions={"9": "1"}),
                   dict(schedule_3_total={"1": "1"}), dict(gifts={"31": "1"}), dict(withholding="-1"),
                   dict(part_year_or_nonresident=True, schedule_1_additions={"1": "1"}),
                   dict(part_year_or_nonresident=True, schedule_3_total={"5": "1"})):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_ga500(**{**base, **kw})

    def test_ind_cr(self):
        r = compute_ind_cr(tax_after_other_credits="2000", federal_child_care_credit="1201", caregiving_expenses="1800",
                           home_features="250", disaster_assistance="900", foster_children_before_2021="1", reviewed=True)
        # 50% of 1,201 = 601; 10% of 1,800 limited to 150; 250; 500; 499 left for the 2,000 foster credit
        self.assertEqual((r["2"], r["4"], r["1"], r["6"], r["8"], r["208-4"], r["13"]), (601, 150, 250, 500, 499, 1501, 2000))
        r = compute_ind_cr(tax_after_other_credits="20000", physician_rotations="10", foster_children_first_five_years="1",
                           teacher_credit=True, guard_insurance_premiums="300", reviewed=True)
        self.assertEqual((r["10"], r["11"], r["12"], r["3"]), (8500, 6000, 3000, 300))
        for kw in (dict(reviewed=False), dict(home_features="501"), dict(physician_rotations="11"),
                   dict(physician_rotations="6", nurse_or_pa_rotations="6"), dict(caregiving_expenses="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_ind_cr(**{**dict(tax_after_other_credits="1", reviewed=True), **kw})


if __name__ == "__main__":
    unittest.main()
