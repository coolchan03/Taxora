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


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class WiScheduleNRTests(unittest.TestCase):
    def test_nonresident_trust(self):
        from taxora.state_wi_form1 import tax
        # Interest 30,000 (non-Wisconsin), Wisconsin rents 20,000, fees 1,000 (400 Wisconsin), taxes 500 (not deductible
        # for Wisconsin), exemption 100: 24a = 50,000 - 1,500 - 100 = 48,400; 24b = 20,000 - 400 - 100 = 19,500.
        # Part II: 1 = 48,400 (Form 2 line 1), 2 = 19,500, so 4 = 28,900 goes to Form 2 line 4; line 5 = 19,500.
        lines = {"1": {"a": "30000", "c": "30000"}, "5": {"a": "20000", "b": "20000"}, "11": {"a": "500", "c": "500"},
                 "12": {"a": "1000", "b": "400", "c": "600"}, "22": {"a": "100", "b": "100"}}
        r = compute_wi_form2(federal_taxable_income="48400", schedule_nr_lines=lines, reviewed=True)
        nr = r["schedule_nr"]
        self.assertEqual((nr["9a"], nr["17a"], nr["17c"], nr["24a"], nr["24b"], nr["II3"], nr["II4"]),
                         (50000, 1500, 1100, 48400, 19500, 0, 28900))
        self.assertEqual((r["2"], r["4"], r["5"], r["6a"]), (0, 28900, 19500, tax("single", "19500")))

    def test_negative_federal_income(self):
        from taxora.state_wi_form2 import figure_schedule_nr
        # Line 1 = -1,000 and line 2 = 500: the instructions add 1,000 and 500 -> 1,500 on line 3 (Form 2 line 2).
        nr = figure_schedule_nr({"5": {"b": "500"}}, "-1000")
        self.assertEqual((nr["II3"], nr["II4"]), (1500, 0))
        # Both negative, line 1 = -300 and line 2 = -1,000: line 2 is more as a positive amount, so 1,000 - 300 = 700 on line 4.
        nr = figure_schedule_nr({"5": {"b": "-1000"}}, "-300")
        self.assertEqual((nr["II3"], nr["II4"]), (0, 700))
        with self.assertRaises(ValueError):
            figure_schedule_nr({"11": {"b": "5"}}, "0")
        with self.assertRaises(ValueError):
            compute_wi_form2(schedule_nr={"2": 1}, schedule_nr_lines={}, reviewed=True)
