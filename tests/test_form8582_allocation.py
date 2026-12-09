import unittest
from decimal import Decimal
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


class PartIXTests(unittest.TestCase):
    def test_split_form_losses_are_allocated(self):
        result=allocate_8582(filing_status="single",magi="200000.00",activities=[
            dict(name="Cap",kind="other",current="-4000.00",prior="0.00",form="Sch D",
                 parts=[{"form":"Form 8949 28%","loss":"1000.00","prior":"0.00","income":"0.00"},
                        {"form":"Form 8949 ordinary","loss":"3000.00","prior":"0.00","income":"0.00"}])])
        rows={row["form"]:row for row in result["part9"]}
        self.assertEqual(rows["Form 8949 28%"]["col_d"],"1000.00")
        self.assertEqual(rows["Form 8949 ordinary"]["col_d"],"3000.00")
        self.assertEqual(result["line11"],"0.00")

    def test_irs_2025_example_allocates_3130_unallowed_loss(self):
        result=allocate_8582(filing_status="single",magi="200000.00",activities=[
            dict(name="Activity I",kind="other",current="-3000.00",prior="1000.00",form="Form 8949",
                 parts=[{"form":"Form 8949 28% rate","loss":"0.00","prior":"1000.00","income":"0.00"},
                        {"form":"Form 8949 non-28% rate","loss":"3000.00","prior":"0.00","income":"0.00"}]),
            dict(name="Activity II",kind="other",current="870.00",prior="0.00",form="Schedule E",
                 parts=[{"form":"Form 8949 28% rate","loss":"230.00","prior":"0.00","income":"0.00"},
                        {"form":"Schedule E","loss":"0.00","prior":"0.00","income":"1100.00"}])])
        by_form={row["form"]:row for row in result["part9"]}
        self.assertEqual(by_form["Form 8949 28% rate"]["col_d"],"782.50")
        self.assertEqual(by_form["Form 8949 28% rate"]["col_e"],"217.50")
        self.assertEqual(by_form["Form 8949 non-28% rate"]["col_d"],"2347.50")
        self.assertEqual(by_form["Form 8949 non-28% rate"]["col_e"],"652.50")
        self.assertEqual(result["unallowed"],"3130.00")
        self.assertEqual(result["line11"],"1100.00")
        self.assertEqual(sum((Decimal(row["col_e"]) for row in result["part9"]),Decimal("0")),Decimal("870.00"))

    def test_form_level_income_offsets_its_loss(self):
        result=allocate_8582(filing_status="single",magi="100000.00",activities=[
            dict(name="Mixed",kind="other",current="-4000.00",prior="0.00",form="Sch E",
                 parts=[{"form":"Schedule C","loss":"4000.00","prior":"0.00","income":"1000.00"},
                        {"form":"Schedule E","loss":"1000.00","prior":"0.00","income":"0.00"}])])
        self.assertEqual(result["part9"][0]["col_b"],"1000.00")
        self.assertEqual(result["part9"][0]["col_e"],"1000.00")
        self.assertEqual(result["line11"],"1000.00")

    def test_part_ix_amounts_must_reconcile(self):
        with self.assertRaises(Form8582Error):
            allocate_8582(filing_status="single",magi="100000.00",activities=[
                dict(name="Bad",kind="other",current="-5000.00",prior="0.00",form="Sch E",
                     parts=[{"form":"Schedule C","loss":"4000.00","prior":"0.00","income":"0.00"}])])

    def test_part_vii_rounding_remainder_is_preserved(self):
        result=allocate_8582(filing_status="single",magi="200000.00",activities=[
            act("A","other","-0.01"), act("B","other","-0.01"),
            act("C","other","-0.01"), act("Gain","other","0.02")])
        self.assertEqual(result["line3"],"-0.01")
        self.assertEqual(sum((Decimal(row["col_c"]) for row in result["part7"]),Decimal("0")),Decimal("0.01"))

    def test_part_ix_rejects_negative_form_level_amounts(self):
        with self.assertRaises(Form8582Error):
            allocate_8582(filing_status="single",magi="200000.00",activities=[
                dict(name="Bad",kind="other",current="-1.00",prior="0.00",form="Sch E",
                     parts=[{"form":"Schedule C","loss":"-1.00","prior":"0.00","income":"0.00"}])])

    def test_part_ix_requires_two_separate_reporting_rows(self):
        with self.assertRaises(Form8582Error):
            allocate_8582(filing_status="single",magi="200000.00",activities=[
                dict(name="Single",kind="other",current="-1.00",prior="0.00",form="Schedule C",
                     parts=[{"form":"Schedule C","loss":"1.00","prior":"0.00","income":"0.00"}])])

    def test_part_vi_rounding_remainder_is_preserved(self):
        result=allocate_8582(filing_status="single",magi="149999.98",activities=[
            act("R1","rental","-0.01"), act("R2","rental","-0.01"),
            act("R3","rental","-0.01")])
        self.assertEqual(result["line9"],"0.01")
        self.assertEqual(sum((Decimal(row["col_c"]) for row in result["part6"]),Decimal("0")),Decimal("0.01"))

    def test_duplicate_activity_names_keep_separate_part_vi_bases(self):
        activities=[act("Rental","rental","-10000.00"), act("Rental","rental","-30000.00")]
        result=allocate_8582(filing_status="single",magi="100000.00",activities=activities)
        self.assertEqual([row["col_c"] for row in result["part6"]],["6250.00","18750.00"])
        self.assertEqual([row["col_a"] for row in result["part7"]],["3750.00","11250.00"])
        no_allowance=allocate_8582(filing_status="single",magi="200000.00",activities=activities)
        self.assertEqual([row["col_a"] for row in no_allowance["part7"]],["10000.00","30000.00"])
