"""Synthetic calculation controls for review-only federal links."""
import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora.form1120_return import build
from taxora.form1120_chain import compute
from taxora.individual_payroll import digest
from taxora.review_return import review
from tests.test_form1120_return import tiny, with_2220
from tests.test_form1120_schedule_k import with_k


def sample(name):
    return json.loads((Path(__file__).resolve().parents[1] / "examples" / (name + ".json")).read_text())


def history(*pairs):
    return {"ordinary_calendar_year":True, "reviewed":True,
            "vintages":[{"origin_year":y, "amount":str(a)} for y,a in pairs]}


def company():
    return sample("1120-books-2025")


def synthetic(q):
    # This is only for synthetic test data. Live review requires an independent digest.
    return review(q, expected_digest=digest(q))


class LossYears(unittest.TestCase):
    def page(self, *years, **updates):
        raw = tiny()["page1"]
        raw.update(nol_deduction=None, nol_history=history(*years))
        raw.update(updates)
        return compute(**raw)

    def test_oldest_first(self):
        result = self.page((2020,20000),(2004,1000),(2005,35000),(2016,1000))
        h = result["nol"]["history"]
        self.assertEqual([r["used"] for r in h["ledger"]], [0,20000,0,0])
        self.assertEqual(h["expired"],16000)
        self.assertEqual(result["nol"]["pre2018_carryover_out"],1000)
        self.assertEqual(h["opening_2026"], history((2016,"1000.00"),(2020,"20000.00"))["vintages"])

    def test_mixed_buckets(self):
        r = self.page((2017,5000),(2018,11000),(2022,8000))
        self.assertEqual([r[k] for k in ("28","29a","30","31")],[20000,17000,3000,630])
        self.assertEqual([x["closing"] for x in r["nol"]["history"]["ledger"]],[0,0,7000])

    def test_current_loss(self):
        r = self.page((2019,100),other_deductions="52500.01")
        self.assertEqual(r["nol"]["history"]["generated_candidate"],D("1000.01"))
        self.assertEqual(r["nol"]["post2017_carryover_out"],D("1100.01"))
        self.assertEqual(r["29a"],0)

    def test_calendar_gates(self):
        for change in ({"tax_year":2026},{"tax_year":2024},{"special_deductions":"1"},
                       {"nol_history":history((2020,1),(2020,2))},{"nol_history":history((2025,1))},
                       {"nol_history":dict(history(),reviewed=False)},{"nol_history":history((2020,-5))},
                       {"pre2018_nol_carryover":"5"},{"post2017_nol_carryover":"10000"},
                       {"nol_deduction":"0"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.page((2020,100),**change)

    def test_schedule_k_uses_eligible_opening_before_deduction(self):
        q = with_k(**{"12":"30000"})
        q["page1"].update(nol_deduction=None,nol_history=history((2004,1),(2019,30000)))
        self.assertEqual(build(q)["page1"]["29a"],16000)
        for wrong in ("30001","14000","16000"):
            q["schedule_k"]["12"] = wrong
            with self.assertRaises(ValueError):
                build(q)

    def test_conservation(self):
        for income in (-1000,0,1,935,18000,20000,100000):
            for early in (0,1,5000,20000):
                years = [(2004,19),(2005,500),(2018,3800),(2024,975)]
                if early:
                    years.append((2017,early))
                r = self.page(*years, gross_receipts=str(180000+income))
                h = r["nol"]["history"]
                self.assertEqual(sum(x["used"] for x in h["ledger"]),r["29a"])
                for row in h["ledger"]:
                    self.assertEqual(row["opening"],row["used"]+row["expired"]+row["closing"])
                self.assertEqual(sum(D(x["amount"]) for x in h["opening_2026"]),
                                 r["nol"]["pre2018_carryover_out"]+r["nol"]["post2017_carryover_out"])


class Settlement(unittest.TestCase):
    def test_penalty_crosses_zero(self):
        for amount, owed, refund in (("0",0,100),("99.99",0,D(".01")),("100",0,0),("100.01",D(".01"),0)):
            q = tiny()
            q["page1"]["payments"]="4300"
            q.update(estimated_tax_penalty=amount,credit_to_next_year="0")
            full = build(q)["page1"]
            direct = compute(**q["page1"],estimated_tax_penalty=amount,credit_to_next_year="0")
            for k in ("33","34","35","36","37a","37b"):
                self.assertEqual(full[k],direct[k])
            self.assertEqual([full[k] for k in ("35","36","37b")],[owed,refund,refund])

    def test_penalty_and_1062(self):
        r=compute(**dict(tiny()["page1"],payments="5100"),section1062_installment="500",
                  estimated_tax_penalty="50",credit_to_next_year="100")
        self.assertEqual([r[k] for k in ("36","37a","37b")],[350,100,250])

    def test_missing_election_kept_blank(self):
        self.assertNotIn("37b",compute(**dict(tiny()["page1"],payments="6000")))

    def test_invalid_amounts_and_duplicate_sources(self):
        for change in ({"credit_to_next_year":"1"},{"credit_to_next_year":"-1"},
                       {"estimated_tax_penalty":"-0.01"},{"payments":"-1"}):
            with self.assertRaises(ValueError):
                compute(**dict(tiny()["page1"],**change))
        for field in ("estimated_tax_penalty","credit_to_next_year","form_2220"):
            q=with_2220()
            q["page1"][field]="0"
            with self.assertRaises(ValueError):
                build(q)

    def test_computed_2220_counted_once(self):
        q=with_2220()
        r=build(q)["page1"]
        self.assertEqual(r["35"],D("23.93"))
        self.assertEqual(r["34"],r["35"])


class BookChecks(unittest.TestCase):
    def test_controls(self):
        r=synthetic(company())
        self.assertTrue(r["controls_reconciled"])
        self.assertEqual(r["books"]["schedule_m1"]["10"],"100000.00")
        self.assertEqual([r["page"][k] for k in ("28","29a","30","31","34","36","37a","37b")],
                         [100000,85000,15000,3150,30,1820,1000,820])
        self.assertFalse(r["can_finalize"] or r["can_file"] or r["can_efile"])

    def test_book_mismatch_remains_visible(self):
        q=company()
        q["allocations"][0]["amount"]="722001"
        r=synthetic(q)
        self.assertEqual(r["status"],"blocked")
        self.assertEqual(r["controls"]["PAGE_M1"]["difference"],1)
        self.assertEqual(r["books"]["schedule_m1"]["10"],"100000.00")

    def test_split_allocation(self):
        q=company()
        first=q["allocations"][0]
        first["amount"]="722000.01"
        q["allocations"].append(dict(first,id="other",amount="1"))
        self.assertEqual(synthetic(q)["controls"]["PAGE_BOOK"]["difference"],D("1.01"))

    def test_integrity(self):
        q=company()
        for bad in (dict(q,revision_id="other"),dict(q,books_digest="bad"),
                    dict(q,allocations=q["allocations"][1:]),dict(q,allocations=q["allocations"]*2),
                    dict(q,page=dict(q["page"],gross_receipts="1")),dict(q,page=dict(q["page"],typo="0")),
                    dict(q,form_2220={})):
            with self.assertRaises(ValueError):
                synthetic(bad)
        with self.assertRaises(ValueError):
            review(q,expected_digest="altered")

    def test_unreviewed_penalty_or_refund(self):
        for name in ("estimated_tax_penalty","credit_to_next_year"):
            q=company()
            del q["page"][name]
            self.assertEqual(synthetic(q)["status"],"blocked")

    def test_payment_worksheet(self):
        q=company()
        payment=with_2220()
        q["form_2220"]=payment["form_2220"]
        q["page"].update(payments="4200",schedule_j_inputs=payment["page1"]["schedule_j_inputs"])
        del q["page"]["estimated_tax_penalty"], q["page"]["credit_to_next_year"]
        r=synthetic(q)
        self.assertEqual(r["page"]["34"],r["form_2220"]["penalty"])
        q["form_2220"]["payments"][0]["amount"]="999"
        with self.assertRaises(ValueError):
            synthetic(q)


class CapitalLinks(unittest.TestCase):
    def test_prior_years(self):
        for year in (2025,2026):
            q=sample("capital-roll-2026")
            q["tax_year"]=year
            fed=q["federal"]
            old=fed["prior_capital"]["inputs"]
            old["tax_year"]=year-1
            if year==2025:
                old["lines"]["12e"]="14600"
                fed["lines"]["12e"]="15750"
            r=review(q)
            t=r["federal"]["trace"]
            self.assertEqual(t["capital_loss_carryover"]["carryover"],{"line6":"2000.00","line14":"4000.00"})
            self.assertEqual(t["schedule_d"]["lines"]["16"],"-6000.00")
            self.assertEqual(r["federal"]["form1040"]["7a"],"-3000.00")
            self.assertEqual(r["status"],"blocked" if year==2026 else "review")

    def test_negative_taxable_income(self):
        q=sample("capital-roll-2026")
        q["federal"]["prior_capital"]["inputs"]["lines"]["1z"]="16000"
        w=review(q)["federal"]["trace"]["capital_loss_carryover"]
        self.assertEqual(w["lines"]["1"],"-2750.00")
        self.assertEqual(w["lines"]["4"],"250.00")
        self.assertEqual(w["carryover"]["line6"],"4750.00")

    def test_changed_filer_or_source(self):
        for key,value in (("filing_status","mfj"),("tax_year",2024),("capital",None),("prior_capital",{})):
            q=sample("capital-roll-2026")
            q["federal"]["prior_capital"]["inputs"][key]=value
            with self.assertRaises(ValueError):
                review(q)

    def test_duplicate_sources(self):
        for line in ("line4","line11"):
            q=sample("capital-roll-2026")
            q["federal"]["capital"]={"schedule_d":{line:"1"},line+"_other":"5"}
            with self.assertRaises(ValueError):
                review(q)
        for field in ("carryover","prior_year"):
            q=sample("capital-roll-2026")
            q["federal"]["capital"]={"schedule_d":{field:{}}}
            with self.assertRaises(ValueError):
                review(q)


class PrintReview(unittest.TestCase):
    def test_workpaper_integrity(self):
        from taxora.form1040_print_2026 import _loss_page
        from taxora.print_set import PrintSetError
        trace = review(sample("capital-roll-2026"))["federal"]["trace"]
        text = _loss_page(trace).extract_text()
        self.assertIn("2,000.00", text)
        self.assertIn("4,000.00", text)
        trace["capital_loss_carryover"]["lines"]["8"] = "1.00"
        with self.assertRaises(PrintSetError):
            _loss_page(trace)

    def test_printed_carryover(self):
        from taxora import print_2026
        from taxora.form1040_print_2026 import build as render
        from io import BytesIO
        from pypdf import PdfReader
        if not all(print_2026.printable(form) for form in ("1040","1040sd")):
            self.skipTest("Official templates unavailable")
        result = review(sample("capital-roll-2026"))["federal"]
        pdf, meta = render(result, print_2026.REFERENCE_DIR)
        pages = PdfReader(BytesIO(pdf)).pages
        self.assertEqual(meta["workpapers"][0]["page"],len(pages))
        self.assertIn("NOT FOR FILING",pages[-1].extract_text())
        self.assertIn("-6000.00",pages[-2].extract_text())
