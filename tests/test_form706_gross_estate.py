"""Form 706 gross estate Schedules A-I (taxora/form706_gross_estate.py). Hand-checked values.
Source: f706sa..f706si--2025.pdf and f706--2025.pdf Part V."""
import unittest
from decimal import Decimal as D

from taxora.form706_gross_estate import schedules
from taxora.form706_part5_part6 import part5

EMPTY = {"dod": []}


def base(alt=False, **kw):
    items = {s: ({"dod": [], "alt": []} if alt else dict(EMPTY)) for s in "ABCDEFGHI"}
    items.update(kw)
    return items


W0 = {s: {"dod": "0", "alt": "0"} for s in "ABCDEFGHI"}


def run(items, **kw):
    kw.setdefault("schedule_w", W0)
    kw.setdefault("joint_spouse", [])
    return schedules(elected=False, reviewed=True, items=items, **kw)


class GrossEstateTests(unittest.TestCase):
    def test_hand_case_date_of_death(self):
        # A: 400,000 + 150,000 = 550,000. B: 200,000. C: 30,000. D: 100,000. F: 5,000.
        # E Part I: spouse joint 300,000 x 50% = 150,000; Part II: 80,000 -> item 5 = 230,000.
        # G: 60,000 + gift tax 10,000 = 70,000. H: 0. I: 20,000.
        items = base(A={"dod": ["400000.00", "150000.00"]}, B={"dod": ["200000.00"]},
                     C={"dod": ["30000.00"]}, D={"dod": ["100000.00"]},
                     E={"dod": ["80000.00"]}, F={"dod": ["5000.00"]},
                     G={"dod": ["60000.00"]}, I={"dod": ["20000.00"]})
        r = run(items, joint_spouse=["300000.00"], gift_tax_3yr="10000.00")
        p = r["part5_items_1_to_9"]
        self.assertEqual(p[1]["date_of_death"], D("550000.00"))
        self.assertEqual(p[5]["date_of_death"], D("230000.00"))
        self.assertEqual(p[7]["date_of_death"], D("70000.00"))
        # 550,000 + 200,000 + 30,000 + 100,000 + 230,000 + 5,000 + 70,000 + 0 + 20,000
        self.assertEqual(r["date_of_death_total"], D("1205000.00"))
        self.assertIsNone(r["alternate_total"])

    def test_feeds_part_v_item_11_and_13(self):
        r = run(base(A={"dod": ["1000000.00"]}))
        inputs = {str(i): str(r["part5_items_1_to_9"][i]["date_of_death"]) for i in range(1, 10)}
        inputs.update({"10": "0", "12": "0", "14": "0", "15": "0", "16": "0", "18": "0",
                       "19": "0", "20": "0", "21": "0", "22": "0", "23": "0"})
        self.assertEqual(part5(inputs)["13"], D("1000000.00"))

    def test_schedule_w_and_alternate_valuation(self):
        items = base(alt=True, A={"dod": ["500000.00"], "alt": ["450000.00"]},
                     B={"dod": ["100000.00"], "alt": ["90000.00"]})
        w = {**W0, "A": {"dod": "10000.00", "alt": "9000.00"}}
        r = schedules(elected=True, reviewed=True, items=items, schedule_w=w, joint_spouse=[],
                      joint_spouse_alt=[],
                      )
        p = r["part5_items_1_to_9"]
        self.assertEqual(p[1], {"date_of_death": D("510000.00"), "alternate": D("459000.00")})
        self.assertEqual(r["alternate_total"], D("549000.00"))

    def test_spouse_half_rounds_to_the_cent(self):
        # 100,000.01 x 50% = 50,000.005 -> 50,000.01 (half-up, whole cents)
        r = run(base(), joint_spouse=["100000.01"])
        self.assertEqual(r["part5_items_1_to_9"][5]["date_of_death"], D("50000.01"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "alternate values given"):
            schedules(elected=False, reviewed=True, schedule_w=W0, joint_spouse=[],
                      items=base(A={"dod": ["1.00"], "alt": ["1.00"]}))
        with self.assertRaisesRegex(ValueError, "enter alternate"):
            schedules(elected=True, reviewed=True, schedule_w=W0, joint_spouse=[],
                      joint_spouse_alt=[], items=base(alt=True, A={"dod": ["1.00"]}))
        with self.assertRaisesRegex(ValueError, "must match"):
            schedules(elected=True, reviewed=True, schedule_w=W0, joint_spouse=[],
                      joint_spouse_alt=[], items=base(alt=True, A={"dod": ["1.00", "2.00"], "alt": ["1.00"]}))
        with self.assertRaisesRegex(ValueError, "missing Schedule"):
            run({s: dict(EMPTY) for s in "ABCDEFGH"})
        with self.assertRaisesRegex(ValueError, "Schedule W total"):
            run(base(), schedule_w={})
        with self.assertRaisesRegex(ValueError, "Part I"):
            schedules(elected=False, reviewed=True, schedule_w=W0, items=base())
        with self.assertRaises(ValueError):
            run(base(A={"dod": ["-1.00"]}))
        with self.assertRaises(ValueError):
            schedules(elected=False, reviewed=False, schedule_w=W0, items=base(), joint_spouse=[])
        with self.assertRaisesRegex(ValueError, "explicitly"):
            schedules(elected=None, reviewed=True, schedule_w=W0, items=base(), joint_spouse=[])


if __name__ == "__main__":
    unittest.main()
