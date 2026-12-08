import copy
import json
import unittest
from taxora.corporate_workpapers import calculate, SCHEMA
from taxora.corporate_reconciliation import L_FIELDS, M_FIELDS, InputError, reconcile
from taxora.individual_payroll import WorkpaperError, digest
from taxora.diagnostics import DiagnosticError


def a(amount, ref="synthetic-source"):
    return {"amount": str(amount), "source_ref": ref}


def balance(values, assets, liabilities):
    return {"balances": {k: a(values.get(k, 0), "book-" + k) for k in sorted(L_FIELDS)},
            "book_total_assets": a(assets, "independent-asset-total"),
            "book_total_liabilities_equity": a(liabilities, "independent-equity-total")}


def adj(key, value, kind="permanent"):
    return {"allocation_id": key, "amount": a(value, key + "-source"), "difference": kind}


def move(key, value):
    return {"allocation_id": key, "amount": a(value, key + "-source")}


def fixture():
    # Independent controls: opening assets 125000; closing 180000.
    # Book profit 100000; tax adjustments +7000 +12000 +2000 -1000 -20000 = 0.
    # Closing retained earnings = 100000 + 100000 + 2500 - 40000 - 5000 - 2500 - 5000 = 150000.
    q = {"schema": SCHEMA, "tax_year": 2025, "jurisdiction": "US", "form": "1120",
         "client_id": "synthetic-corp", "return_id": "synthetic-return",
         "revision_id": "synthetic-revision", "scope_reviewed": True,
         "book_snapshot_ref": "synthetic-book", "applicability_ref": "synthetic-review",
         "mode": "standalone_m1",
         "opening": balance({"1": 100000, "10a": 30000, "10b": 5000, "16": 25000, "25": 100000},125000,125000),
         "closing": balance({"1": 150000, "10a": 40000, "10b": 10000, "16": 30000, "25": 150000},180000,180000),
         "book_net_income": a(100000, "book-pl"),
         "adjustments": {k: [] for k in M_FIELDS}, "return_line_28": a(100000, "return-28"),
         "return_item_d": a(180000, "return-assets"), "schedule_k_item_9": a(1000, "return-exempt"),
         "m3_part_i_line_11": None,
         "retained_earnings": {"scope_reviewed": True, "other_increases": [move("other-increase",2500)],
                              "distributions": {"cash":[move("cash",40000)], "stock":[move("stock",5000)],
                                                "property":[move("property",2500)]},
                              "other_decreases":[move("other-decrease",5000)]}}
    q["adjustments"].update({"2":[adj("tax",7000)], "5a":[adj("book-dep",12000,"temporary")],
        "5c":[adj("meals",2000)], "7interest":[adj("interest",1000)], "8a":[adj("tax-dep",20000,"temporary")]})
    return q


def run(q):
    return calculate(q, digest(q))


def codes(r):
    return {d["code"] for d in r["diagnostics"]}


class CorporateWorkpaperTests(unittest.TestCase):
    def test_balanced_complete_component(self):
        r = run(fixture())
        self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["schedule_l"]["opening"]["15"], "125000.00")
        self.assertEqual(r["schedule_l"]["closing"]["28"], "180000.00")
        self.assertEqual(r["schedule_m1"]["10"], "100000.00")
        self.assertEqual(r["schedule_m2"], {"1":"100000.00","2":"100000.00","3":"2500.00",
            "4":"202500.00","5a":"40000.00","5b":"5000.00","5c":"2500.00","6":"5000.00",
            "7":"52500.00","8":"150000.00"})
        self.assertEqual(r["difference_totals"]["permanent"], "8000.00")
        self.assertEqual(r["difference_totals"]["temporary"], "-8000.00")
        self.assertEqual(r["m2_itemization_required"], ["3","6"])
        self.assertEqual(r["m2_source_evidence"]["5a"][0]["amount"], "40000.00")
        self.assertEqual(codes(r), {"1120.RETURN_INCOMPLETE"})
        for gate in ("can_finalize","can_file","can_efile"):
            self.assertIs(r[gate], False)
        json.dumps(r, allow_nan=False)

    def test_m2_mismatch_blocks_without_plug(self):
        q = fixture()
        q["retained_earnings"]["distributions"]["cash"][0]["amount"]["amount"] = "39999.99"
        r = run(q)
        self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["schedule_m2"]["8"], "150000.01")
        self.assertEqual(next(d["difference"] for d in r["diagnostics"] if d["code"]=="M2_RETAINED_EARNINGS_MISMATCH"),"0.01")

    def test_l_and_m1_independent_controls(self):
        q = fixture()
        q["closing"]["balances"]["16"] = a(29000)
        q["return_line_28"] = a(100001)
        r = run(q)
        self.assertFalse(r["component_reconciled"])
        self.assertTrue({"L_UNBALANCED","L_BOOK_EQUITY_MISMATCH","M1_RETURN_MISMATCH"} <= codes(r))

    def test_unclassified_difference_blocks(self):
        q = fixture()
        q["adjustments"]["5c"][0]["difference"] = "unclassified"
        self.assertIn("M1_UNCLASSIFIED_DIFFERENCE", codes(run(q)))

    def test_m3_crosscheck(self):
        q = fixture()
        q["mode"] = "m1_with_m3_part_i"
        q["m3_part_i_line_11"] = a(100000)
        self.assertTrue(run(q)["component_reconciled"])
        q["m3_part_i_line_11"] = a(99999)
        self.assertIn("M1_M3_BOOK_INCOME_MISMATCH", codes(run(q)))

    def test_reject_wrong_scope_or_types(self):
        for field,value in (("tax_year",2024),("tax_year",True),("form","1120-S"),
                            ("jurisdiction","US-TX"),("scope_reviewed",False),("mode","m3_full"),
                            ("client_id","bad id")):
            q = fixture()
            q[field] = value
            with self.subTest(field=field,value=value), self.assertRaises(WorkpaperError):
                run(q)

    def test_refusal_carries_form_1120_diagnostic(self):
        q = fixture(); q["mode"] = "m3_full"
        with self.assertRaises(DiagnosticError) as ctx:
            run(q)
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1120")
        self.assertEqual(ctx.exception.diagnostic.line, "Schedule M-1")

    def test_shared_reconciliation_refusal_carries_diagnostic(self):
        with self.assertRaises(InputError) as ctx:
            reconcile(None)
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1120")
        self.assertEqual(ctx.exception.diagnostic.line, "Form 1120")

    def test_no_missing_or_unknown_fields(self):
        for field in ("retained_earnings","opening","return_id"):
            q = fixture()
            del q[field]
            with self.subTest(field=field), self.assertRaises(WorkpaperError):
                run(q)
        q = fixture()
        del q["closing"]["balances"]["6"]
        with self.assertRaises(WorkpaperError):
            run(q)

    def test_duplicate_allocation_rejected(self):
        q = fixture()
        q["retained_earnings"]["other_decreases"].append(q["retained_earnings"]["distributions"]["cash"][0])
        with self.assertRaises(WorkpaperError):
            run(q)
        q = fixture()
        q["adjustments"]["4"] = q["adjustments"]["2"]
        with self.assertRaises(WorkpaperError):
            run(q)

    def test_explicit_zeros_and_invalid_money(self):
        for value in (True, 1.0, None, "-1", "1.234", "NaN"):
            q = fixture()
            q["retained_earnings"]["other_increases"][0]["amount"]["amount"] = value
            with self.subTest(value=value), self.assertRaises(WorkpaperError):
                run(q)
        q = fixture()
        q["retained_earnings"]["other_increases"] = []
        r = run(q)
        self.assertEqual(r["schedule_m2"]["3"],"0.00")
        self.assertNotIn("3",r["m2_itemization_required"])

    def test_digest_binds_entire_request(self):
        q = fixture()
        h = digest(q)
        q["revision_id"] = "other"
        with self.assertRaises(WorkpaperError):
            calculate(q,h)

    def test_no_mutation_deterministic(self):
        q = fixture()
        snapshot = copy.deepcopy(q)
        self.assertEqual(run(q),run(q))
        self.assertEqual(q,snapshot)

    def test_contra_balance_negative_rejected(self):
        q = fixture()
        q["opening"]["balances"]["10b"] = a("-5000")
        with self.assertRaises(WorkpaperError):
            run(q)

    def test_deficit_book_loss(self):
        q = fixture()
        q["opening"] = balance({"1":50,"16":70,"25":-20},50,50)
        q["closing"] = balance({"1":50,"16":90,"25":-40},50,50)
        q["book_net_income"] = a(-20)
        q["return_item_d"] = a(50)
        q["return_line_28"] = a(-20)
        q["schedule_k_item_9"] = a(0)
        q["adjustments"] = {k: [] for k in M_FIELDS}
        q["retained_earnings"] = {"scope_reviewed":True,"other_increases":[],
            "distributions":{"cash":[],"stock":[],"property":[]},"other_decreases":[]}
        r = run(q)
        self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["schedule_m2"]["8"],"-40.00")
