"""Form 1065 Schedule B answers and preview (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.form1065_schedule_b import KEYS, YES_NO, render_text, schedule_b
from taxora.form1065_schedule_b10 import question_10


def base():
    a = {k: False for k in YES_NO}
    a.update({"1": "c", "1_other": None, "16b": None, "11": False, "32": False,
              "13a": 0, "15": 0, "17": 0, "18": 0, "26": 0, "3a_rows": [], "3b_rows": [], "8_country": None,
              "13b_counts": {"form_8964": 0, "to_forms_5471": 0, "to_forms_8865": 0}, "14_forms_8805": None,
              "22_amount": None, "25_amount": None, "28_percent": None, "33_schedule_b2_total": None})
    assert set(a) == set(KEYS)
    return a


Q10 = question_10(section_754_election=False, effective_date=None)


class ScheduleB(unittest.TestCase):
    def test_plain_llc(self):
        model = schedule_b(base(), Q10)
        self.assertEqual(model["attachments"], [])
        self.assertTrue(model["partnership_representative_required"])
        text = render_text(model)
        self.assertIn("1  What type of entity is filing this return?  c. Domestic limited liability company", text)
        self.assertIn("31  Reserved for future use", text)
        self.assertIn("10e  Reserved for future use", text)

    def test_yes_answers_need_their_entries_and_attachments(self):
        a = base()
        a.update({"2b": True, "3a": True, "8": True, "8_country": "Canada", "16a": True, "16b": True,
                  "24b": True, "33": True, "33_schedule_b2_total": 12,
                  "3a_rows": [{"name": "Sub Corp", "ein": "12-3456789", "country": "US", "percent_voting_stock": "60"}]})
        model = schedule_b(a, question_10(section_754_election=True, effective_date="2024-01-01",
                                          section_743b_results=[{"trigger": "section_754_election", "transferee": "T",
                                                                 "computation": {"section_743b_adjustment": "10.00"}}]))
        self.assertEqual(model["attachments"], [
            "Schedule B-1, Information on Partners Owning 50% or More of the Partnership", "Form 8990",
            "Schedule B-2 (Form 1065)",
            "Statement for question 10b: computation and allocation of each basis adjustment"])
        self.assertFalse(model["partnership_representative_required"])
        text = render_text(model)
        self.assertIn("Sub Corp | 12-3456789 | US | 60", text)
        self.assertIn("10b  Yes  $10.00  ($0.00)", text)

    def test_refusals(self):
        cases = [dict(base(), **{"1": "f"}), dict(base(), **{"8": True}), dict(base(), **{"8_country": "Canada"}),
                 dict(base(), **{"16b": True}), dict(base(), **{"16a": True}),
                 dict(base(), **{"3a": True}), dict(base(), **{"22": True}),
                 dict(base(), **{"28": True, "28_percent": {"by_vote": "101", "by_value": "60"}}),
                 dict(base(), **{"13a": -1}), dict(base(), **{"5": None})]
        for a in cases:
            with self.assertRaises(WorkpaperError):
                schedule_b(a, Q10)
        bad = base()
        del bad["30"]
        with self.assertRaises(WorkpaperError):
            schedule_b(bad, Q10)


if __name__ == "__main__":
    unittest.main()
