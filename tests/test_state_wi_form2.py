import unittest
from unittest import mock

from taxora import release_scope
from taxora.state_wi_form2 import KINDS, compute_wi_form2


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            compute_wi_form2(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class WiForm2Tests(unittest.TestCase):
    def test_resident_return(self):
        r = compute_wi_form2(federal_taxable_income="19000", schedule_a={"2": {"a": 50, "b": 1200}, "5": {"b": 300}, "8": {"b": 400}, "9": {"b": 60}}, schedule_b={"b": "-40"},
                             taxes={"6b": 25, "7": 10, "8": 5, "11b": 12}, payments={"12": 500, "13": 400, "18": 20, "22": 30, "24": 8}, reviewed=True)
        self.assertEqual((r["a1b"], r["a6b"], r["a7b"], r["a12b"], r["2"], r["4"], r["5"]), (0, 1500, 40, 500, 1500, 500, 20000))
        self.assertEqual((r["6a"], r["6c"], r["10"], r["11d"]), (750, 775, 760, 772))                       # tax table row 20,000 to 20,100
        self.assertEqual((r["17"], r["19"], r["20"], r["21"], r["23"], "25" in r), (900, 880, 100, 70, 0, False))

    def test_balance_due_and_schedule_nr(self):
        r = compute_wi_form2(federal_taxable_income="9000", schedule_nr={"2": 600, "4": 100}, payments={"12": 300, "24": 9}, reviewed=True)
        self.assertEqual((r["5"], r["6a"], r["23"], r["25"], r["20"]), (9500, 334, 34, 43, 0))

    def test_other_kinds(self):
        self.assertEqual(compute_wi_form2(kind=KINDS[2], federal_taxable_income="40000", reviewed=True)["6a"], 1400)
        r = compute_wi_form2(kind=KINDS[1], form_1_tax=812, reviewed=True)
        self.assertEqual((r["6a"], r["11d"], "5" in r), (812, 812, False))

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(kind="x"), dict(schedule_a={"2": {"b": 1}}, schedule_nr={"2": 1}), dict(form_1_tax=5), dict(schedule_a={"4": {"a": 1}}),
                    dict(kind=KINDS[1], federal_taxable_income="5"), dict(payments={"22": 1}), dict(taxes={"9": 1})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_wi_form2(**{"reviewed": True, **bad})
