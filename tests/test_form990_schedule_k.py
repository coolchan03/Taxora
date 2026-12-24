"""Schedule K (taxora/form990_schedule_k.py)."""
import unittest
from decimal import Decimal as D

from taxora.form990_schedule_k import part2, part3


def issue(**kw):
    a = {k: "0" for k in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12")}
    a.update({"3": "5000000", "4": "300000", "13": 2023})
    a.update(kw)
    return a


class KTests(unittest.TestCase):
    def test_part2_no_forced_tie(self):
        r = part2(issues=[issue()], filing_year=2025, reviewed=True)
        self.assertEqual((r[0]["3"], r[0]["4"], r[0]["13"]), (D("5000000.00"), D("300000.00"), 2023))

    def test_part3_line6(self):
        r = part3(issues=[{"4": "12.5", "5": "7.5", "8a": False, "8b": None},
                          {"4": "60", "5": "40", "8a": True, "8b": "10"}], reviewed=True)
        self.assertEqual([x["6"] for x in r], [D("20.0"), D("100")])

    def test_refusals(self):
        for bad in (issue(**{"13": 2026}), issue(**{"13": "2023"}), issue(**{"7": "-1"})):
            with self.assertRaises(ValueError):
                part2(issues=[bad], filing_year=2025, reviewed=True)
        missing = issue()
        del missing["9"]
        with self.assertRaises(ValueError):
            part2(issues=[missing], filing_year=2025, reviewed=True)
        for bad in ({"4": "60", "5": "41", "8a": False, "8b": None}, {"4": "101", "5": "0", "8a": False, "8b": None},
                    {"4": "1", "5": "1", "8a": True, "8b": None}, {"4": "1", "5": "1", "8a": False, "8b": "5"},
                    {"4": "1", "5": "1", "8a": None, "8b": None}):
            with self.assertRaises(ValueError):
                part3(issues=[bad], reviewed=True)
        with self.assertRaises(ValueError):
            part2(issues=[issue()] * 5, filing_year=2025, reviewed=True)


if __name__ == "__main__":
    unittest.main()
