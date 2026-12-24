"""Form 990 (2025) whole-return assembly (taxora/form990_return.py). Synthetic values, hand-checked.
Source: f990--2025.pdf Parts I, IV-XII; i990so (Schedule O)."""
import unittest
from decimal import Decimal as D

from taxora.form990_part4 import ANSWER_LINES
from taxora.form990_part5_part6 import PART5_ALWAYS, PART6_ALWAYS
from taxora.form990_return import build_form990
from tests.test_form990 import BEGIN, END, EXPENSES, REVENUE

CORE = dict(revenue=REVENUE, expenses=EXPENSES, beginning=BEGIN, end=END, net_assets_style="fasb",
            all_columns=True, part11_entries={"5": "500", "9": "4000"}, ubti_990t="2100")
SCHEDULE_O = [("Part VI line 8a", "Minutes are kept by the secretary after each meeting."),
              ("Part VI line 8b", "Committee minutes are kept by each committee chair."),
              ("Part VI line 11b", "The board reviewed the return before it was filed."),
              ("Part VI line 19", "Documents are available on request at the office.")]


def build(**kw):
    args = dict(
        core=CORE, part4_answers={**{k: False for k in ANSWER_LINES}, "1": True},
        part9_line3_foreign_orgs="0", part9_line3_foreign_individuals="0",
        part5_inputs={"answers": {**{k: False for k in PART5_ALWAYS}, "2b": True}, "line1a": 0, "line1b": 0,
                      "line2a": 2, "unrelated_gross_income": "0"},
        part6_inputs={"answers": {k: False for k in PART6_ALWAYS}, "line1a": 9, "line1b": 5,
                      "line17_states": ["TX"], "line18_methods": ["own_website"],
                      "line20_contact": {"name": "Pat", "address": "1 Main St",
                                         "telephone": "555-0100"}},
        part7_section_a={"persons": [{"name": "A", "d": "50000.00", "e": "0", "f": "0",
                                      "individual_trustee": True}],
                         "continuation_total": {"d": "0", "e": "0", "f": "0"},
                         "line2_count": 0, "line5": False},
        part7_section_b={"contractors": [], "line2_count": 0},
        part12_inputs=dict(line1="Accrual", method_changed=False, line2a=False, basis2a=None,
                           line2b=True, basis2b="Separate basis", line2c=True,
                           oversight_changed=False, line3a=False, line3b=None),
        volunteers=12, schedule_o_entries=SCHEDULE_O, reviewed=True)
    args.update(kw)
    return build_form990(**args)


class Form990ReturnTests(unittest.TestCase):
    def test_parts_feed_part1_and_part4(self):
        r = build()
        p1 = r["part1"]
        # Lines 3/4 from Part VI (9 and 5 voting members), 5 from Part V line 2a, 6 volunteers;
        # line 12 80,700 and 7b 2,100 from the core case in tests/test_form990.py.
        self.assertEqual((p1["3"], p1["4"], p1["5"], p1["6"], p1["12"], p1["7b"]),
                         (9, 5, 2, 12, D("80700.00"), D("2100.00")))
        # Part IV: 501(c)(3) -> A; Part X line 10a 50,000 -> D Part VI; Part IX line 1 10,000 is
        # over 5,000 -> I Parts I and II; Schedule O always.
        sched = {(s["schedule"], s["parts"]) for s in r["required_schedules"]}
        self.assertEqual(sched, {("A", ""), ("D", "Part VI"), ("I", "Parts I and II"),
                                 ("O", "all Form 990 filers")})

    def test_ties_refused(self):
        with self.assertRaisesRegex(ValueError, "line 3"):
            build(part9_line3_foreign_orgs="1.00")
        with self.assertRaisesRegex(ValueError, "line 23"):
            build(part4_answers={**{k: False for k in ANSWER_LINES}, "1": True, "23": True})
        with self.assertRaises(ValueError):  # Part VI line 19 explanation left out
            build(schedule_o_entries=SCHEDULE_O[:3])
        with self.assertRaises(ValueError):
            build(volunteers=-1)
        with self.assertRaises(ValueError):
            build(reviewed=False)


if __name__ == "__main__":
    unittest.main()
