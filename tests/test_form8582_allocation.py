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

class Form8582PartIXTests(unittest.TestCase):
    def test_irs_example_28_rate_and_other_capital_loss(self):
        # i8582 2025, Example of Form 8949 transactions: Activity I loses $1,000 (28% rate) and
        # $3,000 (non-28%); Activity II has an overall gain of $870. Unallowed loss is $3,130,
        # split 0.25/0.75 = $782.50 and $2,347.50; allowed $217.50 and $652.50 (total $870).
        from taxora.form8582_allocation import allocate_8582
        r = allocate_8582(filing_status="single", magi="100000.00", activities=[
            dict(name="Activity I", kind="other", current="-4000.00", prior="0.00", split_forms=True,
                 forms=[dict(form="Form 8949 Part II, 28% rate", loss_and_prior="1000.00"),
                        dict(form="Form 8949 Part II, non-28% rate", loss_and_prior="3000.00")]),
            dict(name="Activity II", kind="other", current="870.00", prior="0.00")])
        self.assertEqual((r["line3"], r["line9"], r["unallowed"]), ("-3130.00", "0.00", "3130.00"))
        lines = r["part9"][0]["lines"]
        self.assertEqual([(x["ratio"], x["col_d"], x["col_e"]) for x in lines],
                         [("0.2500", "782.50", "217.50"), ("0.7500", "2347.50", "652.50")])

    def test_part9_income_on_one_form_and_cent_remainder(self):
        from taxora.form8582_allocation import allocate_8582
        r = allocate_8582(filing_status="single", magi="200000.00", activities=[
            dict(name="Shop", kind="other", current="-1000.00", prior="0.00", split_forms=True,
                 forms=[dict(form="Schedule C", loss_and_prior="1000.00"),
                        dict(form="Form 4797 Part I", loss_and_prior="0.00", income="0.00"),
                        dict(form="Form 4797 Part II", loss_and_prior="200.00", income="200.00")])])
        lines = r["part9"][0]["lines"]
        self.assertEqual([x["col_d"] for x in lines], ["1000.00", "0.00", "0.00"])
        r = allocate_8582(filing_status="single", magi="200000.00", activities=[
            dict(name="Thirds", kind="other", current="-100.00", prior="0.00", split_forms=True,
                 forms=[dict(form="Schedule E", loss_and_prior="33.33"),
                        dict(form="Form 4797 Part I", loss_and_prior="33.33"),
                        dict(form="Form 4797 Part II", loss_and_prior="33.34")])])
        d = [x["col_d"] for x in r["part9"][0]["lines"]]
        self.assertEqual(d, ["33.33", "33.33", "33.34"])

    def test_part9_must_tie_to_the_activity(self):
        from taxora.form8582_allocation import allocate_8582
        from taxora.form8582 import Form8582Error
        with self.assertRaises(Form8582Error):
            allocate_8582(filing_status="single", magi="1.00", activities=[
                dict(name="X", kind="other", current="-100.00", split_forms=True,
                     forms=[dict(form="Schedule C", loss_and_prior="60.00"),
                            dict(form="Schedule E", loss_and_prior="30.00")])])


if __name__=="__main__":
    unittest.main()


class PartIXRefusalTests(unittest.TestCase):
    def test_split_form_activity_refused_until_part_ix(self):
        with self.assertRaises(Form8582Error):
            allocate_8582(filing_status="single",magi="100000.00",
                          activities=[dict(name="Cap",kind="other",current="-5000.00",prior="0.00",form="Sch D",split_forms=True)])


class PriorYearCrd(unittest.TestCase):
    """i8582 (2025) Line 9 Worksheet and Parts VI-VIII with prior-year unallowed CRD (hand-checked)."""

    def test_one_rental_with_crd(self):
        # MAGI 100,000: line 8 = 25,000. Rental A loss 10,000 and prior CRD 20,000: line 3 = -30,000, line 4 = 10,000.
        # Worksheet: A = 15,000, C = 20,000, D = 15,000; line 9 = 25,000. Second Part VI: CRD 20,000, (c) 15,000,
        # (d) 5,000. Part VII: unallowed 30,000 - 25,000 = 5,000, all on the CRD line.
        r = allocate_8582(filing_status="single", magi="100000.00",
                          activities=[dict(act("Rental A", "rental", "-10000.00"), prior_crd="20000.00")])
        self.assertEqual((r["line3"], r["line9"]), ("-30000.00", "25000.00"))
        self.assertEqual(r["part6_crd"][0]["col_c"], "15000.00")
        by = {x["name"]: x for x in r["part8"]}
        self.assertEqual((by["Rental A"]["col_c"], by["Rental A CRD"]["col_b"], by["Rental A CRD"]["col_c"]),
                         ("10000.00", "5000.00", "15000.00"))
        self.assertEqual((r["line11"], r["unallowed"]), ("25000.00", "5000.00"))

    def test_two_rentals_and_crd(self):
        # MAGI 120,000: line 8 = 15,000. A loss 10,000 (CRD 20,000), B loss 6,000: line 3 = -36,000, line 4 = 16,000.
        # Worksheet: A = 10,000, C = 21,000, D = 10,000; line 9 = 25,000. First Part VI: 15,000 x .625 = 9,375 and
        # 5,625; second: CRD (c) 10,000, (d) 10,000. Part VII: 625 + 375 + 10,000 = 11,000 = 36,000 - 25,000.
        r = allocate_8582(filing_status="single", magi="120000.00",
                          activities=[dict(act("A", "rental", "-10000.00"), prior_crd="20000.00"),
                                      act("B", "rental", "-6000.00")])
        by = {x["name"]: x for x in r["part8"]}
        self.assertEqual((by["A"]["col_c"], by["B"]["col_c"], by["A CRD"]["col_c"], by["A CRD"]["col_b"]),
                         ("9375.00", "5625.00", "10000.00", "10000.00"))
        self.assertEqual(r["line11"], "25000.00")
        with self.assertRaises(Form8582Error):
            allocate_8582(filing_status="single", magi="120000.00",
                          activities=[dict(act("C", "other", "-1000.00"), prior_crd="500.00")])
