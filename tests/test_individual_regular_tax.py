import unittest,copy,json
from fractions import Fraction
from taxora.individual_regular_tax import *
from taxora.tax_table_2025 import TABLE,TABLE_SHA256
from taxora.individual_payroll import digest,cents,usd,WorkpaperError
from test_retirement_income_cli import retiree,inc_records
from test_individual_settlement import fixture as settlement_fixture
from taxora.individual_workpapers import SCHEMA

def cap(mode="none",qd="0",div=None,st="0",lt="0",net="0",seven="0"):
    return dict(mode=mode,source_document_id="capital:review",ordinary_dividends=qd if div is None else div,qualified_dividends=qd,
        schedule_d_7=st,schedule_d_15=lt,schedule_d_16=net,**{'1040_7a':seven},schedule_d_18="0",schedule_d_19="0",reviewed=True)
def item(category,amount,name=None):
    return dict(item_id=name or category,source_document_id="source:"+(name or category),category=category,qualified_amount=amount,reviewed=True)
def fixture(agi="60000",ded="0",s1a="0",capital=None,status="single",items=(),oldb="0",oldr="0",line13a="0",line15=None,line16="0"):
    before=cents(agi,True)-cents(ded)-cents(s1a)
    p=dict(schema="taxora/reviewed-qbi-opening/1",tax_year=2024,client_id="demo",revision_id="r0",filing_status=status,source_document_id="qbi:opening",
           business_loss=oldb,reit_ptp_loss=oldr,reviewed=True)
    q=dict(schema="taxora/reviewed-regular-tax/1",tax_year=2025,client_id="demo",revision_id="r1",filing_status=status,
          source_document_id="tax:review",prior_revision_id="r0",agi=agi,selected_deduction=ded,schedule1a=s1a,capital=capital or cap(),qbi_items=list(items),
          scope_reviewed=True,ordinary_tax_method_reviewed=True,qbi_complete_reviewed=True,
          controls=dict(source_document_id="tax:control",business_total=usd(sum(cents(x["qualified_amount"],True) for x in items if x["category"]=="business")),
             reit_ptp_total=usd(sum(cents(x["qualified_amount"],True) for x in items if x["category"]!="business")),
             income_before_qbi=usd(before),reviewed=True,**{"13a":line13a,"15":line15 if line15 is not None else usd(max(0,before-cents(line13a))),"16":line16}))
    return q,p
def pins(q,p):return {"tax":digest(q),"qbi_prior":digest(p)}
def calc(f):return calculate(*f,pins(*f))
def tax(t,s="single"):return usd(ordinary_tax(cents(t),s)[0])
def pref(t,q,g,s="single"):return preferential_tax(cents(t),cents(q),cents(g),s)

class Table(unittest.TestCase):
    def test_integrity(self):
        self.assertTrue(validate_table());self.assertEqual(len(TABLE),2062)
        self.assertEqual(TABLE_SHA256,"b25902514e7325d4c5e9f317aad4aaba75e086257576bc1f426894048abdb602")
    def test_modified_table_rejected(self):
        bad=((0,5,1,1,1,1),)+TABLE[1:]
        with self.assertRaises(WorkpaperError):validate_table(bad)
    def test_all_published_boundaries_and_independent_formula(self):
        for lo,hi,*values in TABLE:
            midpoint=Fraction(lo+hi,2)
            for s,v in zip(("single","mfj","mfs","hoh"),values):
                bottom=0;due=Fraction(0)
                for upper,p in zip((*BRACKETS[s],10**15),RATES):
                    due+=max(Fraction(0),min(midpoint,upper)-bottom)*Fraction(p,100)
                    bottom=upper
                    if midpoint<=upper:break
                rounded=(2*due.numerator+due.denominator)//(2*due.denominator)
                self.assertEqual(rounded,v)
                self.assertEqual(ordinary_tax(lo*100,s)[0],v*100)
                self.assertEqual(ordinary_tax(hi*100-1,s)[0],v*100)
    def test_irs_example(self):self.assertEqual(tax("25300","mfj"),"2562.00")
    def test_small_amounts(self):
        for t,v in (("0","0.00"),("4.99","0.00"),("5","1.00"),("14.99","1.00"),("15","2.00"),("25","4.00"),("75","9.00")):
            self.assertEqual(tax(t),v)
    def test_table_boundary(self):
        self.assertEqual(tax("99999.99"),"16909.00");self.assertEqual(tax("100000"),"16914.00")
        self.assertEqual(tax("100000","mfj"),"11828.00");self.assertEqual(tax("100000","hoh"),"15175.00")
    def test_worksheet_boundaries(self):
        for s,b in BRACKETS.items():
            for x in b:
                if x<100000:continue
                for amount in (x*100-1,x*100,x*100+1):
                    low=0;num=0
                    for upper,p in zip((*b,10**15),RATES):
                        high=upper*100;num+=max(0,min(amount,high)-low)*p;low=high
                        if amount<=high:break
                    self.assertEqual(ordinary_tax(amount,s)[0],(num+50)//100)
    def test_qss_equal_joint(self):
        for x in ("25300","99999","100000","200000","900000"):
            self.assertEqual(tax(x,"mfj"),tax(x,"qss"))
    def test_high_tax(self):self.assertEqual(tax("1000000"),"327020.25")

class Preferential(unittest.TestCase):
    def test_zero_rate(self):
        t,w=pref("40000","1000","39000");self.assertEqual(t,0);self.assertEqual(w["rate_buckets"]["zero"],"40000.00")
    def test_mixed_rates(self):
        t,w=pref("60000","2000","15000")
        self.assertEqual(usd(t),"6672.50")
        self.assertEqual(w["rate_buckets"],{"zero":"5350.00","fifteen":"11650.00","twenty":"0.00"})
    def test_all_gain_above_twenty_threshold(self):
        t,w=pref("700000","0","700000")
        self.assertEqual(w["rate_buckets"],{"zero":"48350.00","fifteen":"485050.00","twenty":"166600.00"})
        self.assertEqual(usd(t),"106077.50")
    def test_gains_exceed_ti(self):
        t,w=pref("10000","10000","10000");self.assertEqual(t,0)
        self.assertEqual(w["line_candidates"]["10"],"10000.00")
    def test_all_ordinary_ceiling(self):
        # Both amounts round to the same tax-table band; the table-only
        # candidate can be smaller when a tiny preferential amount is present.
        t,w=pref("60049","1","0")
        self.assertTrue(w["ordinary_tax_ceiling_used"]);self.assertEqual(usd(t),tax("60049"))
    def test_status_thresholds(self):
        for s in STATUS:
            t,w=pref(str(ZERO[s]),"0",str(ZERO[s]),s)
            self.assertEqual(t,0);self.assertEqual(w["rate_buckets"]["zero"],usd(ZERO[s]*100))
    def test_conservation_grid(self):
        for status in STATUS:
            for taxable in (0,1,100000,4835000,9999999,10000000,60000000,100000000):
                for qualified,net in ((0,0),(1,0),(200000,1000000),(0,90000000)):
                    amount,w=preferential_tax(taxable,qualified,net,status)
                    self.assertLessEqual(amount,ordinary_tax(taxable,status)[0])
                    if w["line_candidates"]:
                        b=sum(cents(v) for v in w["rate_buckets"].values())
                        self.assertEqual(b,min(taxable,qualified+net))
    def test_capital_loss_netting(self):
        q=cap("schedule_d","1000",st="-5000",lt="12000",net="7000",seven="7000")
        self.assertEqual(capital_amounts(q,"single"),(100000,100000,700000,700000))
    def test_short_gain_long_loss(self):
        q=cap("schedule_d",st="10000",lt="-4000",net="6000",seven="6000")
        self.assertEqual(capital_amounts(q,"single")[-1],0)
    def test_loss_limit(self):
        for s,n in (("single","-3000"),("mfs","-1500")):
            q=cap("schedule_d",st="-5000",lt="-4000",net="-9000",seven=n)
            self.assertEqual(capital_amounts(q,s)[-1],0)
    def test_distribution_only(self):
        self.assertEqual(capital_amounts(cap("distributions_only",seven="7000"),"single")[-1],700000)
    def test_bad_schedule_d(self):
        q=cap("schedule_d",st="1000",lt="1000",net="3000",seven="3000")
        with self.assertRaises(WorkpaperError):capital_amounts(q,"single")
    def test_special_rates(self):
        # Lines 18/19 are accepted up to the net capital gain and routed to the
        # Schedule D Tax Worksheet; more than the gain, or outside Schedule D, is refused.
        q=cap("schedule_d",lt="1000",net="1000",seven="1000");q["schedule_d_19"]="1"
        self.assertEqual(capital_amounts(q,"single")[-1],100000)
        q["schedule_d_19"]="1000.01"
        with self.assertRaises(WorkpaperError):capital_amounts(q,"single")
        q=cap("distributions_only",seven="7000");q["schedule_d_18"]="1"
        with self.assertRaises(WorkpaperError):capital_amounts(q,"single")

class QBI(unittest.TestCase):
    def test_simple(self):
        r=qbi_workpaper(10000000,0,0,6000000,0,0,0,"single",True)
        self.assertEqual(r["deduction"],"12000.00")
    def test_income_limit_qualified_gains(self):
        r=qbi_workpaper(6000000,200000,1500000,8000000,0,0,0,"single",True)
        self.assertEqual(r["deduction"],"8600.00")
    def test_business_carry(self):
        r=qbi_workpaper(10000000,0,0,1000000,500000,2000000,0,"single",True)
        self.assertEqual(r["deduction"],"1000.00");self.assertEqual(r["business_loss_carryout"],"10000.00")
        self.assertEqual(r["line_candidates"]["16"],"-10000.00");self.assertFalse(r["next_year_candidate"]["reviewed"])
    def test_reit_ptp_carry_separate(self):
        r=qbi_workpaper(10000000,0,0,2000000,-500000,0,100000,"single",True)
        self.assertEqual(r["deduction"],"4000.00");self.assertEqual(r["reit_ptp_loss_carryout"],"6000.00")
    def test_negative_ti(self):
        r=qbi_workpaper(-100,0,0,2000000,0,0,0,"single",True)
        self.assertEqual(r["deduction"],"0.00");self.assertEqual(r["line_candidates"]["11"],"-1.00")
    def test_threshold(self):
        for s in STATUS:
            n=39460000 if s=="mfj" else 19730000
            self.assertEqual(qbi_workpaper(n,0,0,100,0,0,0,s,True)["deduction"],"0.20")
            with self.assertRaises(WorkpaperError):qbi_workpaper(n+1,0,0,100,0,0,0,s,True)
    def test_no_qbi_high_ti(self):
        self.assertFalse(qbi_workpaper(100000000,0,0,0,0,0,0,"single",False)["required_candidate"])
    def test_fractional_cent_floor(self):
        self.assertEqual(qbi_workpaper(10000,0,0,9,9,0,0,"single",True)["deduction"],"0.02")

class Workpaper(unittest.TestCase):
    def reject(self,f):
        with self.assertRaises(WorkpaperError):calc(f)
    def test_regular_full(self):
        r=calc(fixture(agi="100000",line16="16914"))
        self.assertEqual(r["1040_line_candidates"]["16"],"16914.00");self.assertFalse(r["qbi"]["required_candidate"])
    def test_qbi_and_capital_full(self):
        c=cap("schedule_d","2000",st="-5000",lt="20000",net="15000",seven="15000")
        f=fixture(agi="100000",ded="15750",capital=c,items=[item("business","50000")],line13a="10000",line15="74250",line16=usd(pref("74250","2000","15000")[0]))
        r=calc(f);self.assertEqual(r["1040_line_candidates"]["13a"],"10000.00")
        self.assertEqual(r["1040_line_candidates"]["15"],"74250.00")
    def test_unrecaptured_1250_uses_schedule_d_tax_worksheet(self):
        # Taxable 90,000 single, qualified dividends 2,000, Schedule D 15/16 30,000, line 19 5,000.
        # Schedule D Tax Worksheet: line 30 27,000 at 15% = 4,050.00; line 44 Tax Table on 63,000
        # (single, 63,000-63,050) = 8,780; line 47 = 12,830.00 (i1040sd--2025.pdf pp. 15-16).
        c=cap("schedule_d","2000",lt="30000",net="30000",seven="30000");c["schedule_d_19"]="5000"
        r=calc(fixture(agi="105750",ded="15750",capital=c,line16="12830"))
        self.assertEqual(r["1040_line_candidates"]["16"],"12830.00")
        self.assertEqual(r["tax_worksheet"]["method"],"schedule_d_tax_worksheet")
    def test_no_tax_negative(self):self.assertEqual(calc(fixture(agi="-1000"))["1040_line_candidates"]["15"],"0.00")
    def test_bad_control(self):self.reject(fixture())
    def test_wrong_year(self):f=fixture(agi="0");f[0]["tax_year"]=2026;self.reject(f)
    def test_wrong_prior_client(self):f=fixture(agi="0");f[1]["client_id"]="other";self.reject(f)
    def test_wrong_prior_revision(self):f=fixture(agi="0");f[1]["revision_id"]="other";self.reject(f)
    def test_wrong_prior_status(self):f=fixture(agi="0");f[1]["filing_status"]="mfs";self.reject(f)
    def test_stale_digest(self):
        q,p=fixture(agi="0");h=pins(q,p);q["agi"]="1"
        with self.assertRaises(WorkpaperError):calculate(q,p,h)
    def test_wrong_special_scope(self):f=fixture(agi="0");f[0]["ordinary_tax_method_reviewed"]=False;self.reject(f)
    def test_qbi_not_reviewed(self):f=fixture(agi="0");f[0]["qbi_complete_reviewed"]=False;self.reject(f)
    def test_duplicate_item(self):
        x=item("business","1000");self.reject(fixture(agi="0",items=[x,x]))
    def test_wrong_qualified_dividends(self):self.reject(fixture(agi="0",capital=cap(qd="100",div="1")))
    def test_above_threshold_qbi(self):self.reject(fixture(agi="200000",items=[item("business","100")]))
    def test_no_mutation_and_flags(self):
        f=fixture(agi="100000",line16="16914");before=copy.deepcopy(f);r=calc(f)
        self.assertEqual(f,before);self.assertEqual(r,json.loads(json.dumps(r)))
        self.assertTrue(all(r[k] is False for k in ("can_finalize","can_file","can_efile")))

def chain_fixture():
    records=retiree()
    env=dict(schema=SCHEMA,tax_year=2025,workpaper="income-and-deductions",records=records,trusted={k:digest(v) for k,v in records.items()})
    # $20,030 taxable income, $500 qualified dividends, no net capital gain.
    due=usd(pref("20030","500","0")[0])
    q,p=fixture(agi="43780",ded="17750",s1a="6000",capital=cap(qd="500",div="1000"),line16=due)
    return dict(income_chain=env,tax=q,qbi_prior=p)
def chain_pins(r):return {k:digest(v) for k,v in r.items()}
class Composition(unittest.TestCase):
    def test_complete_income_deduction_tax_chain(self):
        r=chain_fixture();out=compose(r,chain_pins(r))
        self.assertEqual(out["1040_line_candidates"]["15"],"20030.00")
        self.assertEqual(out["1040_line_candidates"]["16"],"2105.00")
    def test_taxable_income_mismatch(self):
        r=chain_fixture();r["tax"]["agi"]="43781";r["tax"]["controls"]["income_before_qbi"]="20031";r["tax"]["controls"]["15"]="20031"
        with self.assertRaises(WorkpaperError):compose(r,chain_pins(r))
    def test_bad_qualified_dividend_source(self):
        r=chain_fixture();r["tax"]["capital"]["qualified_dividends"]="400"
        r["tax"]["controls"]["16"]=usd(pref("20030","400","0")[0])
        with self.assertRaises(WorkpaperError):compose(r,chain_pins(r))
    def test_wrong_client(self):
        r=chain_fixture();r["tax"]["client_id"]=r["qbi_prior"]["client_id"]="other"
        with self.assertRaises(WorkpaperError):compose(r,chain_pins(r))
    def test_nested_envelope_scope(self):
        r=chain_fixture();r["income_chain"]["workpaper"]="regular-tax"
        with self.assertRaises(WorkpaperError):compose(r,chain_pins(r))
    def test_stale_chain(self):
        r=chain_fixture();h=chain_pins(r);r["income_chain"]["records"]["deductions"]["agi"]="0"
        with self.assertRaises(WorkpaperError):compose(r,h)
    def settlement(self):
        r=chain_fixture();due=cents(r["tax"]["controls"]["16"])
        p=r["income_chain"]["records"]["payroll"]
        sc,si,_=settlement_fixture(p,values={"16":due,"25a":0,"25b":250000},penalty="0")
        doc="income:retirement-and-ss:"+digest(r["income_chain"])[:24]
        for row in si["items"]:
            if row["category"]=="25b":row["source_document_id"]=doc
        r.update(settlement_current=sc,settlement_inventory=si)
        return r
    def test_full_settlement_chain(self):
        r=self.settlement();o=compose(r,chain_pins(r),settle=True)
        self.assertEqual(o["1040_line_candidates"]["35a"],"395.00")
        self.assertFalse(o["can_file"])
    def test_settlement_without_bound_withholding(self):
        r=self.settlement()
        for row in r["settlement_inventory"]["items"]:
            if row["category"]=="25b":row["source_document_id"]="wrong:withholding"
        with self.assertRaises(WorkpaperError):compose(r,chain_pins(r),settle=True)
    def test_settlement_wrong_regular_tax(self):
        r=self.settlement();p=r["income_chain"]["records"]["payroll"]
        sc,si,_=settlement_fixture(p,values={"16":100000,"25a":0,"25b":250000})
        r.update(settlement_current=sc,settlement_inventory=si)
        with self.assertRaises(WorkpaperError):compose(r,chain_pins(r),settle=True)
