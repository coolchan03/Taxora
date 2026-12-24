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


# Part IX column (B) line 25 is 45,000 in the core case; line 1 column (B) grants 10,000.
PART3 = {"mission": "Teaching music to children.", "line2": False, "line3": False,
         "programs": [{"expenses": "30000", "grants": "10000", "revenue": "20000"},
                      {"expenses": "15000", "grants": "0", "revenue": "1500"}],
         "other": {"expenses": "0", "grants": "0", "revenue": "0"}}


def build(**kw):
    args = dict(
        core=CORE, part3_inputs=PART3, part4_answers={**{k: False for k in ANSWER_LINES}, "1": True, "21": True},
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

    def test_part3_ties_to_part9(self):
        r = build()
        self.assertEqual((r["part3"]["4e"], r["part3"]["grants"]), (D("45000.00"), D("10000.00")))
        short = {**PART3, "programs": [{"expenses": "30000", "grants": "0", "revenue": "0"}]}
        with self.assertRaisesRegex(ValueError, "4e"):
            build(part3_inputs=short)
        new = {**PART3, "line2": True}
        with self.assertRaises(ValueError):  # Part III line 2 Yes needs Schedule O
            build(part3_inputs=new)
        r = build(part3_inputs=new, schedule_o_entries=SCHEDULE_O + [
            ("Part III line 2", "A summer music camp was added this year.")])
        self.assertTrue(r["part3"]["2"])
        unordered = {**PART3, "programs": list(reversed(PART3["programs"]))}
        with self.assertRaisesRegex(ValueError, "largest"):
            build(part3_inputs=unordered)

    def test_ties_refused(self):
        with self.assertRaisesRegex(ValueError, "line 3"):
            build(part9_line3_foreign_orgs="1.00")
        with self.assertRaisesRegex(ValueError, "line 23"):
            build(part4_answers={**{k: False for k in ANSWER_LINES}, "1": True, "21": True, "23": True})
        with self.assertRaises(ValueError):  # Part VI line 19 explanation left out
            build(schedule_o_entries=SCHEDULE_O[:3])
        with self.assertRaises(ValueError):
            build(volunteers=-1)
        with self.assertRaises(ValueError):
            build(reviewed=False)


if __name__ == "__main__":
    unittest.main()


class Form990ScheduleWiringTests(unittest.TestCase):
    D6 = {"rows": {"1a": {"a": "10000", "b": "0", "c": "0"}, "1b": {"a": "30000", "b": "0", "c": "8000"},
                   "1c": {"a": "0", "b": "0", "c": "0"}, "1d": {"a": "10000", "b": "0", "c": "3500"},
                   "1e": {"a": "0", "b": "0", "c": "0"}}}

    def test_schedules_take_the_return_figures(self):
        # Part X 10a 50,000, 10b 11,500, 10c 38,500; Part IX line 1(A) 10,000.
        r = build(schedules={"D_part6": self.D6,
                             "I_part2": {"recipients": [{"kind": "exempt_or_government", "cash": "10000",
                                                         "noncash": "0"}]},
                             "D_part11": {"line1": "80700", "lines2": {}, "lines4": {}}})
        self.assertEqual(r["schedules"]["D_part6"]["total_d"], D("38500.00"))
        self.assertEqual(r["schedules"]["I_part2"]["line2"], 1)
        self.assertEqual(r["required_not_figured"], [])
        self.assertEqual(len(build()["required_not_figured"]), 2)
        partial = build(schedules={"D_part11": {"line1": "80700", "lines2": {}, "lines4": {}}})
        self.assertEqual([x["line"] for x in partial["required_not_figured"]], ["11a", "21"])

    def test_ties_are_checked(self):
        bad = {"rows": dict(self.D6["rows"], **{"1e": {"a": "1", "b": "0", "c": "0"}})}
        with self.assertRaises(ValueError):
            build(schedules={"D_part6": bad})
        with self.assertRaises(ValueError):  # Part VIII line 9a is 0 in the core case
            build(schedules={"G_part3": {"columns": {c: {f"line{k}": "100" if k == "1" else "0"
                                                          for k in "12345"} for c in "abc"}}})
        with self.assertRaises(ValueError):  # line 3 above Part VIII line 8a of 6,000
            build(schedules={"G_part2": {"columns": {c: {f"line{k}": ("7000" if k == "1" and c == "a" else "0")
                                                          for k in "12456789"} for c in "abc"}}})
        with self.assertRaises(ValueError):
            build(schedules={"X": {}})


class Form990MoreScheduleTests(unittest.TestCase):
    def test_schedule_l_uses_part_x(self):
        # Part X column (B) lines 5, 6 and 22 are 0 in the core case, so a loan balance can't be reported.
        ok = build(schedules={"L": {"loans": []}})
        self.assertFalse(ok["part4"]["answers"]["26"])
        self.assertEqual(ok["schedules"]["L"]["II_total_balance"], D("0.00"))
        with self.assertRaises(ValueError):
            build(schedules={"L": {"loans": [{"name": "Officer", "original": "5000", "balance": "4000",
                                              "owed_to_organization": True}]}})

    def test_schedule_h_total_expense_leaves_out_bad_debt(self):
        # Part IX line 25 (A) less 1,000 bad debt plus 500 joint venture share; one row's (e) over that total.
        rows = {str(i): {"c": "7420" if i == 1 else "0", "d": "0"} for i in range(1, 10)}
        out = build(schedules={"H_part2": {"rows": rows, "bad_debt_expense": "1000", "joint_venture_expense": "500"}})
        # 74,700 - 1,000 + 500 = 74,200; 7,420 is 10.00% of it.
        self.assertEqual(out["schedules"]["H_part2"][0]["1"]["f"], D("10.00"))
        with self.assertRaises(ValueError):
            build(schedules={"H_part2": {"rows": rows}})

    def test_schedule_r_part6_uses_assets_and_revenue(self):
        from tests.test_form990_schedule_r import ID
        # Total assets 71,500 are less than revenue 80,700, so the 5% test uses revenue: a 9,000 share is listed.
        y = dict(ID, capital_account="5000", share_revenue="9000", investment_revenue="0",
                 held_for_investment=False, predominant_income="unrelated", all_partners_501c3=False,
                 share_income="9000", disproportionate=False, code_v="5", general_partner=False,
                 profits_percent="10", capital_percent="10")
        out = build(schedules={"R_part6": {"partnerships": [y]}})
        self.assertEqual(len(out["schedules"]["R_part6"]["rows"]), 1)


class Form990ScheduleFTests(unittest.TestCase):
    def test_schedule_f_totals_tie_to_part9_line3(self):
        from tests.test_form990_schedule_f import PART5, org
        # Part IX line 3 is 0 in the core case, so no foreign grant can be listed.
        ok = build(schedules={"F_part2": {"organizations": [], "part5": PART5}})
        self.assertEqual(ok["schedules"]["F_part2"]["2"], 0)
        with self.assertRaises(ValueError):
            build(schedules={"F_part2": {"organizations": [org("6000")], "part5": PART5}})


class Form990ScheduleJTests(unittest.TestCase):
    def test_schedule_j_takes_part7_amounts(self):
        from tests.test_form990_schedule_j import row
        # Part VII lists A with column (D) 50,000 and column (E) 0.
        out = build(schedules={"J_part2": {"persons": [{"name": "A", "i": row("45000", "5000"), "ii": row()}]}})
        self.assertEqual(out["schedules"]["J_part2"]["totals"]["B"], D("50000.00"))
        for bad in ({"name": "A", "i": row("40000"), "ii": row()}, {"name": "B", "i": row("50000"), "ii": row()},
                    {"name": "A", "i": row("50000"), "ii": row(), "part7_d": "50000"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build(schedules={"J_part2": {"persons": [bad]}})
