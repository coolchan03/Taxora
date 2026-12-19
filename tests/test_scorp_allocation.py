"""Synthetic ownership, allocation, payment and evidence regressions."""
import copy
import json
import random
import unittest
from fractions import Fraction

from taxora.individual_payroll import WorkpaperError, cents, digest
from taxora.scorp_allocation import ALL_LINES, PRO_RATA, SCHEMA, SCOPE, calculate, _allocate, _allocate_dividends

def money(n, source):
    return {"amount": n, "source_id": source, "reviewed": True}

def period(a, b, holdings, source):
    return {"start": a, "end": b, "source_id": source, "reviewed": True,
            "outstanding_shares": sum(holdings.values()), "holdings": holdings}

def payment(i, owner, line, amount, when="2025-12-31"):
    return {"allocation_id": "allocation-" + i, "source_id": "bank-split-" + i,
            "date": when, "owner_id": owner, "line": line, "amount": amount, "reviewed": True}

def fixture():
    k = {line: money("0.00", "schedule-k-" + line) for line in ALL_LINES}
    for line, v in {"1":"365000.00", "4":"365.00", "5a":"1000.03", "5b":"875.01",
                    "7":"-365.00", "11":"730.00", "16c":"1095.00",
                    "16d":"3500.00", "16e":"400.00"}.items():
        k[line]["amount"] = v
    return {"schema": SCHEMA, "tax_year": 2025, "client_id": "demo-scorp",
            "return_id": "demo-1120s-2025", "revision_id": "rev-1",
            "scope": dict.fromkeys(SCOPE, True), "owner_ids": ["A","B","C"],
            "ownership_periods": [period("2025-01-01","2025-06-30",{"A":60,"B":40},"register-1"),
                                  period("2025-07-01","2025-12-31",{"B":40,"C":60},"register-2")],
            "schedule_k": k, "page1_line22": money("365000.00","independent-line22"),
            "actual_payments": [payment("1","A","16d","1000.00","2025-06-30"),
                                payment("2","C","16d","2500.00"),
                                payment("3","B","16e","400.00")],
            "unhandled_items": [{"item_id":"17V-QBI-statement","source_id":"qbi-review","reviewed":True}]}

def run(q=None):
    q = fixture() if q is None else q
    return calculate(q,digest(q))

def single_period(q, owners):
    q["owner_ids"] = list(owners)
    q["ownership_periods"] = [period("2025-01-01","2025-12-31",owners,"single-register")]
    q["actual_payments"] = []
    for line in ("16d","16e"):
        q["schedule_k"][line]["amount"] = "0.00"
    return q

class SCorpAllocationTests(unittest.TestCase):
    def test_ownership_transfer_exact_day_weighting(self):
        r=run(); o=r["owners"]
        self.assertEqual([o[x]["box_candidates"]["1"] for x in ("A","B","C")],
                         ["108600.00","146000.00","110400.00"])
        self.assertEqual(o["A"]["allocation_fraction"],{"numerator":543,"denominator":1825})
        self.assertEqual(o["A"]["last_allocation_day_shares"],0)
        self.assertEqual(o["C"]["first_allocation_day_shares"],0)
        self.assertEqual(sum(p["days"] for p in r["ownership_period_evidence"]),365)
    def test_actual_payments_not_pro_rata(self):
        o=run()["owners"]
        self.assertEqual([o[x]["box_candidates"]["16d"] for x in ("A","B","C")],
                         ["1000.00","0.00","2500.00"])
        self.assertEqual([o[x]["box_candidates"]["16e"] for x in ("A","B","C")],
                         ["0.00","400.00","0.00"])
        self.assertEqual(o["A"]["actual_payment_evidence"][0]["source_id"],"bank-split-1")
    def test_all_line_totals_conserve(self):
        q=fixture();r=run(q)
        for line in ALL_LINES:
            self.assertEqual(sum(cents(x["box_candidates"][line],signed=True) for x in r["owners"].values()),
                             cents(q["schedule_k"][line]["amount"],signed=True),line)
    def test_variable_total_shares_weighted_by_day(self):
        q=single_period(fixture(),{"A":1,"B":1})
        q["ownership_periods"]=[period("2025-01-01","2025-01-01",{"A":1},"first-day"),
                                period("2025-01-02","2025-12-31",{"A":1,"B":1},"issued")]
        o=run(q)["owners"]
        self.assertEqual(o["A"]["allocation_fraction"],{"numerator":183,"denominator":365})
        self.assertEqual(o["B"]["box_candidates"]["1"],"182000.00")
    def test_last_effective_allocation_day(self):
        q=single_period(fixture(),{"A":1,"B":1})
        q["ownership_periods"]=[period("2025-01-01","2025-12-30",{"A":1},"before"),
                                period("2025-12-31","2025-12-31",{"B":1},"effective")]
        self.assertEqual(run(q)["owners"]["B"]["box_candidates"]["1"],"1000.00")
    def test_signed_loss(self):
        q=fixture();q["schedule_k"]["1"]["amount"]="-365000.00";q["page1_line22"]["amount"]="-365000.00"
        self.assertEqual(run(q)["owners"]["A"]["box_candidates"]["1"],"-108600.00")
    def test_cent_tie_stable_under_input_order(self):
        q=single_period(fixture(),{"C":1,"B":1,"A":1})
        q["schedule_k"]["1"]["amount"]="0.01";q["page1_line22"]["amount"]="0.01"
        o=run(q)["owners"]
        self.assertEqual([o[x]["box_candidates"]["1"] for x in ("A","B","C")],["0.01","0.00","0.00"])
        q["owner_ids"].reverse()
        self.assertEqual(run(q)["owners"],o)
    def test_negative_cent_tie(self):
        self.assertEqual(_allocate(-1,{k:Fraction(1,3) for k in "ABC"}),{"A":-1,"B":0,"C":0})
    def test_dividend_subset_and_component_rounding(self):
        q=single_period(fixture(),{"A":1,"B":1,"C":1})
        q["schedule_k"]["5a"]["amount"]="0.02";q["schedule_k"]["5b"]["amount"]="0.01"
        o=run(q)["owners"]
        self.assertEqual(sum(cents(x["box_candidates"]["5a"]) for x in o.values()),2)
        self.assertEqual(sum(cents(x["box_candidates"]["5b"]) for x in o.values()),1)
        self.assertTrue(all(cents(x["box_candidates"]["5b"])<=cents(x["box_candidates"]["5a"]) for x in o.values()))
        self.assertEqual(o["A"]["rounding_difference_cents"]["5a"],{"numerator":1,"denominator":3})
    def test_nested_dividend_rounding_randomized(self):
        rng=random.Random(1366)
        for _ in range(2000):
            shares=[rng.randint(1,1000) for _ in range(rng.randint(2,12))]
            weights={str(i):Fraction(s,sum(shares)) for i,s in enumerate(shares)}
            ordinary=rng.randint(0,100000)
            qualified=rng.randint(0,ordinary)
            a,b=_allocate_dividends(ordinary,qualified,weights)
            self.assertEqual(sum(a.values()),ordinary)
            self.assertEqual(sum(b.values()),qualified)
            self.assertTrue(all(0<=b[o]<=a[o] for o in weights))
            self.assertTrue(all(abs(a[o]-ordinary*w)<1 and abs(b[o]-qualified*w)<1
                                for o,w in weights.items()))
    def test_randomized_conservation_and_rounding(self):
        rng=random.Random(1377)
        for _ in range(250):
            shares=[rng.randint(1,1000) for _ in range(rng.randint(2,10))]
            weights={str(i):Fraction(s,sum(shares)) for i,s in enumerate(shares)}
            amount=rng.randint(-10**10,10**10)
            allocations=_allocate(amount,weights)
            self.assertEqual(sum(allocations.values()),amount)
            self.assertTrue(all(abs(allocations[o]-amount*w)<1 for o,w in weights.items()))
    def test_unhandled_item_visible_and_never_filable(self):
        r=run()
        self.assertTrue(r["component_reconciled"])
        self.assertFalse(r["can_finalize"]);self.assertFalse(r["can_file"]);self.assertFalse(r["can_efile"])
        self.assertIn("SCORP.UNHANDLED_ITEMS",{d["code"] for d in r["diagnostics"]})
        self.assertIn("1120-S.RETURN_INCOMPLETE",{d["code"] for d in r["diagnostics"]})
    def test_independent_line22_mismatch(self):
        q=fixture();q["page1_line22"]["amount"]="364999.99"
        r=run(q);self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["1120-S.22/K.1"]["difference"],"0.01")
    def test_new_schedule_k_lines_allocate_by_ownership(self):
        q = fixture()
        for line, value in (("8b", "-365.00"), ("8c", "730.00"), ("15a", "1095.00"), ("17a", "400.00")):
            q["schedule_k"][line]["amount"] = value
        r = run(q)
        o = r["owners"]
        self.assertEqual([o[x]["box_candidates"]["8b"] for x in ("A", "B", "C")],
                         ["-108.60", "-146.00", "-110.40"])
        self.assertEqual([o[x]["box_candidates"]["17a"] for x in ("A", "B", "C")],
                         ["119.01", "160.00", "120.99"])
        for line in ("8b", "8c", "15a", "17a"):
            self.assertEqual(sum(cents(x["box_candidates"][line], signed=True) for x in o.values()),
                             cents(q["schedule_k"][line]["amount"], signed=True), line)

    def test_actual_payment_mismatch(self):
        q=fixture();q["actual_payments"].pop()
        r=run(q);self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["K.16e"]["difference"],"-400.00")
    def test_missing_reviewed_line(self):
        q=fixture();del q["schedule_k"]["11"]
        with self.assertRaises(WorkpaperError):run(q)
    def test_unreviewed_scope(self):
        for flag in SCOPE:
            q=fixture();q["scope"][flag]=False
            with self.subTest(flag=flag),self.assertRaises(WorkpaperError):run(q)
    def test_missing_period_and_gap(self):
        q=fixture();q["ownership_periods"].pop()
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["ownership_periods"][1]["start"]="2025-07-02"
        with self.assertRaises(WorkpaperError):run(q)
    def test_overlap_and_reversed_period(self):
        q=fixture();q["ownership_periods"][1]["start"]="2025-06-30"
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["ownership_periods"][0]["end"]="2025-01-01";q["ownership_periods"][0]["start"]="2025-01-02"
        with self.assertRaises(WorkpaperError):run(q)
    def test_daily_share_control(self):
        q=fixture();q["ownership_periods"][0]["outstanding_shares"]=99
        with self.assertRaises(WorkpaperError):run(q)
    def test_fractional_and_boolean_shares(self):
        for bad in (1.5,True,0,-1,"60"):
            q=fixture();q["ownership_periods"][0]["holdings"]["A"]=bad
            with self.subTest(bad=bad),self.assertRaises(WorkpaperError):run(q)
    def test_unknown_and_unallocated_owners(self):
        q=fixture();q["ownership_periods"][0]["holdings"]["Z"]=1
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["owner_ids"].append("Z")
        with self.assertRaises(WorkpaperError):run(q)
    def test_duplicate_owner(self):
        q=fixture();q["owner_ids"].append("A")
        with self.assertRaises(WorkpaperError):run(q)
    def test_duplicate_payment_id_and_source(self):
        for key in ("allocation_id","source_id"):
            q=fixture();q["actual_payments"][1][key]=q["actual_payments"][0][key]
            with self.subTest(key=key),self.assertRaises(WorkpaperError):run(q)
    def test_unknown_or_invalid_payment(self):
        for key,bad in (("owner_id","Z"),("line","16a"),("date","2024-12-31"),("amount","0"),("amount","-1"),("reviewed",False)):
            q=fixture();q["actual_payments"][0][key]=bad
            with self.subTest(key=key,bad=bad),self.assertRaises(WorkpaperError):run(q)
    def test_qualified_dividends_exceed_ordinary(self):
        q=fixture();q["schedule_k"]["5b"]["amount"]="1001"
        with self.assertRaises(WorkpaperError):run(q)
    def test_unreviewed_source_amount(self):
        q=fixture();q["schedule_k"]["1"]["reviewed"]=False
        with self.assertRaises(WorkpaperError):run(q)
    def test_other_year_wrong_schema_and_stale_digest(self):
        q=fixture();q["tax_year"]=2024
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["schema"]="other"
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();old=digest(q);q["revision_id"]="rev-2"
        with self.assertRaises(WorkpaperError):calculate(q,old)
    def test_reject_unsupported_or_duplicate_item_alias(self):
        q=fixture();q["unhandled_items"].append(copy.deepcopy(q["unhandled_items"][0]))
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["unhandled_items"][0]["item_id"]="1"
        with self.assertRaises(WorkpaperError):run(q)
    def test_no_mutation_and_json_safe(self):
        q=fixture();old=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,old);self.assertEqual(r,run(q))
        self.assertEqual(json.loads(json.dumps(r,allow_nan=False)),r)

if __name__=="__main__":
    unittest.main()
