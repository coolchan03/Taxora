import unittest

from taxora.form8863 import Form8863Error, american_opportunity as aotc


def run(**kw):
    base = dict(filing_status="single", magi="30000", expenses="4000.00",
                lifetime_line18="0.00", form1040_line18="5000.00", schedule3_1="0.00", schedule3_2="0.00",
                schedule3_6d="0.00", schedule3_6l="0.00", line23_prior_claims=False,
                line24_half_time=True, line25_first_four_years=False, line26_felony=False)
    base.update(kw)
    return aotc(**base)


class Form8863Tests(unittest.TestCase):
    def test_full_credit_below_threshold(self):
        r = run()
        self.assertEqual((r["27"], r["30"], r["7"], r["8"], r["9"]),
                         ("4000.00", "2500.00", "2500.00", "1000.00", "1500.00"))

    def test_nonrefundable_limited_by_tax_left(self):
        self.assertEqual(run(form1040_line18="800.00")["19"], "800.00")

    def test_phase_out_ratio(self):
        r = run(magi="85000.00")
        self.assertEqual(r["6"], "0.500")
        self.assertEqual(r["7"], "1250.00")

    def test_full_phase_out_refused(self):
        with self.assertRaises(Form8863Error):
            run(magi="90000.00")

    def test_stop_answers_refused(self):
        for kw in ({"line23_prior_claims": True}, {"line24_half_time": False},
                   {"line25_first_four_years": True}, {"line26_felony": True}):
            with self.subTest(kw=kw):
                with self.assertRaises(Form8863Error):
                    run(**kw)

    def test_mfs_refused(self):
        with self.assertRaises(Form8863Error):
            run(filing_status="mfs")


if __name__ == "__main__":
    unittest.main()
