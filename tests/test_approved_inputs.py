"""Approved values reach the saved return inputs; drafts never do. All data is synthetic."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from taxora import approvals, approved_inputs as ai, draft_entries as de
from taxora.__main__ import main
from taxora.document_intake.pipeline import TARGET_LINES, IntakeReport, Proposal

FIX = Path(__file__).resolve().parent / "fixtures" / "document_intake"
DOC_A, DOC_B = "a" * 64, "b" * 64
TIN = "900-00-0001"


def report(sha, *rows, flags=()):
    props = [Proposal(form=f, box=b, value=v, page=1, source_line=f"Box {b} {v}", confidence="high",
                      target=t, target_label=t, flags=flags) for f, b, v, t in rows]
    return IntakeReport(file_name="x.pdf", sha256=sha, form_kinds=[], page_status=[], candidates=[],
                        issues=[], proposals=props, llm_status="disabled")


def w2(value):
    return ("W-2", "1", value, "1040:1a")


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.ws = self.client("1001", "1040")

    def client(self, number, entity):
        from taxora.workspace import Workspace
        ws = Workspace(self.folder, template_dir=self.folder / "Form Library")
        ws.open_client(ws.create_client(number=number, code="SYN", name="Synthetic Client", entity=entity))
        self.addCleanup(ws.close)
        return ws

    def stage(self, sha, *rows, **kw):
        return de.stage_report(ai.store_for(self.ws), report(sha, *rows, **kw))

    def ids(self):
        return [d.entry_id for d in ai.store_for(self.ws).drafts()]

    def approve(self, **kw):
        return approvals.approve(self.ws, self.ids(), reviewer="Synthetic Reviewer", **kw)

    def value(self, line):
        form, name = ai.field_for(line)
        self.ws._load_year(2025)  # what is on disk
        return self.ws.values(form).get(name)


class BusinessReturns(Case):
    def test_every_entity_line_belongs_to_its_return(self):
        forms = {"1040": {"1040", "1040sc", "1040s1", "1040sa"}, "1065": {"1065"}, "1120": {"1120"},
                 "1120-S": {"1120s"}}
        for entity, lines in ai.LINES_BY_ENTITY.items():
            self.assertEqual({k.split(":")[0] for k in lines}, forms[entity])

    def test_assistant_drafts_reach_a_business_return_only_after_approval(self):
        for number, entity, line in (("2", "1065", "1065:14"), ("3", "1120", "1120:13"), ("4", "1120-S", "1120s:8")):
            self.ws = self.client(number, entity)
            de.stage_assistant(ai.store_for(self.ws), [{"line_key": line, "value": "12.00", "note": "synthetic"}])
            self.assertIsNone(self.value(line))
            self.assertEqual(self.approve(accept_flags=True).written, (f"{line} = 12.00",))
            self.assertEqual(self.value(line), "12.00")

    def test_a_line_of_another_return_is_skipped(self):
        self.ws = self.client("5", "1120")
        self.stage(DOC_A, w2("100.00"))
        result = self.approve()
        self.assertEqual(result.written, ())
        self.assertIn("not a line of this return", " ".join(result.skipped))


class Apply(Case):
    def test_every_supported_line_has_a_mapped_box(self):
        for line in ai.SUPPORTED_LINES:
            self.assertTrue(ai.field_for(line)[1])
        self.assertLessEqual({f"{f}:{n}" for f, n in TARGET_LINES.values()}, ai.SUPPORTED_LINES)

    def test_drafts_never_reach_the_return(self):
        self.stage(DOC_A, w2("100.00"))
        self.assertEqual(ai.apply(self.ws).written, ())
        self.assertIsNone(self.value("1040:1a"))

    def test_approved_values_sum_record_provenance_and_are_idempotent(self):
        self.stage(DOC_A, w2("100.00"))
        self.stage(DOC_B, w2("50.25"))
        self.assertEqual(self.approve().written, ("1040:1a = 150.25",))
        self.assertEqual(self.value("1040:1a"), "150.25")
        record = self.ws._draft[ai.PROVENANCE_KEY][ai.field_for("1040:1a")[1]]
        self.assertEqual({e["source_document_id"] for e in record["entries"]}, {DOC_A, DOC_B})
        self.assertEqual({e["reviewer"] for e in record["entries"]}, {"Synthetic Reviewer"})
        revision = self.ws._revision
        again = ai.apply(self.ws)
        self.assertEqual((again.written, again.revision), ((), revision))
        self.assertEqual(self.ws.audit()[-1]["action"], "approved-values")

    def test_typed_value_is_not_overwritten_without_the_flag(self):
        self.ws.set_value(*ai.field_for("1040:1a"), "999.00")
        self.ws.save()
        self.stage(DOC_A, w2("100.00"), ("W-2", "2", "10.00", "1040:25a"))
        with self.assertRaisesRegex(ai.ApplyError, "holds 999.00"):
            self.approve()
        self.assertEqual(self.value("1040:1a"), "999.00")
        self.assertIsNone(self.value("1040:25a"))  # all or nothing
        ai.apply(self.ws, overwrite=True)
        self.assertEqual(self.value("1040:1a"), "100.00")

    def test_edit_after_approval_is_protected(self):
        self.stage(DOC_A, w2("100.00"))
        self.approve()
        self.ws.set_value(*ai.field_for("1040:1a"), "")
        self.ws.save()
        with self.assertRaisesRegex(ai.ApplyError, "cleared"):
            ai.apply(self.ws)

    def test_same_amount_twice_needs_the_flag(self):
        self.stage(DOC_A, w2("100.00"))
        self.stage(DOC_B, w2("100.00"))
        with self.assertRaisesRegex(ai.ApplyError, "same amount"):
            self.approve()
        self.assertIsNone(self.value("1040:1a"))
        ai.apply(self.ws, allow_possible_duplicates=True)
        self.assertEqual(self.value("1040:1a"), "200.00")

    def test_reimport_of_an_approved_document_is_not_counted_twice(self):
        self.stage(DOC_A, w2("100.00"))
        self.approve()
        self.assertEqual(self.stage(DOC_A, w2("100.00")).written, ())

    def test_revoke_clears_the_line(self):
        self.stage(DOC_A, w2("100.00"))
        self.approve()
        ids = [e.entry_id for e in ai.store_for(self.ws).finalized()]
        de.revoke(ai.store_for(self.ws), reviewer="Synthetic Reviewer", entry_ids=ids)
        self.assertEqual(ai.apply(self.ws).cleared, ("1040:1a",))
        self.assertIsNone(self.value("1040:1a"))

    def test_flags_need_acceptance_and_wrong_year_never_applies(self):
        self.stage(DOC_A, w2("100.00"), flags=("tax_year_mismatch",))
        with self.assertRaisesRegex(ai.ApplyError, "warnings"):
            self.approve()
        self.assertEqual(ai.store_for(self.ws).finalized(), [])
        result = self.approve(accept_flags=True)
        self.assertEqual(len(result.skipped), 1)
        self.assertIsNone(self.value("1040:1a"))

    def test_individual_document_does_not_reach_a_partnership(self):
        self.ws = self.client("2002", "1065")
        self.stage(DOC_A, w2("100.00"))
        self.assertEqual(self.approve().written, ())
        self.assertEqual(self.ws.values("1040"), {})


class Aera(Case):
    def export(self, receipts, revision):
        row = lambda i, group, d, c: {"account_id": i, "account_group": group, "debit": d, "credit": c,
                                      "source_split_ids": [f"s-{i}-{revision}"]}
        base = json.loads((Path(__file__).resolve().parents[1] / "examples" /
                           "aera-line-mapping-1065-2025-synthetic.json").read_text(encoding="utf-8"))
        base.pop("tax_type", None)
        base["export_id"] = f"synthetic-export-{revision}"
        base["trial_balance"] = [row("4000", "gross_receipts", "0.00", receipts),
                                 row("6000", "meals", "40.00", "0.00"),
                                 row("1000", "balance_sheet_asset", f"{float(receipts) - 40:.2f}", "0.00")]
        path = self.folder / f"export-{revision}.json"
        path.write_text(json.dumps(base), encoding="utf-8")
        return path, base["company_id"]

    def test_books_stage_approve_and_later_export_replaces(self):
        for receipts, revision in (("500.00", "r1"), ("700.00", "r2")):
            path, company = self.export(receipts, revision)
            staged = approvals.import_aera(self.ws, path, company_id=company)
            self.assertEqual([e.line_key for e in staged.written], ["1040sc:1"])
            self.assertEqual(len(staged.skipped_unmapped), 1)  # meals: only part is deductible
            self.approve()
            self.assertEqual(self.value("1040sc:1"), receipts)


class Cli(Case):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["approvals", "--workspace", str(self.folder), "--client", "1001", *args])
        return code, out.getvalue() + err.getvalue()

    def test_import_list_reject_approve(self):
        import pymupdf
        doc = pymupdf.open()
        page = doc.new_page()
        for i, line in enumerate((FIX / "w2_clean.txt").read_text(encoding="utf-8").splitlines()):
            page.insert_text((40, 60 + 14 * i), line, fontsize=9)
        pdf = self.folder / "w2.pdf"
        doc.save(str(pdf))
        doc.close()
        code, out = self.run_cli("import", str(pdf), "--taxpayer-tin", TIN)
        self.assertEqual(code, 0, out)
        self.assertIn("2 draft(s)", out)
        wages, withheld = self.ids()
        self.assertIn(wages, self.run_cli("list")[1])
        self.assertEqual(self.run_cli("reject", withheld, "--reviewer", "Synthetic Reviewer")[0], 0)
        code, out = self.run_cli("approve", wages, "--reviewer", "Synthetic Reviewer")
        self.assertEqual(code, 0, out)
        self.assertIn("written: 1040:1a = 52310.45", out)
        self.assertEqual(self.value("1040:1a"), "52310.45")
        self.assertIsNone(self.value("1040:25a"))
        self.assertEqual(self.run_cli("approve", "nope", "--reviewer", "Synthetic Reviewer")[0], 1)


if __name__ == "__main__":
    unittest.main()
