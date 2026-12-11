"""Form 8990 reviewed composition tests with hand-trace values from 2025 IRS forms."""
import json
import tempfile
import unittest
from decimal import getcontext, Decimal
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from taxora.__main__ import main
from taxora.business_interest_8990_reviewed import compute_reviewed, compute_carryforward_reviewed
from taxora.individual_payroll import digest


def request():
    return {
        "schema": "taxora/reviewed-form8990/1", "tax_year": 2025,
        "source_revision_id": "revision-synthetic", "scope_reviewed": True,
        "inputs": {
            "core": {
                "current_bie": "40000.00", "carryforward": "0.00", "taxable_income": "100000.00",
                "avg_gross_receipts": "40000000.00", "bii": "1000.00", "floor_plan": "0.00",
                "adjustments": {}, "tax_shelter": False, "entity_type": "nonpartnership",
            },
            "schedule_a_rows": [{"c": "1000.00", "d": "500.00", "f": "4000.00", "g": "200.00"}],
            "schedule_b_rows": [{"c": "1000.00", "d": "300.00"}],
        },
    }


class Form8990ReviewedTests(unittest.TestCase):
    def test_reviewed_multi_year_nonpartnership_carryforward_with_source_trace(self):
        result = compute_carryforward_reviewed({
            "entity_type": "nonpartnership", "opening_carryforward": "0.00",
            "years": [
                {"tax_year": 2025, "line1": "1000.00", "line3": "0.00", "line4": "0.00", "line29": "600.00"},
                {"tax_year": 2026, "line1": "500.00", "line3": "0.00", "line4": "0.00", "line29": "900.00"},
            ],
        })
        first, second = result["years"]
        self.assertEqual((first["line5"], first["line30"], first["line31"]),
                         ("1000.00", "600.00", "400.00"))
        self.assertEqual((second["line2"], second["line5"], second["line30"], second["line31"]),
                         ("400.00", "900.00", "900.00", "0.00"))
        self.assertEqual(result["carryforward_out"], "0.00")
        self.assertEqual(len(result["source_evidence"]), 2)
        self.assertFalse(result["can_file"])

    def test_reviewed_multi_year_partnership_routes_to_part_ii_without_carry(self):
        result = compute_carryforward_reviewed({
            "entity_type": "partnership", "opening_carryforward": "0.00",
            "years": [
                {"tax_year": 2025, "line1": "1000.00", "line3": "0.00", "line4": "0.00", "line29": "600.00"},
                {"tax_year": 2026, "line1": "1000.00", "line3": "0.00", "line4": "0.00", "line29": "900.00"},
            ],
        })
        first, second = result["years"]
        self.assertEqual((first["line31"], first["line32"], first["carry_out"]),
                         ("400.00", "400.00", "0.00"))
        self.assertEqual((second["line2"], second["line32"]), ("0.00", "100.00"))

    def test_reviewed_multi_year_refuses_gaps_and_s_corporation_entity(self):
        base = {"entity_type": "nonpartnership", "opening_carryforward": "0.00",
                "years": [{"tax_year": 2025, "line1": "1", "line3": "0", "line4": "0", "line29": "0"},
                          {"tax_year": 2027, "line1": "1", "line3": "0", "line4": "0", "line29": "0"}]}
        with self.assertRaises(ValueError):
            compute_carryforward_reviewed(base)
        base["years"].pop()
        base["entity_type"] = "s_corporation"
        with self.assertRaises(ValueError):
            compute_carryforward_reviewed(base)
    def test_schedule_totals_flow_into_form_lines_and_reconcile(self):
        # 2025 Form 8990 lines 3, 14, 15, 24: Schedule A h/f/g and Schedule B c/d.
        # Hand trace: line5=40,000+1,500=41,500; ATI=100,000+4,000+1,000=105,000;
        # limit=31,500; line25=1,000+200+300=1,500; line29=33,000; line31=8,500.
        result=compute_reviewed(request()["inputs"])
        self.assertEqual(result["lines"]["3"],"1500.00")
        self.assertEqual(result["lines"]["14"],"4000.00")
        self.assertEqual(result["lines"]["15"],"1000.00")
        self.assertEqual(result["lines"]["24"],"500.00")
        self.assertEqual(result["lines"]["5"],"41500.00")
        self.assertEqual(result["lines"]["22"],"105000.00")
        self.assertEqual(result["lines"]["29"],"33000.00")
        self.assertEqual(result["lines"]["31"],"8500.00")

    def test_partnership_routes_line31_to_part_ii_line32(self):
        data=request()["inputs"]
        data["core"]["entity_type"]="partnership"
        data["core"]["carryforward"]="0.00"
        data["schedule_a_rows"]=[]
        result=compute_reviewed(data)
        self.assertEqual(result["part_ii"]["32"],result["lines"]["31"])

    def test_s_corporation_computes_part_iii_excess_taxable_income(self):
        data=request()["inputs"]
        data["core"].update(current_bie="10000.00",entity_type="s_corporation",bii="0.00")
        data["schedule_a_rows"]=[]
        data["schedule_b_rows"]=[]
        result=compute_reviewed(data)
        self.assertEqual(result["part_iii"]["38"],"10000.00")
        self.assertEqual(result["part_iii"]["39"],"20000.00")
        self.assertEqual(result["part_iii"]["40"],"0.66666666666666666666666666666666666667")
        self.assertEqual(result["part_iii"]["41"],"66666.67")
        self.assertEqual(result["part_iii"]["42"],"0.00")

    def test_cli_requires_digest_and_returns_nonfiling_workpaper(self):
        data=request()
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"form8990.json"
            path.write_text(json.dumps(data),encoding="utf-8")
            err=StringIO()
            with redirect_stderr(err):
                self.assertEqual(main(["--form8990",str(path)]),1)
            self.assertIn("matching --review-digest",err.getvalue())
            out=StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["--form8990",str(path),"--review-digest",digest(data)]),0)
        result=json.loads(out.getvalue())
        self.assertEqual(result["lines"]["31"],"8500.00")
        self.assertFalse(result["can_file"])

    def test_cli_digest_binds_multi_year_carryforward_output(self):
        data = {"schema": "taxora/reviewed-form8990/1", "tax_year": 2025,
                "source_revision_id": "revision-synthetic", "scope_reviewed": True,
                "inputs": {"entity_type": "nonpartnership", "opening_carryforward": "0.00",
                           "years": [
                               {"tax_year": 2025, "line1": "1000", "line3": "0", "line4": "0", "line29": "600"},
                               {"tax_year": 2026, "line1": "500", "line3": "0", "line4": "0", "line29": "900"},
                           ]}}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "carryforward.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            out = StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["--form8990", str(path), "--review-digest", digest(data)]), 0)
        result = json.loads(out.getvalue())
        self.assertEqual(result["years"][1]["line2"], "400.00")
        self.assertFalse(result["can_file"])

    def test_cli_digest_binds_partner_specific_schedule_a_carryforward(self):
        data = {"schema": "taxora/reviewed-form8990/1", "tax_year": 2025,
                "source_revision_id": "revision-synthetic", "scope_reviewed": True,
                "inputs": {"entity_type": "nonpartnership", "opening_carryforward": "0.00",
                           "years": [{"tax_year": 2025, "line1": "0", "line3": "0", "line4": "0", "line29": "0"}],
                           "partner_schedule_a": {"opening_carryforwards": {}, "years": [
                               {"tax_year": 2024, "partnerships": [
                                   {"partnership_id": "P1", "current_ebie": "1000", "eti": "200", "ebii": "50"}]},
                               {"tax_year": 2025, "partnerships": [
                                   {"partnership_id": "P1", "current_ebie": "300", "eti": "100", "ebii": "200",
                                    "basis_reduction": "25"}]},
                           ]}}}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "carryforward.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            out = StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["--form8990", str(path), "--review-digest", digest(data)]), 0)
        result = json.loads(out.getvalue())
        self.assertEqual(result["partner_schedule_a"][1]["rows"]["P1"]["d"], "750.00")
        self.assertEqual(result["partner_schedule_a"][1]["rows"]["P1"]["i"], "725.00")

    def test_prior_year_partner_carryforward_does_not_trigger_current_year_small_business_exclusion(self):
        data=request()["inputs"]
        data["core"]["avg_gross_receipts"]="1000000.00"
        data["schedule_a_rows"]=[{"c":"0.00","d":"1500.00","f":"0.00","g":"0.00"}]
        result=compute_reviewed(data)
        self.assertTrue(result["small_business"])
        self.assertEqual(result["lines"]["3"],"0.00")
        self.assertEqual(result["lines"]["5"],"40000.00")

    def test_decimal_context_changes_do_not_change_pass_through_ratio(self):
        data=request()["inputs"]
        data["core"]["entity_type"]="s_corporation"
        data["schedule_a_rows"]=[]
        data["core"].update(current_bie="10000.00",bii="0.00")
        original=getcontext().prec
        try:
            getcontext().prec=6
            result=compute_reviewed(data)
        finally:
            getcontext().prec=original
        self.assertEqual(result["part_iii"]["40"],"0.67986798679867986798679867986798679868")


if __name__ == "__main__":
    unittest.main()
