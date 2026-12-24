"""Form 1120-S (2025) Schedule B, Other Information (taxora/form1120s_schedule_b.py).

Sources: 2025 Form 1120-S pages 2-3 and the Instructions for Form 1120-S (2025), Schedule B,
questions 3, 4, 5, 10, 11 (total receipts list), 12 and 14. IRS ATS 1120-S scenario 5 answers
every question No, with a hybrid method, Construction and Pyrotechnics; its total receipts are
1,134,599, so question 11 is No.
"""
import copy
import unittest
from decimal import Decimal as D

from taxora.form1120s_return import build
from taxora.form1120s_schedule_b import compute
from taxora.individual_payroll import WorkpaperError

from test_form1120s_return import ats5, schedule_b_no


def run(answers=None, kinds=("individual",), receipts="100000", assets="100000", end_shares=100):
    return compute(answers or schedule_b_no(), shareholder_kinds=list(kinds), total_receipts=D(receipts),
                   total_assets=D(assets), end_shares=end_shares)


class Figured(unittest.TestCase):
    def test_ats5(self):
        r = build(ats5())
        b = r["schedule_b"]
        self.assertEqual((b["1"], b["2a"], b["2b"]), ({"other": "Hybrid"}, "Construction", "Pyrotechnics"))
        self.assertEqual([b[k] for k in ("3", "4a", "4b", "5a", "5b", "6", "7", "9", "10", "11", "12", "13",
                                         "14a", "15", "16")], [False] * 15)
        self.assertEqual(b["11_parts"]["total_receipts"], D("1134599"))
        self.assertFalse(any("Schedule B" in item for item in r["open_items"]))

    def test_question_3_from_shareholder_types(self):
        b, open_items = run(kinds=("individual", "qsst"))
        self.assertTrue(b["3"])
        self.assertIn("Schedule B-1", open_items[0])

    def test_question_11_both_under_250000(self):
        self.assertTrue(run(receipts="249999.99", assets="249999.99")[0]["11"])
        self.assertFalse(run(receipts="250000", assets="1000")[0]["11"])      # "less than" $250,000
        self.assertFalse(run(receipts="1000", assets="250000")[0]["11"])

    def test_question_10_any_part(self):
        b, open_items = run(schedule_b_no(**{"10": {"a": False, "b": True, "c": False}}))
        self.assertTrue(b["10"])
        self.assertIn("Form 8990", open_items[0])

    def test_question_4_rows_and_qsub_date(self):
        row = {"name": "Sub Inc", "ein": "00-0000009", "country": "US", "percent": "100", "qsub_date": "2025-03-01"}
        b, _ = run(schedule_b_no(**{"4a": [row]}))
        self.assertTrue(b["4a"])
        self.assertEqual(b["4a_rows"][0]["percent"], D("100"))
        with self.assertRaisesRegex(WorkpaperError, "only when column \\(iv\\) is 100%"):
            run(schedule_b_no(**{"4a": [dict(row, percent="80")]}))
        with self.assertRaisesRegex(WorkpaperError, "takes the EIN, or null"):
            run(schedule_b_no(**{"4a": [dict(row, ein="")]}))
        self.assertIsNone(run(schedule_b_no(**{"4a": [dict(row, ein=None)]}))[0]["4a_rows"][0]["ein"])

    def test_question_5b_against_item_d(self):
        b, open_items = run(schedule_b_no(**{"5b": {"outstanding": 100, "if_executed": 120}}))
        self.assertEqual((b["5b"], open_items), (True, []))
        _, open_items = run(schedule_b_no(**{"5b": {"outstanding": 90, "if_executed": 120}}))
        self.assertIn("item D (100)", open_items[0])
        with self.assertRaisesRegex(WorkpaperError, "5b\\(ii\\) can't be less"):
            run(schedule_b_no(**{"5b": {"outstanding": 100, "if_executed": 99}}))

    def test_questions_12_and_15_amounts(self):
        b, open_items = run(schedule_b_no(**{"12": "15000", "15": "0"}))
        self.assertEqual((b["12"], b["12_amount"], b["15"]), (True, D("15000"), True))
        self.assertIn("Form 8996", open_items[0])


class Refused(unittest.TestCase):
    def test_14b_only_after_yes(self):
        with self.assertRaisesRegex(WorkpaperError, "14b is skipped"):
            run(schedule_b_no(**{"14b": True}))
        with self.assertRaisesRegex(WorkpaperError, "question 14b needs Yes"):
            run(schedule_b_no(**{"14a": True}))
        b, open_items = run(schedule_b_no(**{"14a": True, "14b": False}))
        self.assertIn("Forms 1099", open_items[0])

    def test_shape(self):
        bad = schedule_b_no()
        del bad["16"]
        with self.assertRaisesRegex(WorkpaperError, "schedule_b needs exactly"):
            run(bad)
        with self.assertRaisesRegex(WorkpaperError, "question 1 needs"):
            run(schedule_b_no(**{"1": "hybrid"}))
        with self.assertRaisesRegex(WorkpaperError, "can't be negative"):
            run(schedule_b_no(**{"8": "-1"}))

    def test_question_11_yes_with_form_8825_income_is_open(self):
        # Raise the $250,000 limit so ATS scenario 5 answers Yes; its Schedule K line 2 is 3,575.
        from unittest import mock
        from taxora import form1120s_schedule_b
        with mock.patch.object(form1120s_schedule_b, "LIMIT_11", D("10000000")):
            r = build(ats5())
        self.assertTrue(r["schedule_b"]["11"])
        self.assertTrue(any("Form 8825 lines 2, 21 and 22a" in item for item in r["open_items"]))

    def test_missing_schedule_b_is_open(self):
        q = copy.deepcopy(ats5())
        del q["schedule_b"]
        r = build(q)
        self.assertIsNone(r["schedule_b"])
        self.assertIn("Schedule B (Other Information) answers aren't given (schedule_b).", r["open_items"])


if __name__ == "__main__":
    unittest.main()


class ScheduleB1(unittest.TestCase):
    """Schedule B-1 (Form 1120-S) (Rev. 12-2020) rows from items F2 and F3."""

    def test_rows_in_the_return(self):
        q = ats5()
        q["shareholders"]["SH5"]["kind"] = "grantor_trust"
        q["shareholders"]["SH5"]["beneficial_owner"] = {"name": "Grantor Person", "tin": "000-00-0009"}
        r = build(q)
        self.assertTrue(r["schedule_b"]["3"])
        self.assertEqual(r["schedule_b1"], [{"shareholder": "SH5", "a": q["shareholders"]["SH5"]["name"],
                                             "b": q["shareholders"]["SH5"]["tin"], "c": "Grantor trust",
                                             "d": {"name": "Grantor Person", "tin": "000-00-0009"}}])
        self.assertFalse(any("Schedule B-1" in item for item in r["open_items"]))
        q["shareholders"]["SH5"]["beneficial_owner"]["tin"] = "00-0000009"
        with self.assertRaisesRegex(WorkpaperError, "SSN"):
            build(q)
        self.assertIsNone(build(ats5())["schedule_b1"])
