"""Schedule B-2 (Form 1065) election out (synthetic)."""
import unittest

from taxora.form1065_schedule_b import schedule_b
from taxora.form1065_schedule_b2 import eligibility, render_text, schedule_b2
from taxora.form1065_schedule_b10 import question_10
from taxora.individual_payroll import WorkpaperError
from tests.test_form1065_schedule_b import base

Q10 = question_10(section_754_election=False, effective_date=None)


def tin(n, ein=False):
    return f"00-{n:07d}" if ein else f"000-00-{n:04d}"


def people(n, start=1, code="I"):
    return [{"name": f"Partner {i}", "tin": tin(i), "type": code} for i in range(start, start + n)]


def holders(n, start=1000):
    return [{"name": f"Holder {i}", "tin": tin(i), "code": "I"} for i in range(start, start + n)]


def sb(total):
    a = base()
    a.update({"33": True, "33_schedule_b2_total": total})
    return schedule_b(a, Q10)


class ScheduleB2(unittest.TestCase):
    def test_regulation_example_4_is_101_statements(self):
        partners = people(50) + [{"name": "S Corp", "tin": tin(9, True), "type": "S"}]
        m = eligibility(partners=partners, s_corporation_shareholders={tin(9, True): holders(50)})
        self.assertEqual(m["part_iii"], {"1": 51, "2": 50, "3": 101})
        self.assertFalse(m["eligible"])
        m = eligibility(partners=partners, s_corporation_shareholders={tin(9, True): holders(49)})
        self.assertTrue(m["eligible"])
        self.assertEqual(len(m["part_i"]), 15)
        self.assertEqual(len(m["part_iv"]), 36)
        self.assertEqual(len(m["part_ii"][0]["shareholders"]), 12)
        self.assertEqual(len(m["part_v"][0]["shareholders"]), 37)

    def test_ineligible_partners(self):
        for kind in ("partnership", "trust", "disregarded_entity", "nominee", "qsub", "estate_other",
                     "foreign_other"):
            m = eligibility(partners=people(2) + [{"name": "X", "tin": tin(7, True), "type": kind}],
                            s_corporation_shareholders={})
            self.assertFalse(m["eligible"], kind)
        # An S corporation partner with a trust shareholder is still eligible.
        m = eligibility(partners=[{"name": "S Corp", "tin": tin(9, True), "type": "S"}] + people(1),
                        s_corporation_shareholders={tin(9, True): [{"name": "T", "tin": tin(8, True), "code": "T"}]})
        self.assertTrue(m["eligible"])

    def test_schedule_b_tie_and_notice_date(self):
        partners = people(2) + [{"name": "S Corp", "tin": tin(9, True), "type": "S"}]
        sh = {tin(9, True): holders(3)}
        with self.assertRaises(WorkpaperError):
            schedule_b2(schedule_b=sb(5), partners=partners, s_corporation_shareholders=sh,
                        return_filed_on="2026-03-16")
        m = schedule_b2(schedule_b=sb(6), partners=partners, s_corporation_shareholders=sh,
                        return_filed_on="2026-03-16")
        self.assertEqual(m["notify_partners_by"], "2026-04-15")
        self.assertIn("  3  6", render_text(m))
        with self.assertRaises(WorkpaperError):
            schedule_b2(schedule_b=sb(3), partners=people(2) + [{"name": "P", "tin": tin(5, True),
                                                                 "type": "partnership"}],
                        s_corporation_shareholders={}, return_filed_on="2026-03-16")
        with self.assertRaises(WorkpaperError):  # shareholder list missing for the S partner
            eligibility(partners=partners, s_corporation_shareholders={})
        with self.assertRaises(WorkpaperError):  # no TIN
            eligibility(partners=[{"name": "A", "tin": None, "type": "I"}], s_corporation_shareholders={})


if __name__ == "__main__":
    unittest.main()
