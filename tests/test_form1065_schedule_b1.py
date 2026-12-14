"""Schedule B-1 (Form 1065) owners of 50% or more (synthetic)."""
import unittest

from taxora.form1065_schedule_b import schedule_b
from taxora.form1065_schedule_b1 import render_text, schedule_b1
from taxora.form1065_schedule_b10 import question_10
from taxora.individual_payroll import WorkpaperError
from tests.test_form1065_schedule_b import base

Q10 = question_10(section_754_election=False, effective_date=None)


def sb(**yes):
    a = base()
    a.update(yes)
    return schedule_b(a, Q10)


def entity(name="Upper Corp", pct="50", kind="corporation", ein="00-0000001"):
    return {"name": name, "ein": ein, "entity_type": kind, "country_of_organization": "United States",
            "max_percent": pct}


def person(name="Pat Example", pct="60", kind="individual"):
    return {"name": name, "owner_type": kind, "identifying_number": None,
            "country_of_citizenship": "United States", "max_percent": pct}


class ScheduleB1(unittest.TestCase):
    def test_example_1_direct_and_indirect_owners(self):
        # Instructions Example 1: A owns 50% of C directly and indirectly; B owns 70% of C.
        model = schedule_b1(schedule_b=sb(**{"2a": True}),
                            entities=[entity("Corporation A", "50"),
                                      entity("Partnership B", "70", "partnership", "00-0000002")],
                            individuals_or_estates=[])
        self.assertEqual([r["max_percent"] for r in model["part_i"]], ["50", "70"])
        text = render_text(model)
        self.assertIn("(v) Maximum Percentage Owned in Profit, Loss, or Capital", text)
        self.assertIn("Partnership B | 00-0000002 | partnership | United States | 70%", text)
        self.assertIn("Part II  Individuals or Estates Owning 50% or More", text)

    def test_parts_follow_questions_2a_and_2b(self):
        with self.assertRaises(WorkpaperError):
            schedule_b1(schedule_b=sb(**{"2b": True}), entities=[entity()], individuals_or_estates=[person()])
        with self.assertRaises(WorkpaperError):
            schedule_b1(schedule_b=sb(**{"2a": True, "2b": True}), entities=[entity()], individuals_or_estates=[])
        with self.assertRaises(WorkpaperError):
            schedule_b1(schedule_b=sb(), entities=[], individuals_or_estates=[])
        model = schedule_b1(schedule_b=sb(**{"2b": True}), entities=[],
                            individuals_or_estates=[person(), person("Estate of Lee Example", "50", "estate")])
        self.assertEqual(len(model["part_ii"]), 2)

    def test_refusals(self):
        bad = [
            dict(entities=[entity(pct="49.99")], individuals_or_estates=[]),
            dict(entities=[entity(kind="disregarded entity")], individuals_or_estates=[]),
            dict(entities=[entity(kind="llc")], individuals_or_estates=[]),
            dict(entities=[entity(ein="123456789")], individuals_or_estates=[]),
            dict(entities=[entity(pct="100.5")], individuals_or_estates=[]),
            dict(entities=[entity(), entity()], individuals_or_estates=[]),
        ]
        for kw in bad:
            with self.assertRaises(WorkpaperError):
                schedule_b1(schedule_b=sb(**{"2a": True}), **kw)
        with self.assertRaises(WorkpaperError):
            schedule_b1(schedule_b=sb(**{"2b": True}), entities=[],
                        individuals_or_estates=[person(kind="trust")])


if __name__ == "__main__":
    unittest.main()
