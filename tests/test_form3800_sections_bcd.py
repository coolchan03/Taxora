import unittest
from taxora.form3800 import form3800_bcd, Form3800Error


def run(**kw):
    d = dict(line11="10000.00", line13="2000.00", line14="8000.00", line17="3000.00",
             line25="0.00", line30="7000.00", line33="0.00", line34="0.00", line35="0.00")
    d.update(kw)
    return form3800_bcd(**d)


class Form3800BCDTests(unittest.TestCase):
    def test_section_b_and_c_worked_example(self):
        # line 18 = 75% of 8000 = 6000; line 19 = max(2000, 6000) = 6000; line 20 = 4000;
        # line 21 = 4000 - 3000 = 1000; line 26 = min(1000, 0) = 0.
        # line 27 = 10000 - 2000 = 8000; line 28 = 3000 + 0; line 29 = 5000;
        # line 36 = 7000; line 37 = min(5000, 7000) = 5000; line 38 = 3000 + 5000 = 8000.
        r = run()
        self.assertEqual(r["line18"], "6000.00")
        self.assertEqual(r["line21"], "1000.00")
        self.assertEqual(r["line26"], "0.00")
        self.assertEqual(r["line29"], "5000.00")
        self.assertEqual(r["line37"], "5000.00")
        self.assertEqual(r["line38"], "8000.00")

    def test_empowerment_zone_credit_limited_by_line_25(self):
        # line 26 = min(1000, 500) = 500; line 28 = 3500; line 29 = 4500; line 37 = 4500; line 38 = 8000.
        r = run(line25="500.00")
        self.assertEqual(r["line26"], "500.00")
        self.assertEqual(r["line38"], "8000.00")

    def test_no_room_under_tax_gives_zero_specified_credit(self):
        r = run(line11="1000.00", line13="2000.00", line14="0.00", line17="0.00", line30="500.00")
        self.assertEqual(r["line27"], "0.00")
        self.assertEqual(r["line37"], "0.00")
        self.assertEqual(r["line38"], "0.00")

    def test_negative_input_rejected(self):
        with self.assertRaises(Form3800Error):
            run(line30="-1.00")


if __name__ == "__main__":
    unittest.main()
