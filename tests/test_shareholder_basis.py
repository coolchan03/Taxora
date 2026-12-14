import copy
import random
import unittest
from fractions import Fraction
from taxora.individual_payroll import digest, cents, usd, WorkpaperError
from taxora.shareholder_basis import calculate, SCHEMA, SCOPE, INCOME, LOSS, _loss_share

def amount(value,source):
    return {"amount":str(value),"source_id":source,"reviewed":True}

def fixture():
    q={"schema":SCHEMA,"tax_year":2025,"client_id":"synthetic-shareholder","issuer_id":"synthetic-scorp",
       "return_id":"synthetic-1040","revision_id":"rev1","scope":dict.fromkeys(SCOPE,True),
       "opening_year":2024,"opening_stock_basis":amount(1000,"prior-stock"),
       "capital_contributions":amount(0,"contribution-control"),
       "income":{k:amount(0,"k1-"+k) for k in INCOME},
       "distributions":amount(200,"k1-distributions"),"nondeductible_expenses":amount(100,"k1-nd"),
       "loan":{"note_id":"note1","opening_principal":amount(1000,"note-face-prior"),
               "opening_basis":amount(800,"note-basis-prior"),"new_principal":amount(0,"note-new"),
               "principal_repayments":amount(250,"note-principal-repaid"),"closing_principal":amount(750,"note-face-closing")},
       "loss_items":[{"loss_id":"ordinary","line":"35","activity_id":"business1","character_id":"ordinary",
                      "current":amount(1000,"k1-loss"),"carryin":amount(500,"prior-suspended")},
                     {"loss_id":"179","line":"41","activity_id":"business1","character_id":"section179",
                      "current":amount(500,"k1-179"),"carryin":amount(0,"prior-179")}],
       "controls":{"current_by_line":{k:amount(0,"control-current-"+k) for k in LOSS},
                   "prior_by_line":{k:amount(0,"control-prior-"+k) for k in LOSS},
                   "income_total":amount(0,"control-income"),"distributions":amount(0,"control-distribution"),
                   "nondeductible_expenses":amount(0,"control-nd"),"principal_repayments":amount(0,"control-repayments")}}
    return refresh(q)

def refresh(q):
    # Test-only independent controls populated from fixture modifications.
    controls=q["controls"]
    for line in LOSS:
        for target,field in (("current_by_line","current"),("prior_by_line","carryin")):
            controls[target][line]["amount"]=usd(sum(cents(i[field]["amount"]) for i in q["loss_items"] if i["line"]==line))
    controls["income_total"]["amount"]=usd(sum(cents(v["amount"]) for v in q["income"].values()))
    for key in ("distributions","nondeductible_expenses"):
        controls[key]["amount"]=q[key]["amount"]
    controls["principal_repayments"]["amount"]=q["loan"]["principal_repayments"]["amount"] if q["loan"] else "0.00"
    return q

def run(q=None):
    q=fixture() if q is None else q
    return calculate(q,digest(q))

class BasisTests(unittest.TestCase):
    def test_result_carries_2025_form_pin_and_discloses_instruction_revision(self):
        result = run()
        self.assertEqual(result["sources"]["form_sha256"],
                         "e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d")
        self.assertIn("December 2022", result["sources"]["instructions_revision_note"])

    def test_basis_loss_allocation_and_note_gain(self):
        r=run();p=r["part_i"];d=r["part_ii"];l=r["part_iii"]
        self.assertTrue(r["component_reconciled"])
        self.assertEqual([p[k] for k in ("5","7","10","11","15")],["1000.00","800.00","700.00","700.00","0.00"])
        self.assertEqual([d[k] for k in ("24","26","27","30","31","34")],["800.00","200.00","600.00","600.00","0.00","50.00"])
        self.assertEqual(l["35"],dict(zip("abcde",["1000.00","500.00","525.00","450.00","525.00"])))
        self.assertEqual(l["41"],dict(zip("abcde",["500.00","0.00","175.00","150.00","175.00"])))
        self.assertEqual(r["outputs"]["basis_allowed_losses"],"1300.00")
        self.assertEqual(r["outputs"]["basis_suspended_losses"],"700.00")
    def test_restore_reduced_basis_before_repayment(self):
        q=fixture();q["loss_items"]=[];q["income"]["3a"]["amount"]="1000"
        r=run(refresh(q))
        self.assertEqual(r["part_i"]["12"],"200.00");self.assertEqual(r["part_i"]["15"],"1500.00")
        self.assertEqual(r["part_ii"]["23"],"200.00");self.assertEqual(r["part_ii"]["26"],"250.00")
        self.assertEqual(r["part_ii"]["31"],"750.00");self.assertEqual(r["part_ii"]["34"],"0.00")
    def test_partial_restoration_net_of_carryin(self):
        q=fixture();q["loss_items"]=[q["loss_items"][0]]
        q["loss_items"][0]["current"]["amount"]="0";q["loss_items"][0]["carryin"]["amount"]="500"
        q["income"]["3a"]["amount"]="900"
        r=run(refresh(q));self.assertEqual(r["part_i"]["12"],"100.00")
        self.assertEqual(r["part_ii"]["34"],"25.00");self.assertEqual(r["part_ii"]["31"],"675.00")
    def test_distribution_does_not_use_debt_basis(self):
        q=fixture();q["distributions"]["amount"]="1500";q["loss_items"]=[];q["nondeductible_expenses"]["amount"]="0"
        r=run(refresh(q));self.assertEqual(r["outputs"]["nondividend_distribution_capital_gain_candidate"],"500.00")
        self.assertEqual(r["part_ii"]["31"],"600.00")
    def test_nondeductibles_reduce_stock_then_debt(self):
        q=fixture();q["nondeductible_expenses"]["amount"]="1000"
        r=run(refresh(q));self.assertEqual(r["part_i"]["10"],"0.00")
        self.assertEqual(r["part_ii"]["28"],"200.00");self.assertEqual(r["part_ii"]["30"],"400.00")
    def test_unabsorbed_nondeductibles_not_carried(self):
        q=fixture();q["nondeductible_expenses"]["amount"]="2000"
        r=run(refresh(q));self.assertEqual(r["outputs"]["unabsorbed_nondeductible_expenses_not_carried"],"600.00")
        self.assertEqual(r["outputs"]["basis_suspended_losses"],"2000.00")
    def test_no_loan(self):
        q=fixture();q["loan"]=None
        r=run(refresh(q));self.assertIsNone(r["part_ii"]);self.assertEqual(r["outputs"]["debt_basis_end"],"0.00")
        self.assertEqual(r["outputs"]["basis_allowed_losses"],"700.00")
    def test_new_note_with_partial_repayment(self):
        q=fixture();q["loan"]["opening_principal"]["amount"]="0";q["loan"]["opening_basis"]["amount"]="0"
        q["loan"]["new_principal"]["amount"]="1000"
        r=run(refresh(q));self.assertEqual(r["part_ii"]["26"],"250.00")
        self.assertEqual(r["part_ii"]["30"],"750.00");self.assertEqual(r["part_ii"]["34"],"0.00")
    def test_full_repayment_has_no_debt_for_losses(self):
        q=fixture();q["loan"]["principal_repayments"]["amount"]="1000";q["loan"]["closing_principal"]["amount"]="0"
        r=run(refresh(q));self.assertEqual(r["part_ii"]["34"],"200.00");self.assertEqual(r["part_ii"]["30"],"0.00")
    def test_positive_income_and_contribution_stock(self):
        q=fixture();q["loan"]=None;q["loss_items"]=[];q["capital_contributions"]["amount"]="100"
        q["income"]["3e"]["amount"]="300";q["income"]["3k"]["amount"]="50"
        r=run(refresh(q));self.assertEqual(r["part_i"]["15"],"1150.00")
    def test_all_printed_basis_increase_lines_flow_to_stock_and_debt_basis(self):
        q=fixture();q["loss_items"]=[];q["income"]["3j"]["amount"]="100"
        q["income"]["3l"]["amount"]="200";q["income"]["3m"]["amount"]="300"
        r=run(refresh(q));p=r["part_i"]
        self.assertEqual([p[k] for k in ("3j","3l","3m","4","5","12","15")],
                         ["100.00","200.00","300.00","600.00","1600.00","200.00","1100.00"])
        self.assertEqual(r["part_ii"]["23"],"200.00")
        self.assertEqual(r["controls"]["income_total"]["calculated"],"600.00")
    def test_mismatched_control_suppresses_outputs(self):
        q=fixture();q["controls"]["current_by_line"]["35"]["amount"]="999.99"
        r=run(q);self.assertFalse(r["component_reconciled"])
        self.assertIsNone(r["outputs"]);self.assertIsNone(r["part_i"]);self.assertIsNone(r["part_iii"])
        self.assertEqual(r["controls"]["7203.35.a"]["difference"],"0.01")
    def test_mismatched_closing_note_balance(self):
        q=fixture();q["loan"]["closing_principal"]["amount"]="749"
        r=run(q);self.assertFalse(r["component_reconciled"]);self.assertIsNone(r["outputs"])
    def test_missing_or_unreviewed(self):
        q=fixture();del q["controls"]["current_by_line"]["46"]
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["opening_stock_basis"]["reviewed"]=False
        with self.assertRaises(WorkpaperError):run(q)
    def test_unsupported_scope(self):
        for flag in SCOPE:
            q=fixture();q["scope"][flag]=False
            with self.subTest(flag=flag),self.assertRaises(WorkpaperError):run(q)
    def test_unsupported_foreign_tax_and_59e(self):
        for line in ("44","46"):
            q=fixture();q["controls"]["current_by_line"][line]["amount"]="1"
            with self.assertRaises(WorkpaperError):run(q)
    def test_duplicate_loss_ids(self):
        q=fixture();q["loss_items"].append(copy.deepcopy(q["loss_items"][0]))
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_conflicting_net_gain_and_loss(self):
        q=fixture();q["income"]["3a"]["amount"]="1"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_invalid_note(self):
        for key,value in (("opening_basis","1001"),("new_principal","1"),("principal_repayments","1001")):
            q=fixture();q["loan"][key]["amount"]=value
            with self.subTest(key=key),self.assertRaises(WorkpaperError):run(refresh(q))
    def test_invalid_amount_and_prior_year(self):
        for v in ("-1","1.005",True,None,1.2):
            q=fixture();q["opening_stock_basis"]["amount"]=v
            with self.subTest(v=v),self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["opening_year"]=2023
        with self.assertRaises(WorkpaperError):run(q)
    def test_digest_and_identity(self):
        q=fixture();h=digest(q);q["revision_id"]="rev2"
        with self.assertRaises(WorkpaperError):calculate(q,h)
        q["issuer_id"]="bad id"
        with self.assertRaises(WorkpaperError):run(q)
    def test_no_mutation_and_filing_gates(self):
        q=fixture();before=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,before);self.assertEqual(r,run(q))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_loss_allocator_conservation(self):
        rng=random.Random(1366)
        for _ in range(500):
            a={str(i):rng.randrange(100000) for i in range(1+rng.randrange(10))}
            n=rng.randrange(1000000);total=sum(a.values())
            b=_loss_share(n,a)
            self.assertEqual(sum(b.values()),min(n,total))
            self.assertTrue(all(0<=b[k]<=a[k] for k in a))
            if 0<n<total:self.assertTrue(all(abs(b[k]-Fraction(n*a[k],total))<1 for k in a))
