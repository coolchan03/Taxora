import copy
import unittest

from taxora.copies import build_copies, COPIES
from taxora.diagnostics import DiagnosticError


def _model():
    return {
        "pages": [
            {"id": "f1040", "kind": "return", "title": "Form 1040", "body": "line 1 = 100"},
            {"id": "sch1", "kind": "schedule", "title": "Schedule 1", "body": "line 10 = 5"},
            {"id": "ws-ss", "kind": "worksheet", "title": "Social Security worksheet", "body": "x"},
            {"id": "stmt-a", "kind": "statement", "title": "Statement A", "body": "y"},
            {"id": "diag", "kind": "diagnostic", "title": "Diagnostics", "body": "AMT not computed"},
            {"id": "pnotes", "kind": "preparer_notes", "title": "Preparer notes", "body": "client owes 1099-K"},
            {"id": "rnotes", "kind": "review_notes", "title": "Review notes", "body": "reviewer: check basis"},
        ],
        "attachments": [
            {"id": "8949", "title": "Form 8949", "audience": ["government", "client", "preparer"]},
            {"id": "4562", "title": "Form 4562", "audience": ["government", "client", "preparer"]},
            {"id": "prep-memo", "title": "Preparer memo", "audience": ["preparer"]},
            {"id": "client-letter", "title": "Client letter", "audience": ["client", "preparer"]},
        ],
    }


class BuildCopiesTests(unittest.TestCase):
    def test_copy_names_are_the_three_required_copies(self):
        self.assertEqual(COPIES, ("government", "client", "preparer"))
        self.assertEqual(set(build_copies(_model()).keys()), {"government", "client", "preparer"})

    def test_government_copy_has_return_pages_and_no_notes_or_diagnostics(self):
        gov = build_copies(_model())["government"]
        self.assertEqual(gov["pages"], ["f1040", "sch1", "ws-ss", "stmt-a"])
        self.assertNotIn("diag", gov["pages"])
        self.assertNotIn("pnotes", gov["pages"])
        self.assertNotIn("rnotes", gov["pages"])

    def test_government_copy_attachments_exclude_preparer_only(self):
        gov = build_copies(_model())["government"]
        self.assertEqual(gov["attachments"], ["8949", "4562"])

    def test_client_copy_excludes_internal_review_notes(self):
        client = build_copies(_model())["client"]
        self.assertNotIn("rnotes", client["pages"])
        self.assertEqual(client["pages"], ["f1040", "sch1", "ws-ss", "stmt-a"])

    def test_client_copy_attachments_include_client_audience_only(self):
        client = build_copies(_model())["client"]
        self.assertEqual(client["attachments"], ["8949", "4562", "client-letter"])

    def test_preparer_copy_has_everything_in_model_order(self):
        prep = build_copies(_model())["preparer"]
        self.assertEqual(prep["pages"], ["f1040", "sch1", "ws-ss", "stmt-a", "diag", "pnotes", "rnotes"])
        self.assertEqual(prep["attachments"], ["8949", "4562", "prep-memo", "client-letter"])

    def test_unknown_page_kind_fails_closed(self):
        model = _model()
        model["pages"].append({"id": "odd", "kind": "mystery", "title": "?", "body": "?"})
        with self.assertRaises(DiagnosticError) as ctx:
            build_copies(model)
        self.assertEqual(ctx.exception.diagnostic.form, "Return Package")

    def test_unknown_attachment_audience_fails_closed(self):
        model = _model()
        model["attachments"].append({"id": "odd", "title": "?", "audience": ["public"]})
        with self.assertRaises(DiagnosticError):
            build_copies(model)

    def test_input_model_is_not_mutated(self):
        model = _model()
        before = copy.deepcopy(model)
        build_copies(model)
        self.assertEqual(model, before)

    def test_explicit_sequences_drive_assembly_order(self):
        model = _model()
        model["pages"][0]["sequence"] = 20
        model["pages"][1]["sequence"] = 10
        model["attachments"][0]["sequence"] = 20
        model["attachments"][1]["sequence"] = 10
        result = build_copies(model)["government"]
        self.assertEqual(result["pages"][:2], ["sch1", "f1040"])
        self.assertEqual(result["attachments"], ["4562", "8949"])

    def test_invalid_sequences_fail_closed(self):
        for field in ("pages", "attachments"):
            model = _model()
            model[field][0]["sequence"] = -1
            with self.subTest(field=field), self.assertRaises(DiagnosticError):
                build_copies(model)

    def test_duplicate_or_missing_ids_fail_closed(self):
        model = _model()
        model["pages"].append({"id": "f1040", "kind": "return"})
        with self.assertRaises(DiagnosticError):
            build_copies(model)
        model = _model()
        del model["attachments"][0]["id"]
        with self.assertRaises(DiagnosticError):
            build_copies(model)


if __name__ == "__main__":
    unittest.main()
