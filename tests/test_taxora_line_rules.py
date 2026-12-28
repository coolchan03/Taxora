"""Synthetic boundary and composition checks. No network or live client data."""
from decimal import Decimal as D
import unittest
from unittest.mock import patch
from taxora.fixed_asset_ledger import section_179_part_i
from taxora.form8995a import form8995a
from taxora.individual_schedule_a import salt_limit
from taxora.state_ms import (prepare_resident_2025, resident_income_schedules_2025,
                             MSRefused, FORM_SHA256, INSTRUCTIONS_SHA256)
from taxora.state_tx_franchise import tx_franchise_status, TxFranchiseError


class Federal(unittest.TestCase):
    def qbi(self, status, ti, sstb=False):
        return form8995a(tax_year=2026, filing_status=status, taxable_income=str(ti),
                         trades=[{"name":"Synthetic", "qbi":"100000", "sstb":sstb}],
                         reit_ptp="0", reit_ptp_carryforward="0", dpad="0",
                         net_capital_gain_and_qualified_dividends="0")

    def test_phase_boundaries(self):
        for status, lo, hi in (("mfj",403500,553500), ("mfs",201775,276775),
                               ("single",201750,276750), ("hoh",201750,276750),
                               ("qss",201750,276750)):
            for ti in (lo-1,lo,lo+1,(lo+hi)//2,hi-1,hi,hi+1):
                with self.subTest(status=status,ti=ti):
                    r = self.qbi(status,ti)
                    self.assertFalse(r["can_file"] or r["can_efile"])
                    self.assertEqual(bool(r["part_iii"]), lo < ti <= hi)
                    if lo < ti <= hi:
                        lines = r["part_iii"][0]["lines"]
                        self.assertEqual(D(lines["21"]),lo)
                        self.assertEqual(D(lines["23"]),hi-lo)
                        self.assertEqual(lines["26"], r["components"][0]["12"])
                    if ti == (lo+hi)//2:
                        self.assertEqual(lines["24"],"50.000000%")
                        self.assertEqual(r["lines"]["39"],"10000.00")
                    if ti >= hi:
                        self.assertEqual(r["lines"]["39"],"0.00")

    def test_separate_and_single_differ(self):
        self.assertEqual(self.qbi("mfs",201760)["lines"]["39"],"20000.00")
        self.assertEqual(self.qbi("single",201760)["lines"]["39"],"19997.33")

    def test_service_trade_reduction(self):
        self.assertEqual(self.qbi("single",239250,True)["lines"]["39"],"5000.00")

    def test_salt(self):
        for status, magi, expected in (("single",505000,40400),("single",515000,37400),
                                       ("single",900000,10000),("mfs",252500,20200),
                                       ("mfs",262500,18700),("mfs",900000,5000)):
            self.assertEqual(salt_limit(status, magi*100, 2026)[0],expected*100)

    def test_179(self):
        for total, line5 in ((4089999,2560000),(4090000,2560000),(4090001,2559999),
                             (6650000,0),(6650001,0)):
            r=section_179_part_i(tax_year=2026, line6_elected="3000000",total_cost=str(total),
                                 business_income="3000000")
            self.assertEqual(D(r["lines"]["5"]),line5)
            self.assertEqual(D(r["lines"]["12"]),line5)
            self.assertFalse(r["can_file"] or r["can_efile"])


@patch.dict("os.environ", {"TAXORA_STATES":"1"})
class State(unittest.TestCase):
    def setUp(self):
        self.base=dict(filing_status="single",dependents=0,adjusted_gross_income=D(50000))
        self.row=dict(statement_id="w1",kind="W-2",ms_withholding=D(2000),tax_year=2025,reviewed=True)
        self.b={"1":D(600),"2":D(50),"4":D(500),"5":D(50),"tax_year":2025,"reviewed":True}
        self.a=dict(zip("1 2a 3a 3b 4 5 6 7a 7b".split(),map(D,[50000,4750,2000,500,3000,500,0,500,100])))
        self.a.update(tax_year=2025,reviewed=True)

    def test_return(self):
        s=resident_income_schedules_2025(filing_status="single",income={"38":D(49000)},
                                         schedule_b_108={"taxpayer":self.b})
        r=prepare_resident_2025(**self.base,income_schedules=s,itemized_108=self.a,
                                statements_107=[self.row],withholding=D(2000))
        self.assertEqual([r["lines"][n] for n in ("43A","44A","13","14","16","24","28")],
                         ["550.00","450.00","50000.00","6400.00","37600.00","2000.00","2000.00"])
        self.assertFalse(r["can_file"] or r["can_efile"])

    def test_joint(self):
        s=resident_income_schedules_2025(filing_status="married_joint",
                                         schedule_b_108={"taxpayer":self.b,"spouse":self.b})
        self.assertEqual(s["line66_total"],"2000.00")

    def test_reject_mismatch(self):
        with self.assertRaises(MSRefused):
            resident_income_schedules_2025(filing_status="single",income={"43":D(1)},
                                            schedule_b_108={"taxpayer":self.b})

    def test_reject_rows(self):
        for rows in ([],[self.row,self.row],[dict(self.row,tax_year=2024)],[dict(self.row,reviewed=False)]):
            with self.assertRaises(MSRefused):
                prepare_resident_2025(**self.base,statements_107=rows)
        with self.assertRaises(MSRefused):
            prepare_resident_2025(**self.base,statements_107=[self.row],withholding=D(0))

    def test_bad_exclusion(self):
        with self.assertRaises(MSRefused):
            prepare_resident_2025(**self.base,itemized_108={**self.a,"3b":D(3000)})

    def test_amendment(self):
        a=dict(tax_year=2025,paid=D(500),refunded_or_carried=D(250),reviewed=True)
        r=prepare_resident_2025(**self.base,withholding=D(2500),amendment=a,
                                applied_next_year=D(100),contributions_108=D(5))["lines"]
        self.assertEqual(r["28"],"2750.00")
        self.assertEqual(D(r["34"]),D(r["29"])-105)

    def test_overallocated(self):
        with self.assertRaises(MSRefused):
            prepare_resident_2025(**self.base,applied_next_year=D(1))

    def test_bad_page(self):
        for line in ("24","66A","49A","65A"):
            s=resident_income_schedules_2025(filing_status="single",income={"38":D(50000)})
            s["lines"][line]="1"
            with self.assertRaises(MSRefused):
                prepare_resident_2025(**self.base,income_schedules=s)

    def test_valid_pins(self):
        pins=dict(tax_year=2025,form_sha256=FORM_SHA256,instructions_sha256=INSTRUCTIONS_SHA256)
        self.assertEqual(prepare_resident_2025(**self.base,pins=pins)["tax_year"],2025)

    def test_reports(self):
        for kind,zero,report,info in (("ordinary",False,"none","pir_or_oir"),
                                      ("ordinary",True,"long_or_eligible_ez","pir_or_oir"),
                                      ("passive",False,"long_or_eligible_ez","none"),
                                      ("reit",False,"long_or_eligible_ez","pir_or_oir"),
                                      (None,None,"review","review")):
            r=tx_franchise_status(D(2470000),entity_case=kind,zero_texas_receipts=zero)
            self.assertEqual((r["franchise_report"],r["information_report"]),(report,info))

    def test_bad_revenue(self):
        for bad in ("NaN","Infinity","-1"):
            with self.assertRaises(TxFranchiseError):
                tx_franchise_status(D(bad))

    def test_ms_screens(self):
        from taxora.entry_states import compute
        fields={"reviewed":"1","filing_status":"single","statements_107.1.kind":"W-2",
                "statements_107.1.statement_id":"w1","statements_107.1.ms_withholding":"300"}
        r=compute("MS Form 80-105", {**fields, **{"schedule_b_108."+n+".taxpayer":a
                    for n,a in zip("1245",("300","100","400","0"))}})
        self.assertEqual((r["43A"],r["44A"],r["24"]),(200,400,300))
        s=compute("MS Form 80-205",{**fields,"income.39.all":"25000","income.39.ms":"15000"})
        self.assertEqual(s["26"],300)

    def test_de_screen(self):
        from taxora.entry_states import compute
        fields={"reviewed":"1","filing_status":"1","federal_agi":"50000"}
        for group, keys, values in (("addition_lines","23",[500,100]),
                                    ("subtraction_lines",("5","6","7","8a","8b"),[100,200,300,400,500]),
                                    ("itemized_lines",("13","14","15","16","18"),[6000,100,100,200,400]),
                                    ("credit_lines",("29","30"),[0,30]),
                                    ("payment_lines",("37","38","39"),[10,20,30])):
            fields.update({group+"."+k:str(v) for k,v in zip(keys,values)})
        r=compute("DE PIT-RES",fields)
        self.assertEqual([r[n] for n in ("4","9","10","17","19","20","23","32","40")],
                         [50600,1500,49100,6400,6000,6000,43100,30,60])
        for bad in ({"additions":"0"},{"payment_lines":'{"37":10}'},{"carry_to_estimated":"10"}):
            with self.assertRaises(ValueError):
                compute("DE PIT-RES",{**fields,**bad})

    def test_input_collisions(self):
        from taxora.entry_states import compute
        for bad in ('{"2":0,"2":1,"3":0}','{"2":NaN,"3":0}',"2=0,2=1,3=0"):
            with self.assertRaises(ValueError):
                compute("DE PIT-RES",{"reviewed":"1","filing_status":"1","federal_agi":"10000",
                                      "addition_lines":bad})
