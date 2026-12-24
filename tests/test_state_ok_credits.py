"""Hand-worked checks of the Oklahoma refundable credit forms."""
import unittest
from decimal import Decimal as D

from taxora import state_ok_credits as s
from test_state_mo_schedules import keys as run

HERE = {"full_year_resident": True}
OK = {"meets_2020_federal_rules": True}


class OklahomaCreditTests(unittest.TestCase):
    def test_table_rows(self):
        # Rows of the official table, with the printed example (2,455 dollars and one child is 842) and the short last rows.
        for income, children, joint, credit in ((1, 0, False, 2), (2455, 1, False, 842), (6100, 3, True, 2756), (7000, 0, False, 538), (10500, 1, False, 3584),
                                                (25200, 1, True, 3584), (13550, 0, False, 172), (15800, 0, False, 1), (47400, 2, False, 4), (47600, 1, True, 4),
                                                (53250, 2, True, 12), (56800, 3, True, 5), (56844, 3, True, 0), (0, 1, False, 0)):
            with self.subTest(income=income, children=children):
                self.assertEqual(s.eic_2020(D(income), children, joint), credit)

    def test_511eic(self):
        # 2024: 2,455 of wages is 842. 2025: 13,000 + business 1,000 - 70 = 13,930 is 3,584; agi of 41,000 is above 19,350: 41,025 gives 117.
        r = run(s.compute_511eic, **OK, qualifying_children="1", line_1a=2455, line_17a=2455, line_1b=13000, line_6b=1000, line_9b=70, line_17b=41000)
        self.assertEqual([r[k] for k in ("16a", "20a", "10b", "15b", "16b", "19b", "20b", "21")], [842, 842, 930, 13930, 3584, 117, 117, 842])

    def test_538(self):
        r = run(s.compute_538s, **HERE, spouse=True, dependents="2", line_1=30000, line_4=5000)
        self.assertEqual([r[k] for k in ("14", "d", "15")], [35000, 4, 160])
        r = run(s.compute_538h, **HERE, age_65_or_totally_disabled=True, line_4=11050, line_15=250)
        self.assertEqual([r[k] for k in ("16", "17", "19")], [111, 139, 139])
        r = run(s.compute_538h, **HERE, age_65_or_totally_disabled=True, files_oklahoma_income_tax_return=True, line_15=900)
        self.assertEqual(r["18"], 200)

    def test_refusals(self):
        for function, values, words in (
            (s.compute_538s, {}, "whole year"), (s.compute_538s, {**HERE, "received_tanf": True}, "TANF"), (s.compute_538s, {**HERE, "dependents": "-1"}, "whole number"),
            (s.compute_538s, {**HERE, "line_1": 20001}, "over the limit"), (s.compute_538s, {**HERE, "age_65_or_disabled": True, "line_1": 50001}, "over the limit"),
            (s.compute_538h, {**HERE}, "65 or older"), (s.compute_538h, {**HERE, "age_65_or_totally_disabled": True, "line_1": 12001}, "12,000"),
            (s.compute_511eic, {}, "2020 federal rules"), (s.compute_511eic, {**OK, "qualifying_children": "4"}, "0 to 3"), (s.compute_511eic, {**OK, "line_2a": 1}, "line 1"),
        ):
            with self.subTest(words=words, values=values), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
