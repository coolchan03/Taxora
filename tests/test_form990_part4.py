"""Form 990 (2025) Part IV checklist (taxora/form990_part4.py). Synthetic values, checked by hand.
Source: f990--2025.pdf Part IV lines 1-38."""
import unittest

from taxora.form990_part4 import ANSWER_LINES, part4

NO = {line: False for line in ANSWER_LINES}
AMOUNTS = {k: "0" for k in ("5", "10", "12", "13", "15", "16", "21", "22", "25", "1c", "8a", "9a",
                            "1", "2", "3_foreign_orgs", "3_foreign_individuals", "6", "11e")}


def run(answers=None, amounts=None):
    return part4(answers={**NO, **(answers or {})}, amounts={**AMOUNTS, **(amounts or {})},
                 reviewed=True)


def sched(result):
    return {(s["schedule"], s["parts"]) for s in result["schedules"]}


class Part4Tests(unittest.TestCase):
    def test_all_no_still_needs_schedule_o(self):
        r = run()
        self.assertEqual(sched(r), {("O", "all Form 990 filers")})

    def test_501c3_needs_schedule_a(self):
        self.assertIn(("A", ""), sched(run({"1": True})))

    def test_buildings_report_triggers_schedule_d_part_vi(self):
        r = run(amounts={"10": "4000.00", "16": "5000.00"})
        self.assertIn(("D", "Part VI"), sched(r))

    def test_five_percent_test_for_other_securities(self):
        # 5% of 100,000 = 5,000: exactly 5,000 is "5% or more" -> Yes; 4,999.99 -> No.
        yes = run(amounts={"12": "5000.00", "16": "100000.00"})
        no = run(amounts={"12": "4999.99", "16": "100000.00"})
        self.assertTrue(yes["answers"]["11b"])
        self.assertFalse(no["answers"]["11b"])
        self.assertIn(("D", "Part VII"), sched(yes))

    def test_grant_thresholds_are_more_than(self):
        self.assertFalse(run(amounts={"1": "5000.00"})["answers"]["21"])
        self.assertTrue(run({"21": True}, amounts={"1": "5000.01"})["answers"]["21"])
        # Two $4,000 grants total 8,000 but no recipient got more than $5,000 (i990 line 21).
        self.assertFalse(run({"21": False}, amounts={"1": "8000.00"})["answers"]["21"])
        with self.assertRaisesRegex(ValueError, "line 21"):
            run(amounts={"1": "8000.00"})
        with self.assertRaisesRegex(ValueError, "line 15"):
            run({"15": True}, amounts={"3_foreign_orgs": "5000.00"})

    def test_fundraising_fee_and_event_thresholds(self):
        self.assertTrue(run(amounts={"6": "10000.00", "11e": "5000.01"})["answers"]["17"])
        self.assertFalse(run(amounts={"1c": "10000.00", "8a": "5000.00"})["answers"]["18"])

    def test_related_party_receivable_triggers_schedule_l_part_ii(self):
        self.assertIn(("L", "Part II"), sched(run(amounts={"22": "1.00"})))

    def test_sub_question_asked_only_when_parent_yes(self):
        with self.assertRaisesRegex(ValueError, "24b"):
            run({"24a": True})
        with self.assertRaisesRegex(ValueError, "skipped"):
            run({"24b": True})
        ok = run({"24a": True, "24b": False, "24c": False, "24d": False})
        self.assertIn(("K", ""), sched(ok))

    def test_missing_answer_is_refused(self):
        answers = dict(NO)
        del answers["23"]
        with self.assertRaisesRegex(ValueError, "line 23"):
            part4(answers=answers, amounts=AMOUNTS, reviewed=True)

    def test_12b_optional_when_12a_no(self):
        r = run({"12b": True})
        self.assertEqual(len(r["optional"]), 1)

    def test_line_9_custodian_answer_is_required_and_triggers_schedule_d_part_iv(self):
        answers = dict(NO)
        del answers["9_custodian_or_credit_counseling"]
        with self.assertRaisesRegex(ValueError, "9_custodian"):
            part4(answers=answers, amounts=AMOUNTS, reviewed=True)
        self.assertIn(("D", "Part IV"), sched(run({"9_custodian_or_credit_counseling": True})))
        self.assertIn(("D", "Part IV"), sched(run(amounts={"21": "1.00"})))

    def test_refuses_unreviewed_and_negative(self):
        with self.assertRaises(ValueError):
            part4(answers=NO, amounts=AMOUNTS, reviewed=False)
        with self.assertRaises(ValueError):
            run(amounts={"22": "-1.00"})


if __name__ == "__main__":
    unittest.main()
