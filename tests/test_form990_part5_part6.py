"""Form 990 (2025) Parts V and VI (taxora/form990_part5_part6.py). Synthetic values, checked by hand.
Source: f990--2025.pdf Part V and Part VI."""
import unittest

from taxora.form990_part5_part6 import PART5_ALWAYS, PART6_ALWAYS, part5, part6

P5_NO = {k: False for k in PART5_ALWAYS}
P6_NO = {k: False for k in PART6_ALWAYS}
CONTACT = {"name": "Pat Treasurer", "address": "1 Main St", "telephone": "555-0100"}


def p5(answers=None, **kw):
    args = {"answers": {**P5_NO, **(answers or {})}, "line1a": 0, "line1b": 0, "line2a": 0,
            "unrelated_gross_income": "0", "reviewed": True}
    args.update(kw)
    return part5(**args)


def p6(answers=None, **kw):
    args = {"answers": {**P6_NO, **(answers or {})}, "line1a": 9, "line1b": 5,
            "line17_states": ["TX"], "line18_methods": ["own_website"],
            "line20_contact": CONTACT, "reviewed": True}
    args.update(kw)
    return part6(**args)


class Part5Tests(unittest.TestCase):
    def test_all_no_needs_no_sub_answers(self):
        r = p5()
        self.assertEqual(r["schedule_o"], [])
        self.assertEqual(r["part1_line5"], 0)

    def test_unrelated_income_1000_forces_3a_yes(self):
        with self.assertRaisesRegex(ValueError, "3a"):
            p5(unrelated_gross_income="1000.00")
        r = p5({"3a": True, "3b": True}, unrelated_gross_income="1000.00")
        self.assertTrue(r["answers"]["3b"])
        self.assertEqual(p5(unrelated_gross_income="999.99")["answers"]["3a"], False)

    def test_3b_no_needs_explanation(self):
        r = p5({"3a": True, "3b": False})
        self.assertTrue(any("3b" in s for s in r["schedule_o"]))

    def test_2b_asked_only_when_employees(self):
        with self.assertRaisesRegex(ValueError, "2b"):
            p5(line2a=3)
        self.assertTrue(p5({"2b": True}, line2a=3)["answers"]["2b"])
        with self.assertRaisesRegex(ValueError, "skipped"):
            p5({"2b": True}, line2a=0)

    def test_5c_needs_5a_or_5b(self):
        with self.assertRaisesRegex(ValueError, "5c"):
            p5({"5b": True})
        self.assertTrue(p5({"5b": True, "5c": True})["answers"]["5c"])

    def test_4b_country_required_when_foreign_account(self):
        with self.assertRaisesRegex(ValueError, "country"):
            p5({"4a": True})
        self.assertTrue(p5({"4a": True}, country_4b="Canada")["answers"]["4a"])

    def test_7d_count_only_when_7c_yes_and_14b_explanation(self):
        r = p5({"7c": True, "14a": True, "14b": False}, line7d=2)
        self.assertEqual(r["answers"]["7d"], 2)
        self.assertTrue(any("14b" in s for s in r["schedule_o"]))
        with self.assertRaises(ValueError):
            p5({"7c": True})

    def test_line_1b_not_more_than_1a_and_missing_answer(self):
        with self.assertRaisesRegex(ValueError, "1b"):
            p5(line1a=2, line1b=3)
        answers = dict(P5_NO)
        del answers["5a"]
        with self.assertRaisesRegex(ValueError, "5a"):
            part5(answers=answers, line1a=0, line1b=0, line2a=0, unrelated_gross_income="0",
                  reviewed=True)


class Part6Tests(unittest.TestCase):
    def test_feeds_part_i_lines_3_and_4(self):
        r = p6()
        self.assertEqual((r["part1_line3"], r["part1_line4"]), (9, 5))

    def test_schedule_o_for_yes_and_no_triggers(self):
        # Defaults are all No: 8a and 8b No need explanations; 11b and 19 always.
        text = " ".join(p6()["schedule_o"])
        self.assertIn("8a (No)", text)
        self.assertIn("8b (No)", text)
        self.assertIn("11b", text)
        self.assertIn("19", text)
        yes = " ".join(p6({"2": True, "8a": True, "8b": True, "15a": True})["schedule_o"])
        self.assertIn("line 2 (Yes)", yes)
        self.assertNotIn("8a (No)", yes)
        self.assertIn("15a (Yes)", yes)

    def test_sub_questions_follow_parents(self):
        with self.assertRaisesRegex(ValueError, "10b"):
            p6({"10a": True})
        r = p6({"10a": True, "10b": False})
        self.assertTrue(any("10b (No)" in s for s in r["schedule_o"]))
        with self.assertRaisesRegex(ValueError, "skipped"):
            p6({"12b": True})
        with self.assertRaisesRegex(ValueError, "16b"):
            p6({"16a": True})

    def test_independent_members_not_more_than_voting_members(self):
        with self.assertRaisesRegex(ValueError, "1b"):
            p6(line1a=4, line1b=5)

    def test_section_c_requirements(self):
        with self.assertRaisesRegex(ValueError, "line 18"):
            p6(line18_methods=[])
        with self.assertRaisesRegex(ValueError, "telephone"):
            p6(line20_contact={"name": "A", "address": "B", "telephone": " "})
        with self.assertRaisesRegex(ValueError, "line 17"):
            p6(line17_states=None)

    def test_unreviewed_refused(self):
        with self.assertRaises(ValueError):
            p6(reviewed=False)


if __name__ == "__main__":
    unittest.main()
