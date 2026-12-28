"""Synthetic end-to-end review controls and deliberate source mismatches."""
from decimal import Decimal as D
from io import BytesIO
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
from pypdf import PdfReader
from taxora.review_return import review
from taxora.supplement_review import FORMS, review_pdf


def load(form):
    path = Path(__file__).resolve().parents[1] / "examples" / "v6" / (form + ".json")
    return json.loads(path.read_text(encoding="utf-8"))


@patch.dict(os.environ, {"TAXORA_STATES": "1"})
class SupplementTests(unittest.TestCase):
    def check_result(self, form, section, line, target):
        q = load(form)
        result = review(q)
        self.assertEqual(q, load(form))
        self.assertFalse(any(result[key] for key in ("can_file","can_efile","can_finalize")))
        self.assertEqual(result["workpaper"][section][line], D(target))
        page = PdfReader(BytesIO(review_pdf(result))).pages[0].extract_text()
        self.assertIn("NOT FOR FILING", page)
        self.assertIn(form, page)

    def test_fiduciary(self):
        self.check_result("1041-interest","1041","23",4900)

    def test_estate(self):
        self.check_result("706-base","II","5",1030000)

    def test_nonprofit(self):
        self.check_result("990-controls","I","19",50500)

    def test_foreign(self):
        self.check_result("1065-K2-K3","K-3 II.1.6 passive","owner-a",300)

    def test_limitation(self):
        self.check_result("1116-limit","1116 III","24",560)

    def test_st_louis(self):
        self.check_result("MO-STL-E1","St Louis E-1","12",50)

    def test_refund(self):
        q = load("MO-STL-E1")
        q["inputs"]["w2"]["A"]["box19"] = 500
        self.assertEqual(review(q)["workpaper"]["St Louis E-1"]["13"], 70)

    def test_agreements(self):
        for state in ("IN","NJ","MD","VA","WV","OH"):
            q = load("PA-reciprocal")
            q["inputs"]["work_state"] = state
            result = review(q)
            self.assertEqual(result["workpaper"]["work state covered compensation"], 0)
            self.assertIn(b"%PDF", review_pdf(result))

    def test_limit_cap(self):
        q = load("1116-limit")
        q["inputs"].update({"15":60000,"14":125})
        r = review(q)["workpaper"]["1116 III"]
        self.assertEqual((r["19"],r["24"]), (1,125))

    def test_dni_cap(self):
        q = load("1041-interest")
        q["inputs"].update(required=14000, beneficiaries={"a":11000})
        self.assertEqual(review(q)["workpaper"]["Schedule B"]["15"], 11000)

    def test_scope(self):
        for form in FORMS.keys() - {"K23-portfolio","1041-ordinary","706-tax","1116-combined","wage-agreements"}:
            for change in ({"tax_year":2026},{"reviewed_scope":1},{"extra":1}):
                with self.subTest(form=form,change=change), self.assertRaises(ValueError):
                    review({**load(form),**change})

    def test_mismatches(self):
        for form, changes in [
            ("1041-interest",dict(beneficiaries={"a":5999})),
            ("990-controls",dict(opening_net=99)),
            ("990-controls",dict(VIII12=99)),
            ("990-controls",dict(IX25=dict(A=70000,B=50000,C=15000,D=4999))),
            ("706-base",dict(death_taxes=1000000)),
            ("1116-limit",{"18":0}), ("1116-limit",{"15":-1}),
            ("1065-K2-K3",dict(K2_interest=499)),
            ("1065-K2-K3",dict(allocation_digest="0"*64)),
            ("1065-K2-K3",dict(K3_interest={"owner-a":99,"owner-b":401})),
            ("1065-K2-K3",dict(K3_interest={"other":500})),
            ("PA-reciprocal",dict(work_state="DE")),
            ("PA-reciprocal",dict(ordinary_employee_only=False)),
            ("MO-STL-E1",dict(w2={}))]:
            q = load(form)
            q["inputs"].update(changes)
            with self.subTest(form=form, changes=changes), self.assertRaises(ValueError):
                review(q)

    def test_estate_allowable(self):
        q = load("706-base")
        q["inputs"]["V"]["18"] = 15001
        with self.assertRaises(ValueError):
            review(q)

    def test_rental(self):
        q = load("rental")
        e = review(q)["federal"]["trace"]["schedule_e"]
        self.assertEqual(e["asset_ledgers"]["Unit"]["totals"]["current_macrs"], "9583.75")
        self.assertEqual(e["carryforward_candidates"]["Unit"], "40583.75")
        self.assertEqual(q, load("rental"))

    def test_depreciation_controls(self):
        for change in ("double","duplicate","unreviewed","wrong_property","sale"):
            q = load("rental")
            p = q["federal"]["schedule_e_inputs"]["rentals"][0]
            a = p["assets"][0]
            if change=="double":
                p["expenses"]["18"] = "0"
            elif change=="duplicate":
                p["assets"].append(a.copy())
            elif change=="unreviewed":
                a["depreciation_reviewed"] = False
            elif change=="wrong_property":
                a["activity"] = "Other"
            else:
                a["disposed"] = "2025-11-11"
            with self.subTest(change=change), self.assertRaises(ValueError):
                review(q)

    def test_state_packet(self):
        q = load("state-packet")
        r = review(q)
        self.assertEqual(r["status"], "unverified")
        pages = PdfReader(BytesIO(review_pdf(r))).pages
        self.assertIn("UNVERIFIED", pages[0].extract_text())
        self.assertIn("OH Columbus BR-25", pages[-1].extract_text())
        q["inputs"]["OH Columbus BR-25"]["reviewed"] = "invalid"
        r = review(q)
        self.assertEqual(r["status"], "blocked")
        self.assertIn("BLOCKED", PdfReader(BytesIO(review_pdf(r))).pages[-1].extract_text())
