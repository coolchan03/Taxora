"""Form 8825 (Rev. November 2018) for tax year 2024 (synthetic, hand-checked).

Source: f8825--2018.pdf (Rev. 11-2018), pages 1-3: lines 2-17 per property, eight properties to a form,
line 16 = lines 3-15, 17 = 2 - 16, 18a/18b = totals of lines 2 and 16, 21 = 18a - 18b + 19 + 20a.
"""
import unittest

from taxora.form8825 import calculate, render_text
from taxora.individual_payroll import WorkpaperError, digest

EXP = [str(n) for n in range(3, 16)]


def prop(pid, act="ACT1", rent="12000.00", other=(), **exp):
    amounts = {"2": rent, **{k: "0" for k in EXP}}
    amounts.update({k.lstrip("l"): v for k, v in exp.items()})
    return {"property_id": pid, "activity_id": act, "address": f"{pid} Main St, Springfield, IL 62701",
            "type_code": 2, "type_description": None, "fair_rental_days": 365, "personal_use_days": 0,
            "amounts": amounts, "other_list": [{"description": d, "amount": a} for d, a in other]}


def q(props, gains=(), k1s=()):
    return {"tax_year": 2024, "filer": "partnership", "properties": list(props),
            "form_4797_gains": list(gains), "pass_through_items": list(k1s), "source_id": "f8825-2024",
            "reviewed": True}


def run(x):
    return calculate(x, digest(x))


class Form8825Rev2018(unittest.TestCase):
    def test_lines_and_totals(self):
        # A: 12,000 - (insurance 800 + interest 2,000 + taxes 1,500 + depreciation 3,000 + other 200) = 4,500.
        # B: 6,000 - repairs 7,000 = -1,000. 18a 18,000; 18b 14,500; 19 = 2,500; 20a = -300; 21 = 5,700.
        x = q([prop("A", l7="800.00", l9="2000.00", l11="1500.00", l14="3000.00", l15="200.00",
                    other=[("Pest control", "200.00")]),
               prop("B", "ACT2", rent="6000.00", l10="7000.00")],
              gains=[{"activity_id": "ACT1", "amount": "2500.00"}],
              k1s=[{"name": "Lower Tier LP", "ein": "12-3456789", "activity_id": "ACT3", "amount": "-300.00"}])
        m = run(x)
        a = {p["property_id"]: p["lines"] for p in m["properties"]}
        self.assertEqual((a["A"]["16"], a["A"]["17"]), ("7500.00", "4500.00"))
        self.assertEqual(a["B"]["17"], "-1000.00")
        self.assertEqual(m["summary"], {"18a": "18000.00", "18b": "14500.00", "19": "2500.00", "20a": "-300.00",
                                        "21": "5700.00"})
        self.assertEqual(m["totals"]["net"], "5700.00")
        self.assertEqual(len(m["activity_statement"]), 3)
        text = render_text(m)
        self.assertIn("Form 8825 (Rev. November 2018)", text)
        self.assertIn("21  Net rental real estate income (loss). Combine lines 18a through 20a  5700.00", text)
        self.assertTrue(any("line 9 interest" in r for r in m["review"]))

    def test_eight_properties_to_a_form(self):
        m = run(q([prop(f"P{i}") for i in range(9)]))
        self.assertEqual([len(f) for f in m["pages"]], [8, 1])

    def test_refusals(self):
        for bad in (q([prop("A", l15="10.00")]),                                   # line 15 not listed
                    q([prop("A", other=[("x", "5.00")])]),                         # list without line 15
                    q([dict(prop("A"), type_code=9)]),
                    q([prop("A"), prop("A")]),
                    q([prop("A")], gains=[{"activity_id": "NOPE", "amount": "1"}])):
            with self.assertRaises(WorkpaperError):
                run(bad)
        x = q([prop("A")])
        x["schedule_m3_required"] = False                                           # a 2025-only key
        with self.assertRaises(WorkpaperError):
            run(x)


if __name__ == "__main__":
    unittest.main()
