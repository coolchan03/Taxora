import unittest,copy
from taxora.optional_sales_tax import calculate,calculate_with_schedule_a,review_record,table_value,PACKAGE,PACKAGE_DIGEST,digest,WorkpaperError
from test_individual_schedule_a import fixture as schedule_a_fixture,expense

def period(p="2",start="2025-01-01",end="2025-12-31",doc="rate1"):
    return dict(source_document_id=doc,start=start,end=end,percent=p,reviewed=True)
def item(kind="motor_vehicle",actual="3000",allowed="2500",refund="100"):
    return dict(source_document_id="purchase1",kind=kind,actual_tax=actual,qualifying_tax_after_rate_limit=allowed,
                current_year_refund=refund,reviewed=True)
def fixture(state="TX",locality="texas_general",agi="100000",family=1,rates=None,status="single",items=None):
    items=items or []
    from taxora.individual_payroll import cents,usd
    return dict(schema="taxora/reviewed-optional-sales-tax/1",tax_year=2025,client_id="c1",revision_id="r1",workpaper_id="sales:worksheet",
        filing_status=status,state=state,locality_class=locality,family_size=family,agi=agi,nontaxable_income=[],
        local_rates=rates if rates is not None else [period()],specified_items=items,scope_reviewed=True,
        controls=dict(source_document_id="control1",nontaxable_total="0",specified_net_total=usd(sum(cents(r["qualifying_tax_after_rate_limit"])-cents(r["current_year_refund"]) for r in items)),reviewed=True))
def run(q):return calculate(q,digest(q))
class Tables(unittest.TestCase):
    def test_review_record(self):
        q=fixture()
        result=review_record({"questionnaire":q,"source_digest":digest(q)})
        self.assertTrue(result["sales_tax_election_candidate"])
    def test_review_record_rejects_extra_fields(self):
        q=fixture()
        with self.assertRaises(WorkpaperError):
            review_record({"questionnaire":q,"source_digest":digest(q),"extra":True})
    def test_dimensions_and_positive_cells(self):
        for t in PACKAGE["tables"].values():
            self.assertEqual(len(t),19)
            self.assertTrue(all(len(r)==6 and all(type(n) is int and n>0 for n in r) for r in t))
    def test_boundaries_all_tables(self):
        for k,t in PACKAGE["tables"].items():
            for i,lo in enumerate(PACKAGE["lower_income_dollars"]):
                for fam in range(1,8):
                    with self.subTest(table=k,index=i,family=fam):
                        self.assertEqual(table_value(k,lo*100,fam),(t[i][min(fam,6)-1]*100,i))
                        if i:self.assertEqual(table_value(k,lo*100-1,fam),(t[i-1][min(fam,6)-1]*100,i-1))
    def test_published_cells(self):
        for k,i,fam,v in (("TX",0,1,388),("TX",9,2,1084),("TX",18,6,2440),
          ("MS",0,6,1051),("MS",9,1,1353),("MS",18,6,3718),
          ("LA",0,1,313),("LA",9,1,762),("LA",18,6,1918),
          ("A",0,1,56),("B",9,1,155),("C",9,1,195),("C",18,6,512)):
            self.assertEqual(table_value(k,PACKAGE["lower_income_dollars"][i]*100,fam)[0],100*v)
    def test_texas_rate_ratio(self):
        r=run(fixture());self.assertEqual(r["lines"]["1"],"931.00")
        self.assertEqual(r["lines"]["5"],"0.320000")
        self.assertEqual(r["schedule_a_line5a_candidate"],"1228.92")
    def test_jackson_local_table(self):
        r=run(fixture("MS","jackson",rates=[period("1")]))
        self.assertEqual(r["local_table"],"C")
        self.assertEqual(r["schedule_a_line5a_candidate"],"1548.00")
    def test_tupelo(self):
        r=run(fixture("MS","tupelo",rates=[period("0.25")]))
        self.assertEqual(r["local_table"],"A");self.assertEqual(r["schedule_a_line5a_candidate"],"1386.00")
    def test_mississippi_no_local(self):
        r=run(fixture("MS","other_mississippi",rates=[period("0")]))
        self.assertEqual(r["schedule_a_line5a_candidate"],"1353.00")
    def test_louisiana_three_local_tables(self):
        for loc,key,expected in (("other_louisiana","A","1356.00"),("east_baton_rouge","B","1459.50"),("orleans","C","1639.50")):
            r=run(fixture("LA",loc,rates=[period("4.5")]))
            self.assertEqual(r["local_table"],key);self.assertEqual(r["schedule_a_line5a_candidate"],expected)
    def test_local_rate_change(self):
        q=fixture("MS","jackson",rates=[period("1","2025-01-01","2025-09-30","p1"),period("1.75","2025-10-01","2025-12-31","p2")])
        r=run(q);self.assertEqual(r["lines"]["3"],"1.189041")
        self.assertEqual(r["lines"]["6"],"231.86")
    def test_income_includes_nontaxable(self):
        q=fixture(agi="95000",rates=[period("0")])
        q["nontaxable_income"]=[dict(source_document_id="n1",kind="tax_exempt_interest",amount="5000",reviewed=True)]
        q["controls"]["nontaxable_total"]="5000"
        r=run(q);self.assertEqual(r["table_income"],"100000.00");self.assertEqual(r["lines"]["1"],"931.00")
    def test_specified_items(self):
        r=run(fixture(items=[item()]))
        self.assertEqual(r["lines"]["7"],"2400.00")
        self.assertEqual(r["schedule_a_line5a_candidate"],"3628.92")
    def test_joint_family(self):
        self.assertEqual(run(fixture(family=2,status="mfj",rates=[period("0")]))["lines"]["1"],"1084.00")
    def test_over_five(self):
        self.assertEqual(run(fixture(family=7,rates=[period("0")]))["lines"]["1"],"1428.00")
    def test_mfs_supported_reviewed(self):
        self.assertEqual(run(fixture(status="mfs",rates=[period("0")]))["lines"]["1"],"931.00")
    def test_no_post(self):
        q=fixture();b=copy.deepcopy(q);r=run(q);self.assertEqual(q,b)
        self.assertFalse(r["can_finalize"]);self.assertFalse(r["can_efile"])
        self.assertEqual(r["table_digest"],PACKAGE_DIGEST)

class Guards(unittest.TestCase):
    def reject(self,q):
        with self.assertRaises(WorkpaperError):run(q)
    def test_wrong_year(self):q=fixture();q["tax_year"]=2026;self.reject(q)
    def test_bad_state(self):self.reject(fixture("CA"))
    def test_bad_locality(self):self.reject(fixture("MS","unknown"))
    def test_joint_needs_two(self):self.reject(fixture(status="mfj"))
    def test_bad_family(self):self.reject(fixture(family=True))
    def test_no_period(self):self.reject(fixture(rates=[]))
    def test_gap(self):self.reject(fixture(rates=[period(start="2025-01-02")]))
    def test_overlap(self):self.reject(fixture(rates=[period("1","2025-01-01","2025-07-01","a"),period("2","2025-07-01","2025-12-31","b")]))
    def test_wrong_rate_year(self):self.reject(fixture(rates=[period(start="2024-01-01")]))
    def test_bad_rate(self):self.reject(fixture(rates=[period("2%")]))
    def test_unreviewed_rate(self):q=fixture();q["local_rates"][0]["reviewed"]=False;self.reject(q)
    def test_bad_item(self):self.reject(fixture(items=[item("clothing")]))
    def test_bad_item_limit(self):self.reject(fixture(items=[item(actual="3000",allowed="4000")]))
    def test_bad_control(self):q=fixture();q["controls"]["nontaxable_total"]="1";self.reject(q)
    def test_duplicate_source(self):
        q=fixture();q["controls"]["source_document_id"]="rate1";self.reject(q)
    def test_stale_digest(self):
        q=fixture();h=digest(q);q["agi"]="0"
        with self.assertRaises(WorkpaperError):calculate(q,h)

class Bridge(unittest.TestCase):
    def bound(self,value="1228.92",doc="sales:worksheet",election="sales_table"):
        q=fixture()
        a,p=schedule_a_fixture(expenses=[expense("sales_table",value,doc=doc),expense("real_estate","5000")],election=election)
        return q,a,p
    def call(self,t):
        q,a,p=t;return calculate_with_schedule_a(q,a,p,dict(sales=digest(q),current=digest(a),prior=digest(p)))
    def test_bound(self):
        r=self.call(self.bound());self.assertEqual(r["schedule_a"]["line_candidates"]["5e"],"6228.92")
    def test_wrong_value(self):
        with self.assertRaises(WorkpaperError):self.call(self.bound("1228.91"))
    def test_wrong_document(self):
        with self.assertRaises(WorkpaperError):self.call(self.bound(doc="fake"))
    def test_wrong_election(self):
        with self.assertRaises(WorkpaperError):self.call(self.bound(election="state_income"))
    def test_identity(self):
        t=self.bound();t[0]["client_id"]="different"
        with self.assertRaises(WorkpaperError):self.call(t)
