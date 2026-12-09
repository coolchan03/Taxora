import unittest
from taxora.form8582_allocation import allocate_8582, Form8582Error

def act(name,kind,current,prior="0.00",form="Sch E 28A"):
    return dict(name=name,kind=kind,current=current,prior=prior,form=form)

class Allocation8582Tests(unittest.TestCase):
    def test_single_rental_loss_allowed_to_special_allowance(self):
        r=allocate_8582(filing_status="single",magi="100000.00",
                        activities=[act("Rental A","rental","-30000.00")])
        a=r["part8"][0]
        self.assertEqual((a["col_a"],a["col_b"],a["col_c"]),("30000.00","5000.00","25000.00"))
        self.assertEqual(r["line11"],"25000.00")

    def test_two_rentals_allocated_by_ratio(self):
        r=allocate_8582(filing_status="single",magi="100000.00",
                        activities=[act("R1","rental","-10000.00"),act("R2","rental","-30000.00")])
        by={x["name"]:x for x in r["part8"]}
        self.assertEqual(by["R1"]["col_c"],"6250.00"); self.assertEqual(by["R2"]["col_c"],"18750.00")
        self.assertEqual(by["R1"]["col_b"],"3750.00"); self.assertEqual(by["R2"]["col_b"],"11250.00")
        self.assertEqual(r["line11"],"25000.00")

    def test_other_passive_income_offsets_then_allows_all(self):
        r=allocate_8582(filing_status="single",magi="100000.00",
                        activities=[act("Rental A","rental","-30000.00"),act("Partnership P","other","10000.00")])
        self.assertEqual(r["line11"],"30000.00")
        loss=[x for x in r["part8"] if x["name"]=="Rental A"][0]
        self.assertEqual(loss["col_b"],"0.00")

    def test_prior_unallowed_included_in_loss(self):
        r=allocate_8582(filing_status="single",magi="100000.00",
                        activities=[act("R","rental","-1000.00",prior="2000.00")])
        self.assertEqual(r["part8"][0]["col_a"],"3000.00"); self.assertEqual(r["part8"][0]["col_c"],"3000.00")

    def test_gain_activity_not_allocated(self):
        r=allocate_8582(filing_status="single",magi="100000.00",
                        activities=[act("G","rental","5000.00")])
        self.assertEqual(r["part8"],[])
        self.assertTrue(r["all_allowed"])

    def test_bad_kind_refused(self):
        with self.assertRaises(Form8582Error):
            allocate_8582(filing_status="single",magi="1.00",activities=[act("X","farm","-1.00")])

    def test_negative_prior_loss_has_structured_diagnostic(self):
        with self.assertRaises(Form8582Error) as ctx:
            allocate_8582(filing_status="single",magi="100000.00",
                          activities=[act("R", "rental", "-1.00", prior="-2.00")])
        self.assertEqual(ctx.exception.diagnostic.form, "Form 8582")
        self.assertEqual(ctx.exception.diagnostic.line, "Part VIII")

if __name__=="__main__":
    unittest.main()


class PartIXRefusalTests(unittest.TestCase):
    def test_split_form_activity_refused_until_part_ix(self):
        with self.assertRaises(Form8582Error):
            allocate_8582(filing_status="single",magi="100000.00",
                          activities=[dict(name="Cap",kind="other",current="-5000.00",prior="0.00",form="Sch D",split_forms=True)])
