"""Form 990-PF (2025) whole-return ties (taxora/form990pf_return.py), worked by hand from
f990pf--2025.pdf and i990pf--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.form990pf_return import build_form990pf


def inputs():
    return {
        "part1": {"entries": {"1": {"a": "100000"}, "4": {"a": "50000", "b": "50000"},
                              "6a": {"a": "10000"}, "7": {"b": "10000"},
                              "13": {"a": "20000", "b": "5000", "d": "15000"},
                              "25": {"a": "60000", "d": "60000"}}},
        "part2": {"entries": {"1": {"a": "100000", "b": "150000", "c": "150000"},
                              "10b": {"a": "900000", "b": "930000", "c": "1100000"},
                              "28": {"a": "1000000", "b": "1080000"}},
                  "method": "other", "under_5000": False},
        "part3": {"line3": "0", "line5": "0"},
        "part4": {"rows": [{"description": "publicly traded securities", "e": "40000", "f": "0", "g": "30000"}],
                  "line3": None},
        "part5": {"kind": "domestic", "line2": "0", "line4": "0", "credits": {"6a": "800", "6b": "0", "6c": "0",
                                                                             "6d": "0"}, "line8": "0"},
        "part9": {"line1a": "1000000", "line1b": "50000", "line1c": "0", "line2": "0"},
        "part10": {"line2b": "0", "line4": "0", "line6": "0"},
        "part11": {"line1b": "0", "line2": "0", "line3a": "0", "line3b": "0"},
        "part12": {"line2a": "0", "line2b": "0", "carryovers": {}},
    }


class Form990PFReturnTests(unittest.TestCase):
    def test_nonoperating_foundation(self):
        # Part I: 12(a) 160,000, 26(a) 80,000, 27a 80,000; 12(b) 60,000, 26(b) 5,000, 27b 55,000; 26(d)
        # 75,000. Part V 1 = 55,000 x 1.39% = 764.50, overpaid 35.50. Part IX 6 = 5% of (1,050,000 less
        # 1.5%) = 51,712.50. Part X 7 = 51,712.50 - 764.50 = 50,948. Part XII: 4d 50,948, 4e and 6a
        # 24,052. Part III ends at 1,080,000 = Part II line 29 (b).
        r = build_form990pf(operating=False, inputs=inputs(), reviewed=True)
        self.assertEqual((r["part1"]["27a"], r["part1"]["27b"], r["part1"]["26"]["d"]),
                         (D("80000.00"), D("55000.00"), D("75000.00")))
        self.assertEqual((r["part5"]["1"], r["part5"]["10"]), (D("764.50"), D("35.50")))
        self.assertEqual((r["part9"]["6"], r["part10"]["7"], r["part11"]["4"]),
                         (D("51712.50"), D("50948.00"), D("75000.00")))
        self.assertEqual((r["part12"]["4d"], r["part12"]["4e"], r["part12"]["6a"], r["part12"]["9"]),
                         (D("50948.00"), D("24052.00"), D("24052.00"), D("24052.00")))
        self.assertEqual((r["part3"]["6"], r["item_i"], r["part4"]["3"]),
                         (D("1080000.00"), D("1250000.00"), None))

    def test_part_15a_tied_to_part_i(self):
        # Part I column (a): 4 = 50,000 dividends and 6a = 10,000 gain; line 13 = 60,000; worksheet
        # 60,000 - 0 + 100,000 (line 1) + 0 = 160,000 = line 12 (a).
        q = inputs()
        q["part15a"] = {"rows": {"4": {"d": "50000"}, "8": {"d": "10000"}}}
        r = build_form990pf(operating=False, inputs=q, reviewed=True)
        self.assertEqual((r["part15a"]["13"], r["part15a"]["worksheet"]), (D("60000.00"), D("160000.00")))
        q["part15a"] = {"rows": {"4": {"d": "50000"}}}
        with self.assertRaisesRegex(ValueError, "Part I line 6a"):
            build_form990pf(operating=False, inputs=q, reviewed=True)

    def test_operating_foundation(self):
        q = inputs()
        del q["part10"], q["part12"]
        q["part4"]["line3"] = "2000"
        q["part1"]["entries"]["8"] = {"c": "2500"}  # 2,000 + 500 debt-financed short-term gain
        q["part13"] = {"alternative": "endowment", "method": "aggregate",
                       "years": {y: {"adjusted_net_income": "60000", "minimum_investment_return": "50000",
                                     "qualifying": "75000", "not_direct": "0"}
                                 for y in ("2025", "2024", "2023", "2022")}}
        r = build_form990pf(operating=True, inputs=q, debt_financed_short_term_gain="500", reviewed=True)
        self.assertTrue(r["part13"]["operating_foundation_tests_met"])
        self.assertNotIn("part10", r)

    def test_refusals(self):
        def bad(change, operating=False, **kw):
            q = inputs()
            change(q)
            with self.assertRaises(ValueError):
                build_form990pf(operating=operating, inputs=q, reviewed=True, **kw)
        bad(lambda q: q["part1"]["entries"].update({"7": {"b": "9000"}}))  # not Part IV line 2
        bad(lambda q: q["part1"]["entries"].update({"8": {"c": "100"}}))  # nonoperating line 8 (c)
        bad(lambda q: q["part1"]["entries"]["7"].update({"a": "10000"}))  # line 7 is column (b) only
        bad(lambda q: q["part11"].update({"line1a": "1"}))
        bad(lambda q: q["part10"].update({"line1": "1"}))
        bad(lambda q: q["part5"].update({"kind": "exempt_foreign"}))
        bad(lambda q: q["part5"].update({"kind": "exempt_operating"}))
        bad(lambda q: q["part3"].update({"line3": "1"}))  # Part III no longer ends at Part II line 29
        bad(lambda q: q.pop("part12"))
        bad(lambda q: None, operating=True)  # Parts X and XII given, Part XIII missing
        bad(lambda q: None, debt_financed_short_term_gain="5")


    def test_foreign_foundations(self):
        # Part I: 12(a) 150,000 (100,000 gifts, 50,000 interest), 12(b) 50,000; 26(a) 60,000; 27a 90,000.
        # Part V: 4% of 50,000 = 2,000. Part III: 1,000,000 + 90,000 = 1,090,000.
        q = inputs()
        q["part1"] = {"entries": {"1": {"a": "100000"}, "4": {"a": "50000", "b": "50000"},
                                  "25": {"a": "60000", "d": "60000"}}}
        q["part2"] = {"entries": {"1": {"a": "1000000", "b": "1090000", "c": "1090000"},
                                  "28": {"a": "1000000", "b": "1090000"}}, "method": "other", "under_5000": False}
        q["part5"]["kind"] = "exempt_foreign"
        q["part5"]["credits"]["6a"] = "0"
        d2 = {k: q[k] for k in ("part1", "part2", "part3", "part5")}
        r = build_form990pf(operating=False, inputs=d2, foreign="d2", reviewed=True)
        self.assertEqual((r["part5"]["1"], r["part3"]["6"], r["part4"]), (D("2000.00"), D("1090000.00"), None))
        self.assertNotIn("part9", r)
        del q["part4"]
        r = build_form990pf(operating=False, inputs=q, foreign="d1", reviewed=True)
        self.assertIn("part12", r)
        for bad in ({**d2, "part4": inputs()["part4"]}, {**d2, "part12": inputs()["part12"]}):
            with self.assertRaises(ValueError):
                build_form990pf(operating=False, inputs=bad, foreign="d2", reviewed=True)
        with self.assertRaisesRegex(ValueError, "line 7"):  # a foreign foundation leaves line 7 empty
            q2 = dict(d2, part1={"entries": {**d2["part1"]["entries"], "7": {"b": "1"}}})
            build_form990pf(operating=False, inputs=q2, foreign="d2", reviewed=True)
        # A foreign foundation claiming operating status may be an exempt operating foundation.
        op = dict(d2, part5=dict(d2["part5"], kind="exempt_operating"), part9=inputs()["part9"],
                  part11=inputs()["part11"],
                  part13={"alternative": "endowment", "method": "aggregate",
                          "years": {y: {"adjusted_net_income": "60000", "minimum_investment_return": "50000",
                                        "qualifying": "75000", "not_direct": "0"}
                                    for y in ("2025", "2024", "2023", "2022")}})
        self.assertEqual(build_form990pf(operating=True, inputs=op, foreign="d2", reviewed=True)["part5"]["1"],
                         D("0.00"))
        with self.assertRaises(ValueError):  # exempt_foreign tax needs a foreign foundation
            build_form990pf(operating=False, inputs=d2, reviewed=True)


if __name__ == "__main__":
    unittest.main()
