import unittest
from taxora.form8582 import form8582, review_record, Form8582Error
from taxora.diagnostics import DiagnosticError

def run(**kw):
    d=dict(filing_status="single",magi="100000.00",rental_income="0.00",rental_loss="0.00",rental_prior="0.00",
           other_income="0.00",other_loss="0.00",other_prior="0.00",lived_with_spouse=False)
    d.update(kw);return form8582(**d)

class Form8582Tests(unittest.TestCase):
    def test_review_record_returns_limit_lines(self):
        self.assertEqual(review_record({"filing_status": "single", "magi": "100000.00",
            "rental_income": "0.00", "rental_loss": "-10000.00", "rental_prior": "0.00",
            "other_income": "0.00", "other_loss": "0.00", "other_prior": "0.00",
            "lived_with_spouse": False, "crd": None, "prior_crd": "0.00"})["line9"], "10000.00")

    def test_review_record_requires_complete_inputs(self):
        with self.assertRaises(Form8582Error):
            review_record({"filing_status": "single"})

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

    def test_mfs_living_with_spouse_refused(self):
        with self.assertRaises(DiagnosticError) as cm:
            run(filing_status="mfs",lived_with_spouse=True)
        self.assertEqual(cm.exception.diagnostic.form, "Form 8582")

    def test_crd_not_supported_refused(self):
        with self.assertRaises(DiagnosticError) as cm:
            run(crd="100.00")
        self.assertEqual(cm.exception.diagnostic.form, "Form 8582")
        self.assertEqual(cm.exception.diagnostic.line, "3")

if __name__=="__main__":
    unittest.main()


class Form8582PriorCrdTests(unittest.TestCase):
    def test_prior_crd_worksheet_adds_to_line_9(self):
        r=form8582(filing_status="single",magi="100000.00",rental_income="0.00",rental_loss="-10000.00",
                   rental_prior="0.00",other_income="0.00",other_loss="-20000.00",other_prior="0.00",
                   prior_crd="4000.00")
        self.assertEqual(r["line9"],"14000.00"); self.assertEqual(r["crd_allowed"],"4000.00")

    def test_prior_crd_limited_by_line_c(self):
        r=form8582(filing_status="single",magi="100000.00",rental_income="0.00",rental_loss="-10000.00",
                   rental_prior="0.00",other_income="0.00",other_loss="-20000.00",other_prior="0.00",
                   prior_crd="50000.00")
        self.assertEqual(r["crd_allowed"],"15000.00")  # min(prior, line A 15000, line C 20000)

    def test_mfs_refused_until_built(self):
        with self.assertRaises(Form8582Error):
            form8582(filing_status="mfs",magi="1.00",rental_income="0.00",rental_loss="0.00",rental_prior="0.00",
                     other_income="0.00",other_loss="0.00",other_prior="0.00")
