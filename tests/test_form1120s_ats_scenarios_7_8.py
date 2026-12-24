"""IRS 2025 Form 1120-S MeF ATS scenarios 7 and 8 as checks (IRS test data, not client data).

Scenario 7 (Tree Fixr Upper, Inc., ty25-f1120s-ats-scenario07-08012025.pdf) and scenario 8 (Mercury Solar,
Inc, ty25-f1120s-ats-scenario08-08012025.pdf), irs.gov/pub/irs-efile, read 2026-12-24.

Scenario 7, Schedule M-3: the scenario prints column (d) blank on Part II lines 6, 11 and 15, where
column (a) has an amount and (b) and (c) are blank; its line 23 column (d) (-1,855,440,960) equals
column (a) plus column (c), so those lines carry column (a) into column (d) here, as the row rule
(a) + (b) + (c) = (d) requires. Line 26 column (d), -13,331,497, equals the scenario's Schedule K line 18
(line 1 -17,490,947 + line 4 2,500,000 + line 5a 2,480,000 - line 12a 500,000 - line 12c 340 - line 12e
320,210).

Scenario 8, Form 8825: one type 4 (commercial) property with gross rents 7,200,000 and expenses of
3,665,000 gives line 23 3,535,000, the scenario's Schedule K line 2. The scenario prints the older layout
with line 15 "Other (list)" (amortization 90,000, bank charges 50,000, licenses and permits 50,000);
on the 2025 form those are line 17 other deductions, since the corporation files no Schedule M-3.
"""
import unittest

from taxora.form1120s_m3 import PART2_INPUT, PART3_INPUT, reconcile

Z = {"a": "0", "b": "0", "c": "0", "d": "0"}


def _row(a="0", b="0", c="0", d="0"):
    return {"a": a, "b": b, "c": c, "d": d}


class Scenario7ScheduleM3(unittest.TestCase):
    def test_parts_i_to_iii(self):
        p1 = {k: "0" for k in ("4a", "5a", "5b", "6a", "6b", "7a", "7b", "7c", "8", "9", "10")}
        p1.update({"4a": "-14802957", "5b": "200"})
        p2 = {k: dict(Z) for k in PART2_INPUT}
        p2["6"] = _row(a="2480000", d="2480000")
        p2["7"] = _row(a="-320010", c="-200", d="-320210")
        p2["11"] = _row(a="2500000", d="2500000")
        p2["15"] = _row(a="-1860100750", d="-1860100750")
        p2["25"] = _row(a="1846527303", d="1846527303")
        p3 = {k: dict(Z) for k in PART3_INPUT}
        p3["9"] = _row(a="336410", c="-336410")
        p3["11"] = _row(a="1300000", d="1300000")
        p3["13"] = _row(a="2590000", b="-1960100", d="629900")
        p3["15"] = _row(a="500000", d="500000")
        p3["24"] = _row(a="26234", d="26234")
        p3["26"] = _row(a="120440", d="120440")
        p3["27"] = _row(a="619916", c="-155000", d="464916")
        p3["31"] = _row(a="396300", b="980050", d="1376350")
        r = reconcile(part1_lines=p1, part2_rows=p2, part3_rows=p3, schedule_k_line18="-13331497")
        self.assertEqual(str(r["part1"]["11"]), "-14802757.00")
        self.assertEqual({c: str(v) for c, v in r["part2"]["23"].items()},
                         {"a": "-1855440760.00", "b": "0.00", "c": "-200.00", "d": "-1855440960.00"})
        self.assertEqual({c: str(v) for c, v in r["part3"]["32"].items()},
                         {"a": "5889300.00", "b": "-980050.00", "c": "-491410.00", "d": "4417840.00"})
        self.assertEqual({c: str(v) for c, v in r["part2"]["26"].items()},
                         {"a": "-14802757.00", "b": "980050.00", "c": "491210.00", "d": "-13331497.00"})


class Scenario8Form8825(unittest.TestCase):
    def test_line_23(self):
        from taxora.form8825 import calculate
        from taxora.individual_payroll import digest
        amounts = {k: "0" for k in ("2b", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14",
                                    "15", "16", "17")}
        amounts.update({"2a": "7200000", "7": "250000", "8": "300000", "9": "1500000", "10": "125000",
                        "11": "175000", "12": "325000", "14": "800000", "17": "190000"})
        x = {"tax_year": 2025, "filer": "s_corporation", "schedule_m3_required": False, "properties": [
                {"property_id": "A", "activity_id": "ACT1", "address": "8510 Particle Drive, Anytown OK 74002",
                 "type_code": 4, "type_description": None, "other_information_code": None,
                 "fair_rental_days": 0, "personal_use_days": 0, "amounts": amounts, "schedule_a": None}],
             "form_4797_gains": [], "pass_through_items": [], "source_id": "ats-8", "reviewed": True}
        m = calculate(x, digest(x))
        self.assertEqual(m["properties"][0]["lines"]["18"], "3665000.00")
        self.assertEqual(m["summary"]["20a"], "7200000.00")
        self.assertEqual(m["schedule_k_line_2"], "3535000.00")


if __name__ == "__main__":
    unittest.main()
