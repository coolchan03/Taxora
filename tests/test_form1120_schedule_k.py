"""Form 1120 (2025) Schedule K questions 1-12 and 14-31 (f1120--2025 pages 4-5; i1120--2025
Schedule K questions 12, 14, 22, 28 and 29). Synthetic answers."""
import unittest
from decimal import Decimal as D

from taxora.diagnostics import DiagnosticError
from taxora.form1120_return import ReturnError
from tests.test_form1120_return import build, tiny

NO = {k: False for k in ("3", "4a", "4b", "6", "8", "11", "14", "15a", "16", "17", "18", "19", "20",
                         "22", "23", "24a", "24b", "24c", "27", "28", "29a", "30a", "30b", "30c", "31")}


def answers(**kw):
    a = dict(NO, **{"1": "accrual", "2a": "541211", "2b": "Accounting", "2c": "Bookkeeping",
                    "5a": [], "5b": [], "7": None, "9": "0", "10": 3, "12": "0", "21": None,
                    "25": None, "26": None, "29c": True})
    a.update(kw)
    return a


def with_k(**kw):
    q = tiny()
    q["schedule_k"] = answers(**kw)
    return q


class ScheduleKTests(unittest.TestCase):
    def test_plain_answers_and_attachments(self):
        # Form 5472 has no 2025 revision: a 2025 return with a 5472 count is refused (see test_unsupported_forms_2025).
        base = {"4b": True, "15a": True, "15b": True, "28": True,
                "5b": [{"name": "Synthetic Partners LP", "ein": "00-0000123", "country": "US", "percent": "25"}],
                "9": "150", "12": "0"}
        with self.assertRaises(DiagnosticError):
            build(with_k(**dict(base, **{"7": {"percent": "30", "country": "CA", "forms_5472": 1}})))
        out = build(with_k(**dict(base, **{"7": {"percent": "30", "country": "CA", "forms_5472": 0}})))
        k = out["schedule_k"]
        self.assertEqual(k["answers"]["5b"][0]["percent"], D("25.00"))
        self.assertEqual(k["answers"]["9"], D("150.00"))
        self.assertEqual(k["attachments"],
                         ["Schedule G (Form 1120) Part II", "Schedule O (Form 1120)"])

    def test_question_12_ties_to_nol_carryovers(self):
        # 80% of line 28 20,000 = 16,000 limit; the whole 8,000 is used; tax 21% x 12,000 = 2,520.
        q = with_k(**{"12": "9000"})
        q["page1"].update(pre2018_nol_carryover="0", post2017_nol_carryover="8000",
                          nol_deduction="8000", payments="2520")
        with self.assertRaisesRegex(ReturnError, "must equal the NOL carryovers"):
            build(q)
        q["schedule_k"]["12"] = "8000"
        out = build(q)
        self.assertEqual(out["schedule_k"]["answers"]["12"], D("8000.00"))
        q["page1"].pop("pre2018_nol_carryover"); q["page1"].pop("post2017_nol_carryover")
        q["schedule_k"]["12"] = "7999.99"
        with self.assertRaisesRegex(ReturnError, "less than the line 29a"):
            build(q)

    def test_schedule_utp_needs_ten_million_of_assets(self):
        with self.assertRaisesRegex(ReturnError, "\\$10 million"):
            build(with_k(**{"14": True}))

    def test_question_29_form_4626_paths(self):
        q = with_k(**{"29a": True, "29b": True})
        del q["schedule_k"]["29c"]
        self.assertIn("Form 4626", build(q)["schedule_k"]["attachments"])
        q = with_k(**{"29a": True, "29b": True})
        with self.assertRaisesRegex(ReturnError, "skip question 29c"):
            build(q)
        out = build(with_k(**{"29c": False}))
        self.assertIn("Form 4626", out["schedule_k"]["attachments"])
        q = with_k()
        q["page1"]["schedule_j_inputs"] = {"camt": "100"}
        q["page1"]["payments"] = "4300"
        with self.assertRaisesRegex(ReturnError, "needs Form 4626"):
            build(q)

    def test_cross_ties(self):
        q = with_k(**{"3": True, "3_parent": {"name": "Synthetic Parent Inc.", "ein": "00-0000777"}})
        with self.assertRaisesRegex(ReturnError, "question 28 Yes"):
            build(q)
        q = with_k()
        q["page1"]["schedule_j_inputs"] = {"tax_lines": {"1f": "100"}}
        q["page1"]["payments"] = "4300"
        with self.assertRaisesRegex(ReturnError, "question 22 Yes"):
            build(q)
        for bad, msg in (({"2a": "54121"}, "six-digit"), ({"15b": True}, "Skip question 15b"),
                         ({"26": {"vote": "50", "value": "40"}}, "greater than 50"),
                         ({"10": 101}, "1 to 100"), ({"7": {"percent": "20", "country": "CA",
                                                           "forms_5472": 0}}, "from 25"),
                         ({"5a": [{"name": "X", "ein": "1", "country": "US", "percent": "60"}]}, "EIN")):
            with self.subTest(bad=bad), self.assertRaisesRegex(ReturnError, msg):
                build(with_k(**bad))
        q = with_k()
        del q["schedule_k"]["27"]
        with self.assertRaisesRegex(ReturnError, "missing 27"):
            build(q)


if __name__ == "__main__":
    unittest.main()
