"""Form 990-EZ (2025) Parts IV-VI (taxora/form990ez_parts4_6.py). Synthetic values, hand-checked.
Source: f990ez--2025.pdf pages 2-4; i990ez--2025.pdf Lines 50 and 51 (columns (c), (d) and (e) combined)."""
import unittest
from decimal import Decimal as D

from taxora.form990ez_return import form990ez
from tests.test_form990ez_return import BEGIN, END, PART1

NO5 = {k: False for k in ("33", "34", "35a", "35c", "36", "37b", "38a", "40b", "40e", "42b", "42c", "44a", "44b",
                          "44c", "45a", "45b", "46")}
NO6 = {"47": False, "48": False, "49a": False, "52": True}


def run(part5=None, part6=None, section="3", **kw):
    other = {"part4": [{"name": "Pat, President", "c": "0"}],
             "part5": {"answers": {**NO5, **(part5 or {})}, "section": section, **kw}}
    if section in ("3", "4947(a)(1)"):
        other["part6"] = {"answers": {**NO6, **(part6 or {})}}
    return form990ez(part1_inputs=PART1, beginning=BEGIN, end=END, other_information=other)


class Parts4To6Tests(unittest.TestCase):
    def test_required_schedules(self):
        r = run({"36": True, "46": True}, {"48": True})["other"]
        self.assertEqual(r["required"], ["Schedule N", "Schedule C Part I", "Schedule E", "Schedule A"])

    def test_line50_uses_total_compensation(self):
        # i990ez example: 82,000 + 15,000 = 97,000 isn't over $100,000.
        base = dict(answers=NO6)
        from taxora.form990ez_parts4_6 import part6
        with self.assertRaises(ValueError):
            part6(**base, employees=[{"name": "Sam", "c": "82000", "d": "15000"}])
        out = part6(**base, employees=[{"name": "Sam", "c": "82000", "d": "15000", "e": "3001"}])
        self.assertEqual(out["50"][0]["c"], D("82000.00"))

    def test_refusals(self):
        with self.assertRaises(ValueError):  # Schedule O explanation for line 33
            run({"33": True})
        self.assertEqual(run({"33": True}, schedule_o=["33"])["other"]["part5"]["schedule_o_lines"], ["33"])
        with self.assertRaises(ValueError):  # hospital: file Form 990
            run({"44b": True})
        with self.assertRaises(ValueError):  # line 39 is for 501(c)(7) only
            run(amounts={"39a": "100"})
        with self.assertRaises(ValueError):  # line 39 above line 9 (109,000)
            run(section="7", amounts={"39b": "109001"})
        with self.assertRaises(ValueError):  # 38b must equal Schedule L Part II
            run({"38a": True}, amounts={"38b": "500"}, schedule_l_part2_total="400")
        with self.assertRaises(ValueError):  # a 501(c)(3) must attach Schedule A
            run(part6={"52": False})


class Parts4To6AuditTests(unittest.TestCase):
    def test_4947_trust_completes_part6_and_35c_limits(self):
        r = run(section="4947(a)(1)", amounts={"40a_4911": "100"})["other"]
        self.assertIn("Schedule A", r["required"])
        with self.assertRaises(ValueError):
            run({"35c": True})
        self.assertIn("Schedule C Part III", run({"35c": True}, section="6")["other"]["required"])

    def test_negative_line9(self):
        from taxora.form990ez_parts4_6 import part5
        self.assertEqual(part5(answers=NO5, line9="-50", section="4")["required"], [])
