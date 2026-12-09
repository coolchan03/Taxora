import unittest

from taxora.form1040_niit_wiring import bind_form1040_niit
from taxora.form5329 import review_record as review_form5329
from taxora.niit_8960 import review_record


def form1040_lines(agi="300000.00", line23="0.00"):
    return {"1z":agi,"2b":"0.00","3b":"0.00","4b":"0.00","5b":"0.00",
        "6b":"0.00","7a":"0.00","8":"0.00","10":"0.00","12e":"0.00",
        "13a":"0.00","13b":"0.00","16":"0.00","17":"0.00","19":"0.00",
        "20":"0.00","23":line23,"25d":"0.00","26":"0.00","27a":"0.00",
        "28":"0.00","29":"0.00","30":"0.00","31":"0.00"}


class Form1040NIITWiringTests(unittest.TestCase):
    def test_niit_flows_to_schedule2_line12_and_form1040_lines23_24(self):
        niit=review_record({"nii":"100000.00","magi":"300000.00","status":"single"})
        result=bind_form1040_niit(form1040_lines(),niit,{"schedule2":{"4":"50.00"}})
        self.assertEqual(result["schedules"]["schedule2"]["12"],"3800.00")
        self.assertEqual(result["schedules"]["schedule2"]["21"],"3850.00")
        self.assertEqual(result["form1040"]["23"],"3850.00")
        self.assertEqual(result["form1040"]["24"],"3850.00")

    def test_niit_creates_schedule2_when_no_other_schedule2_lines_are_reviewed(self):
        niit=review_record({"nii":"100000.00","magi":"300000.00","status":"single"})
        result=bind_form1040_niit(form1040_lines(),niit,None)
        self.assertEqual(result["schedules"]["schedule2"]["21"],"3800.00")
        self.assertEqual(result["form1040"]["23"],"3800.00")

    def test_magi_must_match_form1040_agi_for_current_scope(self):
        niit=review_record({"nii":"100000.00","magi":"310000.00","status":"single"})
        with self.assertRaises(ValueError):bind_form1040_niit(form1040_lines(),niit,None)

    def test_existing_schedule2_niit_line_must_reconcile(self):
        niit=review_record({"nii":"100000.00","magi":"300000.00","status":"single"})
        with self.assertRaises(ValueError):bind_form1040_niit(
            form1040_lines(),niit,{"schedule2":{"12":"3799.00"}})

    def test_manual_form1040_other_tax_must_reconcile(self):
        niit=review_record({"nii":"100000.00","magi":"300000.00","status":"single"})
        with self.assertRaises(ValueError):bind_form1040_niit(form1040_lines(line23="1.00"),niit,None)

    def test_form5329_tax_flows_to_schedule2_line8_and_form1040(self):
        form5329=review_form5329({"part1":{"1":"100.00","2":"0.00"}})
        result=bind_form1040_niit(form1040_lines(),None,None,form5329)
        self.assertEqual(result["schedules"]["schedule2"]["8"],"10.00")
        self.assertEqual(result["schedules"]["schedule2"]["21"],"10.00")
        self.assertEqual(result["form1040"]["23"],"10.00")

    def test_form5329_and_niit_combine_in_schedule2(self):
        form5329=review_form5329({"part1":{"1":"100.00","2":"0.00"}})
        niit=review_record({"nii":"100000.00","magi":"300000.00","status":"single"})
        result=bind_form1040_niit(form1040_lines(),niit,None,form5329)
        self.assertEqual(result["schedules"]["schedule2"]["8"],"10.00")
        self.assertEqual(result["schedules"]["schedule2"]["12"],"3800.00")
        self.assertEqual(result["schedules"]["schedule2"]["21"],"3810.00")
        self.assertEqual(result["form1040"]["23"],"3810.00")

    def test_form5329_rejects_duplicate_schedule2_line8(self):
        form5329=review_form5329({"part1":{"1":"100.00","2":"0.00"}})
        with self.assertRaises(ValueError):bind_form1040_niit(
            form1040_lines(),None,{"schedule2":{"8":"10.00"}},form5329)


if __name__=="__main__":
    unittest.main()
