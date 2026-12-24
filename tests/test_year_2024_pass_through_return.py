"""Tax year 2024 Form 1120-S and Form 1065 return sets (synthetic data only).

Sources checked against the pinned 2024 IRS forms:
- f1120s--2024.pdf: page 1 lines 1a-27 same captions, line 28 single refund;
  Schedule B questions 1-16 (q15 attaching Form 8996, no q17); Schedule K same
  amount lines except line 14 is one checkbox (no 14b); K-1, L, M-1, M-2 same
  printed lines as 2025.
- f1065--2024.pdf: page 1 lines 1a-31 same, line 32 single overpayment;
  Schedule B questions 1-33 (q24b $30 million, q25 attaching Form 8996, q8/16a
  calendar year 2024); Schedule K same amount lines, line 16 one checkbox;
  K-1, L, M-1, M-2 same printed lines as 2025.
2024 is a leap year: the per-share-per-day allocation denominator is 366 days.
"""
import copy
import unittest
from decimal import Decimal
from fractions import Fraction

from taxora.form1065_return import build as build_1065
from taxora.form1065_schedule_b import schedule_b as schedule_b_1065
from taxora.form1065_schedule_b10 import question_10
from taxora.form1120s_m2_derive import SCOPE as M2_SCOPE
from taxora.form1120s_return import OTHER_LINES, build as build_1120s
from taxora.form1120s_schedule_b import compute as schedule_b_1120s
from taxora.form1120s_schedules import L_ASSET_LINES, L_LIABILITY_EQUITY_LINES
from taxora.individual_payroll import WorkpaperError, digest, usd
from taxora.partnership_workpapers import ALLOCATION_SCHEMA, SCOPE as P_SCOPE
from taxora.scorp_allocation import ALL_LINES, SCHEMA, SCOPE, _allocate

from tests.test_form1065_return import return_input
from tests.test_form1065_schedule_b import base as base_1065_schedule_b

D = Decimal
ZERO = "0.00"


def m(amount, source):
    return {"amount": amount, "source_id": source, "reviewed": True}


def balances(values):
    out = dict.fromkeys(L_ASSET_LINES + L_LIABILITY_EQUITY_LINES, "0")
    out.update(values)
    return out


def scorp_input(holdings_periods=None):
    """Synthetic 2024 Form 1120-S: $100,000 sales, $20,000 salaries, $70,000 distributions."""
    lines = {line: m(ZERO, "k-" + line) for line in ALL_LINES}
    lines["1"]["amount"] = "80000.00"
    lines["16d"]["amount"] = "70000.00"
    periods = holdings_periods or [
        {"start": "2024-01-01", "end": "2024-12-31", "source_id": "register", "reviewed": True,
         "outstanding_shares": 100, "holdings": {"A": 50, "B": 50}}]
    payments = []
    pay = {"A": "35000.00", "B": "35000.00", "C": "0.00"}
    for index, (owner, amount) in enumerate(pay.items(), 1):
        if owner not in {o for p in periods for o in p["holdings"]}:
            continue
        payments.append({"allocation_id": f"dist-{index}", "source_id": f"bank-{index}",
                         "date": "2024-12-31", "owner_id": owner, "line": "16d", "amount": amount,
                         "reviewed": True})
    # Keep actual payments equal to Schedule K 16d for whatever roster the test gives.
    total_payments = sum(D(p["amount"]) for p in payments)
    lines["16d"]["amount"] = f"{total_payments:.2f}"
    workpaper = {
        "schema": SCHEMA, "tax_year": 2024, "client_id": "synthetic-scorp-2024",
        "return_id": "1120s-2024", "revision_id": "r1", "scope": dict.fromkeys(SCOPE, True),
        "owner_ids": sorted({o for p in periods for o in p["holdings"]}),
        "ownership_periods": periods, "schedule_k": lines,
        "page1_line22": m("80000.00", "page1-22"), "actual_payments": payments,
        "unhandled_items": [],
    }
    holders = {"A": {"name": "Alice Owner", "tin": "000-00-0001"},
               "B": {"name": "Bob Owner", "tin": "000-00-0002"},
               "C": {"name": "Cara Owner", "tin": "000-00-0003"}}
    return {
        "header": {"name": "Synthetic S Corporation", "ein": "00-0000006"},
        "page1": dict(
            gross_receipts="100000", returns_allowances="0", cost_of_goods_sold="0",
            gain_form_4797="0", other_income="0", salaries="20000", repairs="0", bad_debts="0",
            rents="0", taxes_licenses="0", interest="0", depreciation="0", depletion="0",
            advertising="0", pension="0", employee_benefits="0", energy_efficient_buildings="0",
            other_deductions="0", compensation_officers="0", excess_net_passive_income_tax="0",
            schedule_d_tax="0", lifo_recapture_tax="0", other_line23c_taxes="0",
            estimated_payments="0", tax_deposited_7004="0", fuel_credit="0",
            elective_payment_3800="0", estimated_penalty="0",
            excess_net_passive_inputs={
                "accumulated_e_and_p_at_year_end": False, "gross_receipts": "100000",
                "passive_investment_income": "0", "directly_connected_deductions": "0",
                "taxable_income": "0"}),
        "allocation": {"workpaper": workpaper, "digest": digest(workpaper)},
        "schedule_k_other_lines": dict.fromkeys(OTHER_LINES, "0"),
        "schedule_l": {"beginning": balances({"1": "10000", "23": "10000"}),
                       "ending": balances({"1": "20000", "23": "20000"})},
        "schedule_m1": {"net_income_per_books": "80000", "income_k_not_books": "0",
                        "depreciation_books_not_k": "0", "travel_entertainment_books_not_k": "0",
                        "income_books_not_k": "0", "deductions_k_not_books": "0"},
        "schedule_m2": {"scope": dict.fromkeys(M2_SCOPE, True),
                        "beginning": {"a": "10000", "b": "0", "c": "0", "d": "0"},
                        "tax_exempt_related_expenses": "0", "other_adjustments": []},
        "shareholders": {p: holders[p] for p in sorted({o for x in periods for o in x["holdings"]})},
    }


def partnership_2024(overpayment=None):
    q = return_input()
    w = q["allocation"]["workpaper"]
    w["tax_year"] = 2024
    w["return_id"] = "1065-2024"
    for p in w["payments"]:
        p["date"] = "2024-12-31"
    q["allocation"]["digest"] = digest(w)
    if overpayment is not None:
        q["tax_payment"]["30"] = overpayment
    return q


class Form1120S2024ReturnTests(unittest.TestCase):
    def test_return_set_values_and_text(self):
        r = build_1120s(scorp_input(), tax_year=2024)
        self.assertEqual(r["page1"]["22"], D("80000.00"))
        self.assertEqual(r["schedule_k"]["1"], D("80000.00"))
        self.assertEqual(r["schedule_k"]["18"], D("80000.00"))
        self.assertEqual(r["schedule_m1"]["result"], D("80000.00"))
        self.assertEqual(r["k1s"]["A"]["1"], D("40000.00"))
        self.assertEqual(r["k1s"]["B"]["1"], D("40000.00"))
        self.assertEqual((r["k1s"]["A"]["16D"], r["k1s"]["B"]["16D"]), (D("35000.00"), D("35000.00")))
        # M-2: 10,000 beginning + 80,000 income - 70,000 distributions = 20,000.
        a = r["schedule_m2"]["lines"]["a"]
        self.assertEqual((a["1"], a["2"], a["7"], a["8"]), (D("10000.00"), D("80000.00"), D("70000.00"), D("20000.00")))
        self.assertEqual(r["schedule_l"]["ending"]["15"], D("20000.00"))
        text = r["text"]
        for needle in ("Form 1120-S (2024 instructions applied) - tax year 2024",
                       "Schedule K (Form 1120-S) - tax year 2024",
                       "Schedule M-1 (Form 1120-S) - tax year 2024",
                       "Schedule M-2 (Form 1120-S) - tax year 2024",
                       "Schedule K-1 (Form 1120-S) - tax year 2024"):
            self.assertIn(needle, text)
        self.assertNotIn("calculation result only", " ".join(r["open_items"]))
        self.assertFalse(r["can_file"])

    def test_leap_year_366_day_weights(self):
        periods = [
            {"start": "2024-01-01", "end": "2024-06-30", "source_id": "reg-1", "reviewed": True,
             "outstanding_shares": 100, "holdings": {"A": 60, "B": 40}},
            {"start": "2024-07-01", "end": "2024-12-31", "source_id": "reg-2", "reviewed": True,
             "outstanding_shares": 100, "holdings": {"B": 40, "C": 60}},
        ]
        q = scorp_input(periods)
        # B's actual distribution equals its Schedule K share; pay 16d among the roster.
        w = q["allocation"]["workpaper"]
        w["actual_payments"] = [
            {"allocation_id": "dist-1", "source_id": "bank-1", "date": "2024-06-30", "owner_id": "A",
             "line": "16d", "amount": "30000.00", "reviewed": True},
            {"allocation_id": "dist-2", "source_id": "bank-2", "date": "2024-12-31", "owner_id": "B",
             "line": "16d", "amount": "10000.00", "reviewed": True},
            {"allocation_id": "dist-3", "source_id": "bank-3", "date": "2024-12-31", "owner_id": "C",
             "line": "16d", "amount": "30000.00", "reviewed": True},
        ]
        q["allocation"]["digest"] = digest(w)
        r = evaluate_1120s(q)
        weights = {"A": Fraction(60, 100) * Fraction(182, 366),
                   "B": Fraction(40, 100),
                   "C": Fraction(60, 100) * Fraction(184, 366)}
        # 2024-01-01 to 2024-06-30 is 182 days; 2024-07-01 to 2024-12-31 is 184 days; total 366.
        self.assertEqual(sum(weights.values()), 1)
        expected = _allocate(8_000_000, weights)
        for owner in "ABC":
            self.assertEqual(r["k1s"][owner]["1"], D(usd(expected[owner])))
        self.assertEqual(sum(r["k1s"][o]["1"] for o in "ABC"), D("80000.00"))
        ev = r["allocation_evidence"] if "allocation_evidence" in r else None
        self.assertIsNone(ev)  # not returned at the top level; check via the allocator directly

    def test_schedule_b_2024_and_k2k3_refusal(self):
        ans = {"1": "cash", "2a": "Consulting", "2b": "Services", "4a": [], "4b": [], "5a": None,
               "5b": None, "6": False, "7": False, "8": None, "9": False, "10": {"a": False, "b": False, "c": False},
               "12": None, "13": False, "14a": False, "14b": None, "15": None, "16": False}
        out, open_items = schedule_b_1120s(
            ans, shareholder_kinds=["individual", "individual"], total_receipts=100000,
            total_assets=20000, end_shares=100, tax_year=2024)
        self.assertTrue(out["11"])
        self.assertEqual(open_items, [])
        with self.assertRaisesRegex(WorkpaperError, "2024 and 2025"):
            schedule_b_1120s(ans, shareholder_kinds=["individual"], total_receipts=1,
                             total_assets=1, end_shares=1, tax_year=2023)
        q = scorp_input()
        # The 2024 domestic filing exception is built now (i1120s23--2024, added 2026-12-24); a malformed
        # k2k3 is refused for its shape rather than for its year.
        q["k2k3"] = {"tax_year": 2024}
        with self.assertRaisesRegex(WorkpaperError, "k2k3 needs exactly"):
            build_1120s(q, tax_year=2024)

    def test_bad_dates_and_year_refused(self):
        q = scorp_input()
        w = q["allocation"]["workpaper"]
        w["actual_payments"][0]["date"] = "2025-01-01"
        q["allocation"]["digest"] = digest(w)
        with self.assertRaises(WorkpaperError):
            build_1120s(q, tax_year=2024)
        q = scorp_input()
        q["allocation"]["workpaper"]["tax_year"] = 2025
        q["allocation"]["workpaper"]["ownership_periods"][0]["start"] = "2025-01-01"
        q["allocation"]["workpaper"]["ownership_periods"][0]["end"] = "2025-12-31"
        q["allocation"]["digest"] = digest(q["allocation"]["workpaper"])
        with self.assertRaises(WorkpaperError):
            build_1120s(q, tax_year=2024)
        with self.assertRaisesRegex(WorkpaperError, "2024 and 2025"):
            build_1120s({}, tax_year=2023)


def evaluate_1120s(q):
    return build_1120s(q, tax_year=2024)


class Form10652024ReturnTests(unittest.TestCase):
    def test_return_set_and_2024_text(self):
        out = build_1065(partnership_2024(overpayment="100.00"), tax_year=2024)
        self.assertEqual(out["page1_line23"], "80000.00")
        self.assertFalse(out["can_file"])
        text = out["text"]
        self.assertIn("Form 1065 (2024) return set - text preview, not a fileable government copy", text)
        self.assertIn("Schedule B  Other Information (Form 1065, 2024)", text)
        self.assertIn("Form 1065 (2024) Schedule K", text)
        self.assertIn("Form 1065 (2024) Schedule L", text)
        self.assertIn("Form 1065 (2024) Schedule M-1", text)
        self.assertIn("Form 1065 (2024) Schedule M-2", text)
        self.assertIn("Statement for Form 1065 (2024), page 1, line 21", text)
        # 2024 line 32 is a single overpayment line (no 32a direct deposit lines).
        self.assertRegex(text, r"\n\s*32\s+Overpayment\s+100\.00")
        self.assertNotIn("32a", text)
        # 2024 Schedule B printed wording.
        self.assertIn("more than $30 million", text)
        self.assertIn("Is the partnership attaching Form 8996", text)
        self.assertIn("calendar year 2024", text)
        self.assertIn("payments in 2024", text)
        self.assertNotIn("Form 1065 (2025)", text)
        # Each partner's K-1 box 1 is half of the $80,000 ordinary income.
        forms = out["forms"]
        self.assertEqual(forms["schedule_k"]["values"]["1"], D("80000.00"))
        self.assertEqual(forms["schedule_l"]["balanced"], True)
        self.assertEqual(forms["schedule_m2"]["lines"]["9"], D("51000.00"))

    def test_2024_refusals(self):
        for key, value in (("k2k3_exception", {"tax_year": 2024}),
                           ("form8825", {"workpaper": {}}),
                           ("schedule_d", {}),
                           ("depreciation", {"form4562_required": False}),
                           ("self_employment_worksheet", {"line1b": "0"}),
                           ("k2", {})):
            q = partnership_2024()
            q[key] = value
            with self.subTest(key=key), self.assertRaisesRegex(WorkpaperError, "Tax year 2024 does not support"):
                build_1065(q, tax_year=2024)
        # A varying-interest or special-allocation workpaper is 2025-only.
        q = partnership_2024()
        w = q["allocation"]["workpaper"]
        w["special_allocations"] = []
        q["allocation"]["digest"] = digest(w)
        with self.assertRaisesRegex(WorkpaperError, "2024 Form 1065 allocation supports only the fixed"):
            build_1065(q, tax_year=2024)
        with self.assertRaisesRegex(WorkpaperError, "2024 and 2025"):
            build_1065({}, tax_year=2023)

    def test_2025_output_unchanged(self):
        out = build_1065(return_input())
        text = out["text"]
        self.assertIn("Form 1065 (2025) return set - text preview, not a fileable government copy", text)
        self.assertIn("more than $31 million", text)
        self.assertIn("intend to self-certify", text)
        self.assertIn("Form 1065 (2025) Schedule K", text)


class ScheduleB2024WordingTests(unittest.TestCase):
    def test_2024_and_2025_printed_wording(self):
        from taxora.form1065_schedule_b import render_text
        q10 = question_10(section_754_election=False, effective_date=None)
        answers = base_1065_schedule_b()
        model24 = schedule_b_1065(answers, q10, tax_year=2024)
        model25 = schedule_b_1065(answers, q10, tax_year=2025)
        self.assertIn("2024", model24["source"])
        self.assertIn("2025", model25["source"])
        text24 = render_text(model24, 2024)
        text25 = render_text(model25, 2025)
        self.assertIn("more than $30 million", text24)
        self.assertNotIn("more than $31 million", text24)
        self.assertIn("attaching Form 8996", text24)
        self.assertNotIn("self-certify", text24)
        self.assertIn("more than $31 million", text25)
        self.assertIn("intend to self-certify", text25)
        self.assertIn("(Form 1065, 2024)", text24)
        self.assertIn("(Form 1065, 2025)", text25)


if __name__ == "__main__":
    unittest.main()
