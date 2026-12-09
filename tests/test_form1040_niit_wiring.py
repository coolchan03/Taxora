import unittest

from taxora.form1040_niit_wiring import bind_form1040_niit
from taxora.form5329 import review_record as review_form5329
from taxora.niit_8960 import review_record
from taxora.amt_6251 import review_record as review_form6251
from taxora.form2441 import review_record as review_form2441
from taxora.form8949 import review_record as review_form8949
from taxora.individual_settlement import review_record as review_settlement
from taxora.individual_payroll import digest
from test_individual_settlement import fixture as settlement_fixture
from taxora.schedule_b import review_record as review_schedule_b


def form1040_lines(agi="300000.00", line23="0.00", line16="0.00", line17="0.00", deduction="0.00", line20="0.00", line6b="0.00", line7a="0.00", deduction_13b="0.00", line29="0.00"):
    return {"1z":agi,"2b":"0.00","3b":"0.00","4b":"0.00","5b":"0.00",
        "6b":line6b,"7a":line7a,"8":"0.00","10":"0.00","12e":deduction,
        "13a":"0.00","13b":deduction_13b,"16":line16,"17":line17,"19":"0.00",
        "20":line20,"23":line23,"25d":"0.00","26":"0.00","27a":"0.00",
        "28":"0.00","29":line29,"30":"0.00","31":"0.00"}


class Form1040NIITWiringTests(unittest.TestCase):
    def test_schedule_b_routes_interest_and_dividends_and_retains_schedule(self):
        result=bind_form1040_niit(form1040_lines(agi="0.00"),schedule_b_result=review_schedule_b({
            "interest":[("Bank","100.00")],"excludable":"20.00","dividends":[("Fund","50.00")],"part3":None}))
        self.assertEqual(result["form1040"]["2b"],"80.00")
        self.assertEqual(result["form1040"]["3b"],"50.00")
        self.assertEqual(result["form1040"]["9"],"130.00")
        self.assertEqual(result["schedules"]["schedule_b"]["line4"],"80.00")

    def test_schedule_b_rejects_conflicting_income_and_excess_qualified_dividends(self):
        schedule_b=review_schedule_b({"interest":[("Bank","100.00")],"excludable":"0.00",
            "dividends":[("Fund","50.00")],"part3":None})
        direct=form1040_lines(agi="0.00");direct["2b"]="101.00"
        with self.assertRaises(ValueError):
            bind_form1040_niit(direct,schedule_b_result=schedule_b)
        direct=form1040_lines(agi="0.00");direct["3a"]="51.00"
        with self.assertRaises(ValueError):
            bind_form1040_niit(direct,schedule_b_result=schedule_b)

    def test_reviewed_settlement_routes_payment_and_refund_lines(self):
        current, inventory, payroll = settlement_fixture(values={"16":1000000,"25a":1200000})
        settlement = review_settlement({"current":current,"inventory":inventory,"payroll":payroll,
            "trusted":{"current":digest(current),"inventory":digest(inventory),"payroll":digest(payroll)}})
        result=bind_form1040_niit(form1040_lines(agi="300000.00",line16="10000.00"),
            settlement_result=settlement)
        self.assertEqual(result["form1040"]["25d"],"12000.00")
        self.assertEqual(result["form1040"]["33"],"12000.00")
        self.assertEqual(result["form1040"]["34"],"2000.00")
        self.assertEqual(result["form1040"]["37"],"0.00")

    def test_reviewed_settlement_rejects_tax_line_conflict(self):
        current, inventory, payroll = settlement_fixture(values={"16":1000000,"25a":1200000})
        settlement = review_settlement({"current":current,"inventory":inventory,"payroll":payroll,
            "trusted":{"current":digest(current),"inventory":digest(inventory),"payroll":digest(payroll)}})
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="300000.00",line16="10001.00"),
                settlement_result=settlement)

    def test_reviewed_settlement_rejects_payment_line_conflict(self):
        current, inventory, payroll = settlement_fixture(values={"16":1000000,"25a":1200000})
        settlement = review_settlement({"current":current,"inventory":inventory,"payroll":payroll,
            "trusted":{"current":digest(current),"inventory":digest(inventory),"payroll":digest(payroll)}})
        direct=form1040_lines(agi="300000.00",line16="10000.00");direct["25d"]="1.00"
        with self.assertRaises(ValueError):
            bind_form1040_niit(direct,settlement_result=settlement)

    def test_reviewed_settlement_rejects_tampered_refund_arithmetic(self):
        current, inventory, payroll = settlement_fixture(values={"16":1000000,"25a":1200000})
        settlement = review_settlement({"current":current,"inventory":inventory,"payroll":payroll,
            "trusted":{"current":digest(current),"inventory":digest(inventory),"payroll":digest(payroll)}})
        settlement["line_candidates"]["35a"] = "11999.00"
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="300000.00",line16="10000.00"),
                settlement_result=settlement)

    def test_form8863_routes_nonrefundable_and_refundable_credits(self):
        education={"return_line_candidates":{"Schedule3.3":"100.00","1040.29":"1000.00"},
            "schedule3_other_lines":{"1":"50.00"},"schedule3_line8":"150.00"}
        result=bind_form1040_niit(form1040_lines(agi="50000.00"),education_result=education)
        self.assertEqual(result["schedules"]["schedule3"]["3"],"100.00")
        self.assertEqual(result["schedules"]["schedule3"]["8"],"150.00")
        self.assertEqual(result["form1040"]["20"],"150.00")
        self.assertEqual(result["form1040"]["29"],"1000.00")
        self.assertEqual(result["form1040"]["32"],"1000.00")

    def test_form8863_schedule3_total_must_reconcile(self):
        education={"return_line_candidates":{"Schedule3.3":"100.00","1040.29":"1000.00"},
            "schedule3_other_lines":{"1":"50.00"},"schedule3_line8":"151.00"}
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="50000.00"),education_result=education)

    def test_form8863_and_form2441_combine_on_schedule3(self):
        form2441=review_form2441({"part2":{"qualified_expenses":"100.00","qualifying_persons":1,
            "earned_income":"200.00","agi":"50000.00","tax_limit":"100.00"}})
        education={"return_line_candidates":{"Schedule3.3":"100.00","1040.29":"1000.00"},
            "schedule3_other_lines":{"1":"50.00","2":form2441["part2"]["11"]},
            "schedule3_line8":"170.00"}
        result=bind_form1040_niit(form1040_lines(agi="50000.00"),form2441_result=form2441,
            education_result=education)
        self.assertEqual(result["schedules"]["schedule3"]["2"],form2441["part2"]["11"])
        self.assertEqual(result["schedules"]["schedule3"]["3"],"100.00")
        self.assertEqual(result["form1040"]["20"],education["schedule3_line8"])
    def test_reviewed_regular_tax_routes_deductions_and_tax(self):
        regular={"schema":"taxora/regular-tax-workpaper/1","tax_year":2025,"input_digests":{"tax":"abc"},
            "1040_line_candidates":{"11a":"50000.00","12e":"15750.00","13a":"100.00",
                "13b":"20.00","14":"15870.00","15":"34130.00","16":"4000.00"}}
        result=bind_form1040_niit(form1040_lines(agi="50000.00"),regular_result=regular)
        self.assertEqual(result["form1040"]["12e"],"15750.00")
        self.assertEqual(result["form1040"]["13a"],"100.00")
        self.assertEqual(result["form1040"]["13b"],"20.00")
        self.assertEqual(result["form1040"]["14"],"15870.00")
        self.assertEqual(result["form1040"]["15"],"34130.00")
        self.assertEqual(result["form1040"]["16"],"4000.00")

    def test_regular_tax_workpaper_requires_agi_reconciliation(self):
        regular={"schema":"taxora/regular-tax-workpaper/1","tax_year":2025,"input_digests":{"tax":"abc"},
            "1040_line_candidates":{"11a":"51000.00","12e":"15750.00","13a":"0.00",
                "13b":"0.00","14":"15750.00","15":"35250.00","16":"4000.00"}}
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="50000.00"),regular_result=regular)

    def test_regular_tax_workpaper_line14_and_15_must_recompute(self):
        regular={"schema":"taxora/regular-tax-workpaper/1","tax_year":2025,"input_digests":{"tax":"abc"},
            "1040_line_candidates":{"11a":"50000.00","12e":"15750.00","13a":"100.00",
                "13b":"20.00","14":"16000.00","15":"34000.00","16":"4000.00"}}
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="50000.00"),regular_result=regular)

    def test_reviewed_income_candidates_populate_form1040_income_lines(self):
        candidates={"1z":"100000.00","2b":"1000.00","3b":"500.00","4b":"0.00",
            "5b":"0.00","6b":"1000.00","7a":"0.00","8":"-500.00","10":"2000.00",
            "9":"102000.00","11a":"100000.00"}
        income={"schema":"taxora/income-workpaper/1","tax_year":2025,"input_digests":{"income":"abc"},
            "1040_line_candidates":candidates,"schedule1_adjustment_candidates":{"26":"2000.00"},"payroll":{"schedule2.4":"1400.00",
                "schedule2.11":"300.00","schedule3.11":"20.00"}}
        result=bind_form1040_niit(form1040_lines(agi="0.00"),None,None,None,None,None,None,None,None,income)
        for key in ("1z","2b","3b","4b","5b","6b","7a","8","10"):
            self.assertEqual(result["form1040"][key],candidates[key])
        self.assertEqual(result["form1040"]["9"],"102000.00")
        self.assertEqual(result["form1040"]["11a"],"100000.00")
        self.assertEqual(result["schedules"]["schedule2"]["4"],"1400.00")
        self.assertEqual(result["schedules"]["schedule2"]["11"],"300.00")
        self.assertEqual(result["form1040"]["23"],"1700.00")
        self.assertEqual(result["schedules"]["schedule3"]["11"],"20.00")
        self.assertEqual(result["form1040"]["31"],"20.00")
        self.assertEqual(result["form1040"]["32"],"20.00")

    def test_income_schedule1_adjustments_must_reconcile_to_line10(self):
        candidates={key:"0.00" for key in ("1z","2b","3b","4b","5b","6b","7a","8","10")}
        candidates["10"]="125.00"
        income={"schema":"taxora/income-workpaper/1","tax_year":2025,"input_digests":{"income":"abc"},
            "1040_line_candidates":candidates,"schedule1_adjustment_candidates":{"15":"100.00","21":"25.00"},"payroll":{"schedule2.4":"0.00","schedule2.11":"0.00","schedule3.11":"0.00"}}
        self.assertEqual(bind_form1040_niit(form1040_lines(agi="0.00"),income_result=income)["form1040"]["10"],"125.00")
        income["schedule1_adjustment_candidates"]["21"]="24.99"
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="0.00"),income_result=income)

    def test_schedule_se_tax_routes_to_schedule2_when_income_deduction_reconciles(self):
        candidates={key:"0.00" for key in ("1z","2b","3b","4b","5b","6b","7a","8","10")}
        candidates["10"]="1000.00"
        income={"schema":"taxora/income-workpaper/1","tax_year":2025,"input_digests":{"income":"abc"},
            "1040_line_candidates":candidates,"schedule1_adjustment_candidates":{"15":"1000.00"},
            "payroll":{"schedule2.4":"14129.55","schedule2.11":"0.00","schedule3.11":"0.00"}}
        se={"lines":{"1a":"0.00","1b":"0.00","2":"100000.00","5a":"0.00",
            "8b":"0.00","8c":"0.00","12":"14129.55","13":"1000.00"}}
        result=bind_form1040_niit(form1040_lines(agi="0.00"),income_result=income,
            schedule_se_result=se,schedule_c_result={"line31":"100000.00"})
        self.assertEqual(result["schedules"]["schedule2"]["4"],"14129.55")

    def test_schedule_c_profit_must_match_schedule_se_line2(self):
        candidates={key:"0.00" for key in ("1z","2b","3b","4b","5b","6b","7a","8","10")}
        income={"schema":"taxora/income-workpaper/1","tax_year":2025,"input_digests":{"income":"abc"},
            "1040_line_candidates":candidates,"schedule1_adjustment_candidates":{"15":"0.00"},
            "payroll":{"schedule2.4":"14129.55","schedule2.11":"0.00","schedule3.11":"0.00"}}
        se={"lines":{"1a":"0.00","1b":"0.00","2":"100000.00","5a":"0.00",
            "8b":"0.00","8c":"0.00","12":"14129.55","13":"0.00"}}
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="0.00"),income_result=income,
                schedule_se_result=se,schedule_c_result={"line31":"99999.00"})

    def test_schedule_se_rejects_deduction_disagreement(self):
        candidates={key:"0.00" for key in ("1z","2b","3b","4b","5b","6b","7a","8","10")}
        candidates["10"]="999.99"
        income={"schema":"taxora/income-workpaper/1","tax_year":2025,"input_digests":{"income":"abc"},
            "1040_line_candidates":candidates,"schedule1_adjustment_candidates":{"15":"999.99"},
            "payroll":{"schedule2.4":"14129.55","schedule2.11":"0.00","schedule3.11":"0.00"}}
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="0.00"),income_result=income,
                schedule_se_result={"lines":{"12":"14129.55","13":"1000.00"}})

    def test_reviewed_income_candidates_must_match_existing_return_inputs(self):
        candidates={key:"0.00" for key in ("1z","2b","3b","4b","5b","6b","7a","8","10")}
        income={"schema":"taxora/income-workpaper/1","tax_year":2025,"input_digests":{"income":"abc"},
            "1040_line_candidates":candidates,"payroll":{"schedule2.4":"0.00","schedule2.11":"0.00",
                "schedule3.11":"0.00"}}
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="0.00",line6b="100.00"),None,None,None,None,None,None,None,None,income)

    def test_reviewed_payroll_rejects_conflicting_schedule_lines(self):
        candidates={key:"0.00" for key in ("1z","2b","3b","4b","5b","6b","7a","8","10")}
        income={"schema":"taxora/income-workpaper/1","tax_year":2025,"input_digests":{"income":"abc"},
            "1040_line_candidates":candidates,"payroll":{"schedule2.4":"1400.00",
                "schedule2.11":"300.00","schedule3.11":"20.00"}}
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="0.00"),None,{"schedule2":{"4":"100.00"}},
                None,None,None,None,None,None,income)
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="0.00"),None,{"schedule3":{"11":"100.00"}},
                None,None,None,None,None,None,income)

    def test_standalone_payroll_routes_taxes_and_excess_withholding(self):
        payroll={"schema":"taxora/employment-tax-workpaper/1","tax_year":2025,"input_digest":"abc",
            "return_line_candidates":{"schedule2.4":"1400.00","schedule2.11":"300.00","schedule3.11":"20.00"}}
        result=bind_form1040_niit(form1040_lines(agi="0.00"),employment_tax_result=payroll)
        self.assertEqual(result["schedules"]["schedule2"]["4"],"1400.00")
        self.assertEqual(result["schedules"]["schedule2"]["11"],"300.00")
        self.assertEqual(result["form1040"]["23"],"1700.00")
        self.assertEqual(result["schedules"]["schedule3"]["11"],"20.00")
        self.assertEqual(result["form1040"]["31"],"20.00")
    def test_reviewed_deductions_route_to_form1040_lines12e_and13b(self):
        deductions={"schedule1a":{"line_candidates":{"1":"50000.00"}},
            "return_line_candidates":{"1040.12e":"15750.00","1040.13b":"20.00"}}
        result=bind_form1040_niit(form1040_lines(agi="50000.00"),None,None,None,None,None,None,None,deductions)
        self.assertEqual(result["form1040"]["12e"],"15750.00")
        self.assertEqual(result["form1040"]["13b"],"20.00")
        self.assertEqual(result["form1040"]["14"],"15770.00")
        self.assertEqual(result["form1040"]["15"],"34230.00")

    def test_reviewed_deduction_workpaper_agi_must_reconcile(self):
        deductions={"schedule1a":{"line_candidates":{"1":"51000.00"}},
            "return_line_candidates":{"1040.12e":"15750.00","1040.13b":"0.00"}}
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="50000.00"),None,None,None,None,None,None,None,deductions)

    def test_form2441_credit_routes_through_schedule3_to_form1040_line20(self):
        form2441=review_form2441({"part2":{"qualified_expenses":"1000.00","qualifying_persons":1,
            "earned_income":"2000.00","agi":"1000.00","tax_limit":"500.00"}})
        result=bind_form1040_niit(form1040_lines(agi="1000.00"),None,None,None,None,form2441)
        self.assertEqual(form2441["part2"]["11"],"350.00")
        self.assertEqual(result["schedules"]["schedule3"]["2"],"350.00")
        self.assertEqual(result["schedules"]["schedule3"]["8"],"350.00")
        self.assertEqual(result["form1040"]["20"],"350.00")
        self.assertEqual(result["form1040"]["21"],"350.00")

    def test_form2441_combines_and_reconciles_schedule3(self):
        form2441=review_form2441({"part2":{"qualified_expenses":"1000.00","qualifying_persons":1,
            "earned_income":"2000.00","agi":"1000.00","tax_limit":"500.00"}})
        result=bind_form1040_niit(form1040_lines(agi="1000.00"),None,{"schedule3":{"1":"50.00"}},None,None,form2441)
        self.assertEqual(result["schedules"]["schedule3"]["8"],"400.00")
        self.assertEqual(result["form1040"]["20"],"400.00")

    def test_form2441_rejects_conflicting_schedule3_and_form1040_credit(self):
        form2441=review_form2441({"part2":{"qualified_expenses":"1000.00","qualifying_persons":1,
            "earned_income":"2000.00","agi":"1000.00","tax_limit":"500.00"}})
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="1000.00"),None,{"schedule3":{"2":"1.00"}},None,None,form2441)
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="1000.00",line20="1.00"),None,
                {"schedule3":{"1":"50.00"}},None,None,form2441)

    def test_form2441_part3_line31_must_match_part2_line3(self):
        form2441=review_form2441({"part2":{"qualified_expenses":"1000.00","qualifying_persons":1,
            "earned_income":"2000.00","agi":"1000.00","tax_limit":"500.00"},
            "part3":{"benefits_12":"1000.00","qualified_16":"1000.00","earned_18":"2000.00",
                "qualifying_persons":1,"column_d_total_30":"500.00"}})
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="1000.00"),None,None,None,None,form2441)

    def test_form2441_agi_must_match_form1040(self):
        form2441=review_form2441({"part2":{"qualified_expenses":"1000.00","qualifying_persons":1,
            "earned_income":"2000.00","agi":"1000.00","tax_limit":"500.00"}})
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(),None,None,None,None,form2441)

    def test_taxable_social_security_routes_to_form1040_line6b_and_recomputes_agi(self):
        social_security={"line6b":"5350.00"}
        result=bind_form1040_niit(form1040_lines(agi="0.00"),None,None,None,None,None,social_security)
        self.assertEqual(result["form1040"]["9"],"5350.00")
        self.assertEqual(result["form1040"]["11a"],"5350.00")
        self.assertEqual(result["form1040"]["6b"],"5350.00")

    def test_taxable_social_security_rejects_conflicting_line6b(self):
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(line6b="1.00"),None,None,None,None,None,{"line6b":"5350.00"})

    def test_schedule_d_gain_routes_to_form1040_line7a(self):
        capital=review_form8949({"rows":[{"box":"A","description":"sale","proceeds":"1000.00",
            "cost":"400.00","adjustment":"0.00","code":"","reviewed":True}]})
        result=bind_form1040_niit(form1040_lines(agi="0.00"),None,None,None,None,None,None,capital)
        self.assertEqual(result["form1040"]["7a"],"600.00")
        self.assertEqual(result["form1040"]["9"],"600.00")

    def test_schedule_d_loss_limit_routes_to_form1040_line7a(self):
        capital=review_form8949({"filing_status":"single","rows":[{"box":"A","description":"sale",
            "proceeds":"0.00","cost":"5000.00","adjustment":"0.00","code":"","reviewed":True}]})
        result=bind_form1040_niit(form1040_lines(agi="0.00"),None,None,None,None,None,None,capital)
        self.assertEqual(capital["form1040_line7a"],"-3000.00")
        self.assertEqual(result["form1040"]["7a"],"-3000.00")
        self.assertEqual(result["form1040"]["9"],"-3000.00")

    def test_schedule_d_rejects_conflicting_form1040_line7a(self):
        capital=review_form8949({"rows":[{"box":"A","description":"sale","proceeds":"1000.00",
            "cost":"400.00","adjustment":"0.00","code":"","reviewed":True}]})
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(agi="0.00",line7a="700.00"),None,None,None,None,None,None,capital)

    def test_amt_flows_to_schedule2_line2_and_form1040_lines17_18(self):
        amt=review_form6251({"filing_status":"single","agi":"300000.00","line14":"20000.00",
            "sch1a37":"0.00","salt_addback":"0.00","refund":"0.00","nol":"0.00",
            "regular_tax":"40000.00","other_adjustments":{},"net_capital_gain":"0.00",
            "qualified_dividends":"0.00"})
        result=bind_form1040_niit(form1040_lines(line16="40000.00",deduction="20000.00"),None,None,None,amt)
        self.assertEqual(amt["line11"],"9894.00")
        self.assertEqual(result["schedules"]["schedule2"]["2"],"9894.00")
        self.assertEqual(result["schedules"]["schedule2"]["3"],"9894.00")
        self.assertEqual(result["form1040"]["17"],"9894.00")
        self.assertEqual(result["form1040"]["18"],"49894.00")

    def test_amt_requires_agi_deductions_and_regular_tax_to_reconcile(self):
        amt=review_form6251({"filing_status":"single","agi":"300000.00","line14":"20000.00",
            "sch1a37":"0.00","salt_addback":"0.00","refund":"0.00","nol":"0.00",
            "regular_tax":"40000.00","other_adjustments":{},"net_capital_gain":"0.00",
            "qualified_dividends":"0.00"})
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(),None,None,None,amt)

    def test_amt_rejects_conflicting_schedule2_line2_and_form1040_line17(self):
        amt=review_form6251({"filing_status":"single","agi":"300000.00","line14":"20000.00",
            "sch1a37":"0.00","salt_addback":"0.00","refund":"0.00","nol":"0.00",
            "regular_tax":"40000.00","other_adjustments":{},"net_capital_gain":"0.00",
            "qualified_dividends":"0.00"})
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(line16="40000.00",deduction="20000.00"),None,
                {"schedule2":{"2":"1.00"}},None,amt)
        with self.assertRaises(ValueError):
            bind_form1040_niit(form1040_lines(line16="40000.00",line17="1.00",deduction="20000.00"),
                None,None,None,amt)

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
