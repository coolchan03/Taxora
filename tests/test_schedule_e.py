import unittest
from taxora.schedule_e import schedule_e_part1, review_record, ScheduleEError, reconcile_form4835
from taxora.diagnostics import DiagnosticError

def prop(name,rents="0.00",exp=None,line22=None):
    return dict(name=name,rents=rents,expenses=exp or {},line22=line22)

class ScheduleEPart1Tests(unittest.TestCase):
    def test_form4835_line32_must_match_schedule_e_line40(self):
        schedule=review_record({"part1": [],"partnerships": [],"estates_trusts": [],
            "farm_4835_line32":"150.00"})
        self.assertEqual(reconcile_form4835(schedule,{"line32":"150.00"}),150)
        with self.assertRaises(DiagnosticError):
            reconcile_form4835(schedule,{"line32":"149.99"})

    def test_review_record_returns_schedule_e_line41(self):
        result = review_record({"part1": [prop("A", rents="12000.00", exp={"14": "2000.00"})],
                                "partnerships": [], "estates_trusts": [], "farm_4835_line32": "0.00"})
        self.assertEqual(result["total"]["line41"], "10000.00")

    def test_review_record_requires_complete_sections(self):
        with self.assertRaises(ScheduleEError):
            review_record({"part1": []})

    def test_profitable_property_positive_income(self):
        r=schedule_e_part1([prop("A",rents="12000.00",exp={"14":"2000.00","16":"1000.00"})])
        self.assertEqual(r["properties"][0]["line21"],"9000.00")
        self.assertEqual(r["line24"],"9000.00"); self.assertEqual(r["line26"],"9000.00")

    def test_loss_needs_explicit_line_22(self):
        with self.assertRaises(ScheduleEError):
            schedule_e_part1([prop("B",rents="1000.00",exp={"18":"5000.00"})])

    def test_loss_after_limitation_flows_to_line_25(self):
        r=schedule_e_part1([prop("B",rents="1000.00",exp={"18":"5000.00"},line22="3000.00")])
        self.assertEqual(r["properties"][0]["line21"],"-4000.00")
        self.assertEqual(r["line25"],"3000.00"); self.assertEqual(r["line26"],"-3000.00")

    def test_mixed_properties_totals(self):
        r=schedule_e_part1([prop("A",rents="12000.00",exp={"14":"2000.00"}),
                            prop("B",rents="1000.00",exp={"18":"3000.00"},line22="2000.00")])
        self.assertEqual(r["line23a"],"13000.00")
        self.assertEqual(r["line24"],"10000.00"); self.assertEqual(r["line25"],"2000.00")
        self.assertEqual(r["line26"],"8000.00")

    def test_line22_on_income_property_refused(self):
        with self.assertRaises(ScheduleEError):
            schedule_e_part1([prop("A",rents="5000.00",line22="100.00")])

    def test_line22_above_loss_refused(self):
        with self.assertRaises(ScheduleEError):
            schedule_e_part1([prop("B",rents="1000.00",exp={"18":"5000.00"},line22="9000.00")])

    def test_unknown_expense_line_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            schedule_e_part1([prop("A",rents="1.00",exp={"99":"1.00"})])
        self.assertEqual(ctx.exception.diagnostic.form, "Schedule E")

if __name__=="__main__":
    unittest.main()


from taxora.schedule_e import schedule_e_total

class ScheduleEFullTests(unittest.TestCase):
    def test_royalty_line_4_nets_against_its_expenses(self):
        r=schedule_e_part1([dict(name="Patent",rents="0.00",royalties="5000.00",
                                 expenses={"18":"1000.00"},line22=None)])
        self.assertEqual(r["line23b"],"5000.00")
        self.assertEqual(r["properties"][0]["line21"],"4000.00")
        self.assertEqual(r["line24"],"4000.00")

    def test_partnership_k1_totals_flow_to_line_32(self):
        r=schedule_e_total(part1=dict(line26="8000.00"),
                           partnerships=[dict(name="P1",passive_loss_allowed="0.00",passive_income="500.00",
                                              nonpassive_loss="0.00",sec179="0.00",nonpassive_income="1000.00")],
                           estates_trusts=[])
        self.assertEqual(r["line30"],"1500.00"); self.assertEqual(r["line31"],"0.00")
        self.assertEqual(r["line32"],"1500.00"); self.assertEqual(r["line41"],"9500.00")

    def test_passive_loss_column_g_combines_into_line_31(self):
        r=schedule_e_total(part1=dict(line26="0.00"),
                           partnerships=[dict(name="P2",passive_loss_allowed="-700.00",passive_income="0.00",
                                              nonpassive_loss="0.00",sec179="0.00",nonpassive_income="0.00")],
                           estates_trusts=[])
        self.assertEqual(r["line31"],"-700.00"); self.assertEqual(r["line41"],"-700.00")



class ScheduleEPart3And4Tests(unittest.TestCase):
    def test_estate_trust_columns_flow_to_line_37(self):
        r=schedule_e_total(part1=dict(line26="0.00"),partnerships=[],
                           estates_trusts=[dict(name="Trust T",passive_loss_allowed="-200.00",passive_income="300.00",
                                                nonpassive_loss="-100.00",other_income="50.00")],
                           farm_4835_line32="0.00")
        self.assertEqual(r["line35"],"350.00"); self.assertEqual(r["line36"],"-300.00")
        self.assertEqual(r["line37"],"50.00"); self.assertEqual(r["line41"],"50.00")

    def test_farm_rental_line_40_flows_to_line_41(self):
        r=schedule_e_total(part1=dict(line26="1000.00"),partnerships=[],estates_trusts=[],
                           farm_4835_line32="-400.00")
        self.assertEqual(r["line40"],"-400.00"); self.assertEqual(r["line41"],"600.00")

    def test_estate_trust_loss_must_be_negative(self):
        with self.assertRaises(ScheduleEError):
            schedule_e_total(part1=dict(line26="0.00"),partnerships=[],
                             estates_trusts=[dict(name="T",passive_loss_allowed="5.00")],farm_4835_line32="0.00")
