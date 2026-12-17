import unittest
from taxora.form8582 import form8582, Form8582Error

def run(**kw):
    d=dict(filing_status="single",magi="100000.00",rental_income="0.00",rental_loss="0.00",rental_prior="0.00",
           other_income="0.00",other_loss="0.00",other_prior="0.00",lived_with_spouse=False)
    d.update(kw);return form8582(**d)

class Form8582Tests(unittest.TestCase):
    def test_special_allowance_caps_at_25000(self):
        r=run(rental_loss="-30000.00")
        self.assertEqual(r["line4"],"30000.00"); self.assertEqual(r["line9"],"25000.00")
        self.assertEqual(r["unallowed"],"5000.00")

    def test_magi_at_or_above_150000_gives_no_allowance(self):
        r=run(rental_loss="-30000.00",magi="160000.00")
        self.assertEqual(r["line9"],"0.00"); self.assertEqual(r["unallowed"],"30000.00")

    def test_other_passive_income_offsets_before_allowance(self):
        r=run(rental_loss="-30000.00",other_income="10000.00")
        self.assertEqual(r["line3"],"-20000.00"); self.assertEqual(r["line9"],"20000.00")
        self.assertEqual(r["unallowed"],"0.00")

    def test_net_income_allows_all_losses(self):
        r=run(rental_loss="-5000.00",other_income="20000.00")
        self.assertEqual(r["line3"],"15000.00"); self.assertEqual(r["unallowed"],"0.00")

    def test_prior_year_unallowed_added_in(self):
        r=run(rental_loss="-1000.00",rental_prior="-2000.00")
        self.assertEqual(r["line1d"],"-3000.00")

    def test_mfs_lived_with_spouse_skips_part_ii(self):
        # i8582 2025: MFS and lived together at any time -> no Part II; go to line 10.
        r=run(filing_status="mfs",lived_with_spouse=True,magi="50000.00",rental_loss="-10000.00",
              other_income="2000.00")
        self.assertEqual((r["line3"],r["line9"],r["line10"],r["unallowed"]),
                         ("-8000.00","0.00","2000.00","8000.00"))
        self.assertTrue(r["part2_skipped"])

    def test_mfs_lived_apart_uses_75000_and_12500(self):
        # line 5 75,000; line 7 = 75,000 - 60,000 = 15,000; line 8 = 7,500; line 9 = 7,500.
        r=run(filing_status="mfs",magi="60000.00",rental_loss="-20000.00")
        self.assertEqual((r["line4"],r["line5"],r["line7"],r["line8"],r["line9"],r["unallowed"]),
                         ("20000.00","75000.00","15000.00","7500.00","7500.00","12500.00"))
        self.assertEqual(run(filing_status="mfs",magi="0.00",rental_loss="-20000.00")["line8"],"12500.00")

    def test_crd_not_supported_refused(self):
        with self.assertRaises(Form8582Error):
            run(crd="100.00")

if __name__=="__main__":
    unittest.main()


class Form8582PriorCrdTests(unittest.TestCase):
    def test_prior_crd_worksheet_adds_to_line_9(self):
        r=form8582(filing_status="single",magi="100000.00",rental_income="0.00",rental_loss="-10000.00",
                   rental_prior="0.00",other_income="0.00",other_loss="-20000.00",other_prior="0.00",
                   prior_crd="4000.00")
        self.assertEqual(r["line9"],"14000.00"); self.assertEqual(r["crd_allowed"],"4000.00")
        # Line 3 subtracts the CRD: -10,000 - 20,000 - 4,000 = -34,000; unallowed 34,000 - 14,000.
        self.assertEqual((r["line3"],r["unallowed"]),("-34000.00","20000.00"))

    def test_prior_crd_limited_by_line_c(self):
        r=form8582(filing_status="single",magi="100000.00",rental_income="0.00",rental_loss="-10000.00",
                   rental_prior="0.00",other_income="0.00",other_loss="-20000.00",other_prior="0.00",
                   prior_crd="50000.00")
        self.assertEqual(r["crd_allowed"],"15000.00")  # min(prior 50000, line A 15000, line C 70000)

    def test_prior_crd_mfs_lived_apart_line_a_12500(self):
        # line 8 = min((75,000 - 50,000) x 50%, 12,500) = 12,500; line 4 = 10,000; A = 2,500.
        r=form8582(filing_status="mfs",magi="50000.00",rental_income="0.00",rental_loss="-10000.00",
                   rental_prior="0.00",other_income="0.00",other_loss="0.00",other_prior="0.00",
                   prior_crd="4000.00")
        self.assertEqual((r["crd_allowed"],r["line9"]),("2500.00","12500.00"))

    def test_unknown_status_refused(self):
        with self.assertRaises(Form8582Error):
            form8582(filing_status="widow",magi="1.00",rental_income="0.00",rental_loss="-1.00",rental_prior="0.00",
                     other_income="0.00",other_loss="0.00",other_prior="0.00")
