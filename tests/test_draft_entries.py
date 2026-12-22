"""Draft staging: drafts are written as draft, never change figures, finalize needs a reviewer and approval.

All data is synthetic. Documents are represented by IntakeReport objects with fake hashes.
"""
import json
import tempfile
import unittest
from pathlib import Path

from taxora import draft_entries as de
from taxora.document_intake.pipeline import IntakeReport, Proposal
from taxora.form1040_from_data import form1040_from_data

ROOT = Path(__file__).resolve().parents[1]
ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "25d", "26", "30")}
FILER = {"birth_date": "1990-06-01", "valid_ssn_by_due_date": True, "nonresident_alien_part_of_2025": False,
         "files_form_2555": False, "main_home_in_us_over_half_2025": True,
         "could_be_qualifying_child_of_another": False, "can_be_claimed_as_dependent": False}
DOC_A = "a" * 64  # synthetic document hashes
DOC_B = "b" * 64


def proposal(form, box, value, page, target, label="line"):
    return Proposal(form=form, box=box, value=value, page=page, source_line=f"Box {box} {value}",
                    confidence="high", target=target, target_label=label, flags=())


def report(sha, proposals):
    return IntakeReport(file_name=f"{sha[:4]}.pdf", sha256=sha, form_kinds=["W-2"], page_status=[],
                        candidates=[], issues=[], proposals=proposals, llm_status="disabled")


class DraftTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name) / "drafts"
        self.store = de.DraftStore(self.dir, "synthetic-return-1")

    def tearDown(self):
        self._tmp.cleanup()

    def stage_a(self):
        return de.stage_report(self.store, report(DOC_A, [
            proposal("W-2", "1", "51000.00", 1, "1040:1a"),
            proposal("W-2", "2", "4200.00", 1, "1040:25a"),
        ]))


class WriteAsDraft(DraftTestCase):
    def test_draft_written_and_marked_draft(self):
        result = self.stage_a()
        self.assertEqual(len(result.written), 2)
        drafts = self.store.drafts()
        self.assertEqual({d.status for d in drafts}, {"draft"})
        self.assertEqual({d.reviewer for d in drafts}, {"none"})
        first = next(d for d in drafts if d.line_key == "1040:1a")
        self.assertEqual(first.value, "51000.00")
        self.assertEqual(first.source_document_id, DOC_A)
        self.assertEqual(first.page, 1)
        self.assertEqual(first.matched_text, "Box 1 51000.00")
        self.assertEqual(first.confidence, "high")
        self.assertEqual(self.store.finalized(), [])

    def test_file_is_json_with_schema_and_drafts_only(self):
        self.stage_a()
        data = json.loads(self.store.path.read_text(encoding="utf-8"))
        self.assertEqual(data["schema"], de.SCHEMA)
        self.assertEqual(len(data["drafts"]), 2)
        self.assertEqual(data["finalized"], [])

    def test_unmapped_lines_not_written(self):
        result = de.stage_report(self.store, report(DOC_A, [
            proposal("W-2", "1", "51000.00", 1, "1040:1a"),
            proposal("1099-R", "1", "900.00", 2, None, label="no mapped line yet"),
        ]))
        self.assertEqual([d.line_key for d in self.store.drafts()], ["1040:1a"])
        self.assertEqual(len(result.skipped_unmapped), 1)
        self.assertNotIn("1099-R", json.dumps(self.store._load()))

    def test_directory_default_and_explicit(self):
        data_path = Path(self._tmp.name) / "return-data"
        with self.assertRaises(de.DraftError):
            de.draft_directory()
        self.assertEqual(de.draft_directory(data_path=data_path, explicit=self.dir), self.dir)
        with self.assertRaises(de.DraftError):
            de.draft_directory(data_path=data_path)  # missing data path, no explicit directory
        data_path.mkdir()
        self.assertEqual(de.draft_directory(data_path=data_path), data_path / de.DRAFT_DIR_NAME)

    def test_unsafe_return_id_refused(self):
        with self.assertRaises(de.DraftError):
            de.DraftStore(self.dir, "../escape")

    def test_bad_value_refused(self):
        with self.assertRaises(de.DraftError):
            de.stage_report(self.store, report(DOC_A, [proposal("W-2", "1", "NaN", 1, "1040:1a")]))


class DraftDoesNotChangeFigures(DraftTestCase):
    def test_return_figures_identical_with_and_without_drafts(self):
        lines = dict(ZERO, **{"1z": "51000", "12e": "15750"})
        before = form1040_from_data(filing_status="single", itemized=False, lines=dict(lines))
        self.stage_a()
        self.stage_report_with_other_value()
        after = form1040_from_data(filing_status="single", itemized=False, lines=dict(lines))
        self.assertEqual(before, after)

    def stage_report_with_other_value(self):
        de.stage_report(self.store, report(DOC_B, [proposal("W-2", "1", "999999.00", 1, "1040:1a")]))

    def test_no_taxora_module_reads_draft_entries(self):
        offenders = []
        for path in (ROOT / "taxora").rglob("*.py"):
            # The approval path reads drafts to show and approve them; no calculation or print module may.
            if path.name in ("draft_entries.py", "approved_inputs.py", "approvals.py", "approvals_screen.py") \
                    or path.parent.name in ("document_intake", "mcp_server"):  # the server only stages and lists drafts
                continue
            if "draft_entries" in path.read_text(encoding="utf-8"):
                offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual(offenders, [])


class FinalizeGate(DraftTestCase):
    def setUp(self):
        super().setUp()
        self.stage_a()
        self.ids = sorted(d.entry_id for d in self.store.drafts())

    def test_refuses_without_reviewer(self):
        for bad in ("", "   ", "none", "None"):
            with self.assertRaises(de.DraftError):
                de.finalize(self.store, reviewer=bad, approvals={self.ids[0]: True})
        self.assertEqual(len(self.store.drafts()), 2)
        self.assertEqual(self.store.finalized(), [])

    def test_refuses_without_approvals(self):
        with self.assertRaises(de.DraftError):
            de.finalize(self.store, reviewer="Synthetic Reviewer", approvals={})

    def test_refuses_non_bool_flag_and_unknown_id_without_writing(self):
        with self.assertRaises(de.DraftError):
            de.finalize(self.store, reviewer="Synthetic Reviewer", approvals={self.ids[0]: "yes"})
        with self.assertRaises(de.DraftError):
            de.finalize(self.store, reviewer="Synthetic Reviewer",
                        approvals={self.ids[0]: True, "missing:1:X:Y": True})
        self.assertEqual(len(self.store.drafts()), 2)
        self.assertEqual(self.store.finalized(), [])

    def test_approved_entry_finalized_and_false_stays_draft(self):
        done = de.finalize(self.store, reviewer="Synthetic Reviewer",
                           approvals={self.ids[0]: True, self.ids[1]: False})
        self.assertEqual([d.entry_id for d in done], [self.ids[0]])
        self.assertEqual(done[0].status, "final")
        self.assertEqual(done[0].reviewer, "Synthetic Reviewer")
        self.assertEqual([d.entry_id for d in self.store.drafts()], [self.ids[1]])
        self.assertEqual([d.status for d in self.store.drafts()], ["draft"])

    def test_nothing_auto_finalizes_on_stage(self):
        self.assertEqual(self.store.finalized(), [])


class ReimportReplacesOwnDrafts(DraftTestCase):
    def test_reimport_replaces_only_own_drafts(self):
        self.stage_a()
        de.stage_report(self.store, report(DOC_B, [proposal("W-2", "1", "30000.00", 1, "1040:1a")]))
        result = de.stage_report(self.store, report(DOC_A, [proposal("W-2", "1", "52000.00", 1, "1040:1a")]))
        self.assertEqual(result.replaced, 2)
        by_doc = {}
        for d in self.store.drafts():
            by_doc.setdefault(d.source_document_id, []).append(d.value)
        self.assertEqual(by_doc[DOC_A], ["52000.00"])
        self.assertEqual(by_doc[DOC_B], ["30000.00"])

    def test_reimport_leaves_finalized_entries_alone(self):
        self.stage_a()
        ids = sorted(d.entry_id for d in self.store.drafts())
        de.finalize(self.store, reviewer="Synthetic Reviewer", approvals={ids[0]: True})
        de.stage_report(self.store, report(DOC_A, []))
        self.assertEqual(self.store.drafts(), [])
        self.assertEqual(len(self.store.finalized()), 1)
        self.assertEqual(self.store.finalized()[0].reviewer, "Synthetic Reviewer")


class PluggableExtractor(DraftTestCase):
    def test_disabled_default_refuses(self):
        ext = de.DisabledVisionExtractor()
        self.assertIsInstance(ext, de.VisionExtractor)
        self.assertFalse(ext.available())
        with self.assertRaises(de.DraftError):
            de.propose_with(ext, Path("synthetic.pdf"))

    def test_fake_extractor_returns_proposals_without_writing(self):
        class Fake:
            name = "fake"

            def available(self):
                return True

            def propose(self, path):
                return [proposal("W-2", "1", "1.00", 1, "1040:1a")]

        props = de.propose_with(Fake(), Path("synthetic.pdf"))
        self.assertEqual(len(props), 1)
        self.assertEqual(self.store.drafts(), [])


if __name__ == "__main__":
    unittest.main()
