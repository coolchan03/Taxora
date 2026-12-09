import unittest
from taxora.form3800 import form3800_limit, review_record, Form3800Error

def run(**kw):
    d=dict(regular_tax="30000.00",amt="0.00",tmt="10000.00",ftc="0.00",other_10b="0.00",credits="15000.00")
    d.update(kw);return form3800_limit(**d)

class Form3800Tests(unittest.TestCase):
    def test_review_record_returns_allowed_credit(self):
        self.assertEqual(review_record({"part2": {
            "regular_tax": "30000.00", "amt": "0.00", "tmt": "10000.00",
            "ftc": "0.00", "other_10b": "0.00", "credits": "15000.00"
        }})["part2"]["allowed"], "15000.00")

    def test_review_record_requires_part_two(self):
        with self.assertRaises(Form3800Error):
            review_record({})

    def test_limit_uses_greater_of_25_percent_excess_or_tmt(self):
        r=run()
        self.assertEqual(r["line13"],"1250.00"); self.assertEqual(r["line15"],"10000.00")
        self.assertEqual(r["line16"],"20000.00"); self.assertEqual(r["line17"],"15000.00")
        self.assertEqual(r["allowed"],"15000.00")

    def test_credit_capped_at_line_16(self):
        r=run(credits="25000.00")
        self.assertEqual(r["allowed"],"20000.00")

    def test_25_percent_excess_wins_when_tmt_small(self):
        r=run(regular_tax="60000.00",tmt="0.00",credits="100000.00")
        self.assertEqual(r["line13"],"8750.00"); self.assertEqual(r["line16"],"51250.00")

    def test_no_net_income_tax_gives_zero_credit(self):
        r=run(regular_tax="0.00",tmt="0.00")
        self.assertEqual(r["allowed"],"0.00")

    def test_section_b_and_c_refused(self):
        with self.assertRaises(Form3800Error):
            run(ez_employment_credit="100.00")

if __name__=="__main__":
    unittest.main()
