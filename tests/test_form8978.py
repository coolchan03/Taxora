"""Form 8978 and Schedule A (Form 8978) line arithmetic (synthetic figures)."""
import copy
from decimal import Decimal
import unittest

from taxora.form8978 import prepare, schedule_a_rows
from taxora.form8986 import statements
from taxora.individual_payroll import WorkpaperError, digest


def column(year_end="2022-12-31", **kw):
    c = {"tax_year_end": year_end, "total_income": "100000.00", "total_deductions": "20000.00",
         "income_tax": "17000.00", "alternative_minimum_tax": "0.00", "total_credits": "0.00",
         "tax_shown": "17000.00", "taxable_income_by_statement": None, "tax_liability_by_statement": None,
         "tax_statement_id": "tax-calc-1", "penalties": "0.00", "penalty_statement_id": None,
         "interest": "0.00", "interest_statement_id": None}
    c.update(kw)
    return c


def row(line, desc, kind, *amounts):
    return {"line": line, "description": desc, "kind": kind, "amounts": list(amounts)}


def request(**kw):
    q = {"source": "bba_audit", "partner_id": "P1", "tracking_number": "TRK-1",
         "reporting_year_begins": "2025-01-01", "reporting_year_end": "2025-12-31",
         "form_8986_furnished_date": "2025-11-20", "columns": [column()],
         "income": [], "deductions": [], "credits": [], "source_id": "ws-8978", "reviewed": True}
    q.update(kw)
    return q


def run(q):
    return prepare(q, digest(q))


class Form8978Tests(unittest.TestCase):
    def test_inconsistent_position_example_4(self):
        # Instructions Example 4: K-1 showed $100, $70 reported; the audit adds $50, so line 2 adjustments are $80.
        q = request(income=[row("1a", "Line 1 Ordinary business income", "form_8986", "50.00"),
                            row("1b", "Line 1 inconsistent position on original return", "inconsistent_position",
                                "30.00")],
                    columns=[column(income_tax="17019.20", interest="3.10", interest_statement_id="int-1")])
        out = run(q)
        self.assertEqual(out["schedule_a"]["line_2"], ["80.00"])
        col = out["columns"][0]
        self.assertEqual((col["1b"], col["2"], col["5"], col["13"]), ("80.00", "100080.00", "80080.00", "19.20"))
        self.assertEqual((out["14"], out["18"]), ("19.20", "3.10"))

    def test_aar_decrease_and_audit_increase_net_example_3(self):
        # Example 3 shape: an AAR form decreasing tax $1,200 and an audit form increasing it $2,400.
        aar = run(request(source="aar", deductions=[row("3a", "Line 13 code W Other deductions", "form_8986",
                                                         "5000.00")],
                          columns=[column(income_tax="15800.00")]))
        self.assertEqual((aar["columns"][0]["4"], aar["14"], aar["18"]), ("25000.00", "-1200.00", "0.00"))
        audit = run(request(income=[row("1a", "Line 1 Ordinary business income", "form_8986", "10000.00")],
                            columns=[column(total_deductions="25000.00", tax_shown="15800.00",
                                            income_tax="18200.00", interest="410.00",
                                            interest_statement_id="int-2")]))
        self.assertEqual(audit["14"], "2400.00")
        self.assertEqual(Decimal(aar["14"]) + Decimal(audit["14"]), Decimal("1200.00"))

    def test_no_interest_on_a_decrease_and_statements_required(self):
        q = request(source="aar", deductions=[row("3a", "Line 13 W", "form_8986", "5000.00")],
                    columns=[column(income_tax="15800.00", interest="10.00", interest_statement_id="int-1")])
        with self.assertRaisesRegex(WorkpaperError, "not figured on a decrease"):
            run(q)
        with self.assertRaises(WorkpaperError):
            run(request(columns=[column(penalties="100.00")]))
        with self.assertRaises(WorkpaperError):
            run(request(columns=[column(penalty_statement_id="pen-1")]))

    def test_reporting_year_and_column_order(self):
        with self.assertRaisesRegex(WorkpaperError, "includes the date"):
            run(request(form_8986_furnished_date="2026-01-05"))
        with self.assertRaisesRegex(WorkpaperError, "first affected year forward"):
            run(request(columns=[column("2023-12-31"), column("2022-12-31")]))
        with self.assertRaisesRegex(WorkpaperError, "before the reporting year"):
            run(request(columns=[column("2025-12-31")]))

    def test_multiple_columns_and_statement_figures(self):
        q = request(income=[row("1a", "Line 1", "form_8986", "1000.00", "0.00"),
                            row("1b", "Suspended passive loss now allowed", "related_change", "-400.00", "0.00")],
                    credits=[row("5a", "Line 15 credit", "form_8986", "0.00", "-50.00")],
                    columns=[column("2022-12-31", income_tax="17120.00",
                                    taxable_income_by_statement={"amount": "80500.00", "statement_id": "nol-1"},
                                    interest="9.00", interest_statement_id="int-1"),
                             column("2023-12-31", total_credits="200.00", tax_shown="16800.00",
                                    interest="2.00", interest_statement_id="int-2")])
        out = run(q)
        a, b = out["columns"]
        self.assertEqual((a["2"], a["5"], a["13"]), ("100600.00", "80500.00", "120.00"))
        self.assertEqual((b["9b"], b["10"], b["11"], b["13"]), ("-50.00", "150.00", "16850.00", "50.00"))
        self.assertEqual(out["14"], "170.00")
        self.assertTrue(any("nol-1" in n for n in out["review_notes"]))
        bad = copy.deepcopy(q)
        bad["columns"][0]["taxable_income_by_statement"]["amount"] = "80600.00"
        with self.assertRaisesRegex(WorkpaperError, "differs"):
            run(bad)
        bad = copy.deepcopy(q)
        bad["income"][1]["line"] = "1c"
        with self.assertRaisesRegex(WorkpaperError, "in order"):
            run(bad)

    def test_schedule_a_rows_from_form_8986_use_column_g(self):
        def line(ln, code, d, f, g):
            return {"line": ln, "code": code, "as_reported": d, "approved_modification": f, "share_of_adjustment": g}
        s = {"push_out": "section_6226_election", "reviewed_year_end": "2022-12-31",
             "adjustment_year_begins": "2025-01-01", "adjustment_year_end": "2025-12-31",
             "final_determination_date": "2025-10-01", "furnished_date": "2025-11-20",
             "adjustments": [{"line": "1", "title": "Ordinary business income (loss)", "code": None,
                              "total_adjustment": "1000.00"},
                             {"line": "13", "title": "Other deductions", "code": "W", "total_adjustment": "-200.00"}],
             "partners": [{"partner_id": "A", "lines": [line("1", None, "5000.00", "100.00", "500.00"),
                                                         line("13", "W", "-300.00", "0.00", "-100.00")]},
                          {"partner_id": "B", "lines": [line("1", None, "5000.00", "0.00", "400.00"),
                                                         line("13", "W", "-300.00", "0.00", "-100.00")]}],
             "source_id": "ws-8986", "reviewed": True}
        result = statements(s, digest(s))
        routing = {"1:NA": ("income", 0, "Line 1 Ordinary business income"),
                   "13:W": ("deductions", 0, "Line 13 code W Other deductions")}
        sched = schedule_a_rows(result, "A", routing, 1)
        self.assertEqual(sched["income"][0]["amounts"], ["500.00"])
        self.assertEqual(sched["deductions"][0]["amounts"], ["-100.00"])
        out = run(request(income=sched["income"], deductions=sched["deductions"],
                          columns=[column(income_tax="17120.00", interest="5.00", interest_statement_id="i")]))
        self.assertEqual((out["columns"][0]["5"], out["14"]), ("80600.00", "120.00"))
        with self.assertRaisesRegex(WorkpaperError, "no Schedule A routing"):
            schedule_a_rows(result, "A", {"1:NA": ("income", 0, "x")}, 1)
        with self.assertRaises(WorkpaperError):
            schedule_a_rows(result, "A", dict(routing, **{"1:NA": ("income", 1, "x")}), 1)


if __name__ == "__main__":
    unittest.main()
