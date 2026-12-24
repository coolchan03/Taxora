import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ny_it204 import compute_it204


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            compute_it204(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NyIt204Tests(unittest.TestCase):
    def test_income_and_goods(self):
        r = compute_it204(income={"1": "500000", "2": "10000", "6": "-3000", "9": "500", "11": "100000", "18": "9000", "19": "4000", "23a": "7", "24": "1000"},
                          cost_of_goods={"27": "20000", "28": "150000", "33": "30000"}, shares={"88a": "900", "88b": "1000", "94": "-5"}, reviewed=True)
        # 490,000 - 140,000 = 350,000; - 3,000 + 500 = 347,500; deductions 100,000 + 5,000 + 7 + 1,000
        self.assertEqual((r["4"], r["10"], r["20"], r["25"], r["26"], r["86"], r["89"]), (140000, 347500, 5000, 106007, 241493, 241493, -100))

    def test_books_and_balance_sheet(self):
        r = compute_it204(books={"66": "100", "69": "20", "72": "50"}, capital={"75": "-10", "78": "100", "81": "30"},
                          balance_sheet={"40": {"begin": "10", "end": "20"}, "49": {"end": "100"}, "50": {"end": "30"}, "64": {"begin": "10", "end": "90"}}, reviewed=True)
        self.assertEqual((r["70"], r["74"], r["80"], r["85"]), (120, 70, 90, 60))
        self.assertEqual((r["49c"], r["50c"], r["50d"], r["57b"], r["57d"], r["65b"], r["65d"]), (100, 30, 70, 10, 90, 10, 90))

    def test_allocation(self):
        r = compute_it204(allocation={"119": {"a": "7000", "b": "2000"}, "120": {"a": "1000", "b": "1000"}, "123": {"a": "40000", "b": "10000"}}, reviewed=True)
        # property 10,000 / 15,000 = 66.67% (the instructions' own example); payroll 25%; no gross income factor
        self.assertEqual((r["120a"], r["122c"], r["123c"], r["125"], r["126"]), (8000, D("66.67"), 25, D("91.67"), D("45.84")))

    def test_codes(self):
        r = compute_it204(itemized_additions=[{"code": "A", "amount": "5"}, {"code": "C", "amount": "7"}], itemized_subtractions=[{"code": "B", "amount": "2"}],
                          flow_through_credits=[{"code": "633", "amount": "9"}], other={"108": "3"}, reviewed=True)
        self.assertEqual((r["111b"], r["112"], r["114"], r["147a"], r["108"]), (7, 12, 2, 9, 3))

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(income={"3": "1"}), dict(income={"1": "-1"}), dict(income={"1": "5", "4": "2"}, cost_of_goods={"28": "3"}),
                    dict(income={"1": "5"}, shares={"86": "4"}), dict(allocation={"119": {"a": "1", "b": "2"}}), dict(allocation={"119": {"a": "0"}}),
                    dict(allocation={"118": {"a": "1"}}), dict(itemized_additions=[{"amount": "1"}]), dict(itemized_additions=[{"code": "A", "amount": "1"}] * 7),
                    dict(balance_sheet={"57": {"end": "1"}}), dict(shares={"100": "1"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_it204(**{"reviewed": True, **bad})
