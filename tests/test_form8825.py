"""Form 8825 (Rev. December 2025) rental real estate (synthetic)."""
import copy
import unittest

from taxora.form8825 import calculate, render_text
from taxora.individual_payroll import WorkpaperError, digest

EXP = ("3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17")


def prop(pid, act="ACT1", rent="12000.00", **exp):
    amounts = {"2a": rent, "2b": "0", **{k: "0" for k in EXP}}
    amounts.update(exp)
    return {"property_id": pid, "activity_id": act, "address": f"{pid} Example St, Anytown 00000",
            "type_code": 2, "type_description": None, "other_information_code": None,
            "fair_rental_days": 365, "personal_use_days": 0, "amounts": amounts, "schedule_a": None}


def q(props, gains=(), k1s=(), m3=False):
    return {"tax_year": 2025, "filer": "partnership", "schedule_m3_required": m3, "properties": list(props),
            "form_4797_gains": list(gains), "pass_through_items": list(k1s), "source_id": "src-8825",
            "reviewed": True}


def run(x):
    return calculate(x, digest(x))


class Form8825(unittest.TestCase):
    def test_lines_and_totals(self):
        x = q([prop("P1", **{"10": "2000.00", "14": "3500.00", "17": "500.00"}),
               prop("P2", act="ACT2", rent="6000.00", **{"8": "7000.00"})],
              gains=[{"activity_id": "ACT1", "amount": "-250.00"}],
              k1s=[{"name": "Upper LP", "ein": "00-0000001", "activity_id": "ACT3", "amount": "1000.00"}])
        m = run(x)
        p1, p2 = m["properties"]
        self.assertEqual((p1["lines"]["2c"], p1["lines"]["18"], p1["lines"]["19"]), ("12000.00", "6000.00", "6000.00"))
        self.assertEqual(p2["lines"]["19"], "-1000.00")
        self.assertEqual(m["summary"], {"20a": "18000.00", "20b": "13000.00", "21": "-250.00", "22a": "1000.00",
                                        "23": "5750.00"})
        self.assertEqual(m["schedule_k_line_2"], "5750.00")
        self.assertEqual(m["activity_statement"], [{"activity_id": "ACT1", "net_income_loss": "5750.00"},
                                                   {"activity_id": "ACT2", "net_income_loss": "-1000.00"},
                                                   {"activity_id": "ACT3", "net_income_loss": "1000.00"}])
        self.assertTrue(any("Form 8990" in r for r in m["review"]))
        text = render_text(m)
        self.assertIn("23  Net rental real estate income (loss). Combine lines 20a through 22a  5750.00", text)
        self.assertIn("22b  Upper LP | 00-0000001", text)

    def test_pages_of_four_and_personal_use_flag(self):
        props = [prop(f"P{i}") for i in range(1, 7)]
        props[0]["type_code"] = 3
        props[0]["fair_rental_days"], props[0]["personal_use_days"] = 155, 16
        props[1]["type_code"] = 3
        props[1]["fair_rental_days"], props[1]["personal_use_days"] = 155, 15
        m = run(q(props))
        self.assertEqual(m["pages"], [["P1", "P2", "P3", "P4"], ["P5", "P6"]])
        flagged = [r for r in m["review"] if "section 280A" in r]
        self.assertEqual(len(flagged), 1)
        self.assertIn("P1", flagged[0])
        self.assertEqual(m["activity_statement"], [])

    def test_schedule_m3_filer_uses_schedule_a_and_column_c(self):
        p = prop("P1", **{"17": "300.00"})
        p["other_information_code"] = "C"
        p["schedule_a"] = [{"description": "Pest control", "amount": "100.00"},
                           {"description": "HOA dues", "amount": "200.00"}]
        self.assertEqual(run(q([p], m3=True))["properties"][0]["schedule_a"][1]["amount"], "200.00")
        bad = copy.deepcopy(p)
        bad["schedule_a"][1]["amount"] = "150.00"
        with self.assertRaises(WorkpaperError):
            run(q([bad], m3=True))
        blank = copy.deepcopy(p)
        blank["other_information_code"] = None   # column (c) only where a code applies (i8825, column (c))
        self.assertTrue(any("line 1(c) is blank" in r for r in run(q([blank], m3=True))["review"]))
        with self.assertRaises(WorkpaperError):  # Schedule A only with an M-3 requirement
            run(q([p], m3=False))

    def test_refusals(self):
        cases = []
        p = prop("P1", **{"15": "1.00"}); cases.append(q([p]))
        p = prop("P1"); p["other_information_code"] = "E"; cases.append(q([p]))
        p = prop("P1"); p["type_code"] = 8; cases.append(q([p]))  # Other needs a description
        p = prop("P1"); p["fair_rental_days"], p["personal_use_days"] = 300, 100; cases.append(q([p]))
        cases.append(q([prop("P1"), prop("P1")]))
        cases.append(q([prop("P1")], gains=[{"activity_id": "NOPE", "amount": "5.00"}]))
        cases.append(q([prop("P1")], k1s=[{"name": "X", "ein": "1", "activity_id": "A", "amount": "1.00"}]))
        cases.append(q([]))
        p = prop("P1"); p["type_code"] = True; cases.append(q([p]))
        for x in cases:
            with self.assertRaises(WorkpaperError):
                run(x)
        x = q([prop("P1")])
        with self.assertRaises(WorkpaperError):
            calculate(x, "0" * 64)


if __name__ == "__main__":
    unittest.main()
