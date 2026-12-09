import unittest

from taxora.diagnostics import DiagnosticError
from taxora.package_assembly import assemble_package


def model(kind="return"):
    return {"pages": [{"id": "return", "kind": kind}], "attachments": []}


class PackageAssemblyTests(unittest.TestCase):
    def test_reviewed_1040_attachment_catalog_exposes_source_backed_order(self):
        from taxora.attachment_catalog import attachment_metadata, reviewed_attachment_catalog

        catalog = reviewed_attachment_catalog("1040", 2025)
        self.assertEqual(len(catalog), 16)
        self.assertEqual(catalog[0]["name"], "Schedule 1")
        self.assertEqual(catalog[0]["order"], 1)
        self.assertEqual(catalog[-1]["order"], 16)
        self.assertEqual(attachment_metadata("1040", 2025, "Form 8960")["sequence"], "72")
        self.assertEqual(attachment_metadata("1040", 2025, "Form 8960")["source"],
                         "f8960--2025.pdf")

    def test_attachment_catalog_fails_closed_for_unreviewed_form_or_name(self):
        from taxora.attachment_catalog import attachment_metadata, reviewed_attachment_catalog

        with self.assertRaises(ValueError):
            reviewed_attachment_catalog("709", 2025)
        with self.assertRaises(ValueError):
            attachment_metadata("1040", 2025, "Schedule 99")

    def test_builds_identity_and_copy_selections(self):
        result = assemble_package(form="Form 709", tax_year=2025, model=model())
        self.assertEqual(result["schema"], "taxora/return-package/1")
        self.assertEqual(result["copies"]["government"]["pages"], ["return"])

    def test_fileable_package_refuses_diagnostics(self):
        with self.assertRaises(DiagnosticError) as ctx:
            assemble_package(form="Form 1040", tax_year=2025,
                             model={"pages": [
                                 {"id": "return", "kind": "return"},
                                 {"id": "diag", "kind": "diagnostic"}],
                                 "attachments": []}, fileable=True)
        self.assertEqual(ctx.exception.diagnostic.line, "diagnostics")

    def test_missing_primary_return_and_bad_copy_data_are_blocked(self):
        for candidate in (model("schedule"), {"pages": [{"id": "return", "kind": "return"}],
                                                "attachments": [{"id": "x", "audience": ["public"]}]}):
            with self.assertRaises(DiagnosticError):
                assemble_package(form="Form 1040", tax_year=2025, model=candidate)

    def test_invalid_identity_is_blocked(self):
        for kwargs in ({"form": "", "tax_year": 2025},
                       {"form": "Form 1040", "tax_year": 2009},
                       {"form": "Form 1040", "tax_year": 2025, "fileable": "yes"}):
            with self.assertRaises(DiagnosticError):
                assemble_package(model=model(), **kwargs)

    def test_fileable_government_attachments_require_unique_sequences(self):
        base = {"pages": [{"id": "return", "kind": "return"}], "attachments": [
            {"id": "a", "audience": ["government"], "sequence": 10},
            {"id": "b", "audience": ["government"], "sequence": 20},
        ]}
        result = assemble_package(form="Form 1040", tax_year=2025,
                                  model=base, fileable=True)
        self.assertEqual(result["copies"]["government"]["attachments"], ["a", "b"])

        for bad in (None, -1):
            candidate = {"pages": base["pages"], "attachments": [
                {"id": "a", "audience": ["government"], "sequence": bad}]}
            with self.assertRaises(DiagnosticError):
                assemble_package(form="Form 1040", tax_year=2025,
                                 model=candidate, fileable=True)
        duplicate = {"pages": base["pages"], "attachments": [
            {"id": "a", "audience": ["government"], "sequence": 10},
            {"id": "b", "audience": ["government"], "sequence": 10}]}
        with self.assertRaises(DiagnosticError):
            assemble_package(form="Form 1040", tax_year=2025,
                             model=duplicate, fileable=True)

    def test_named_1040_government_attachment_must_match_reviewed_catalog_order(self):
        valid = {"pages": [{"id": "return", "kind": "return"}], "attachments": [
            {"id": "schedule-1", "name": "Schedule 1", "audience": ["government"], "sequence": 1}]}
        assemble_package(form="Form 1040", tax_year=2025, model=valid, fileable=True)
        invalid = {"pages": valid["pages"], "attachments": [
            {"id": "schedule-1", "name": "Schedule 1", "audience": ["government"], "sequence": 2}]}
        with self.assertRaises(DiagnosticError):
            assemble_package(form="Form 1040", tax_year=2025, model=invalid, fileable=True)

    def test_non_list_attachments_are_refused_with_a_package_diagnostic(self):
        with self.assertRaises(DiagnosticError) as ctx:
            assemble_package(form="1040", tax_year=2025,
                             model={"pages": [{"id": "return", "kind": "return"}],
                                    "attachments": {"id": "bad"}})
        self.assertEqual(ctx.exception.diagnostic.line, "attachments")

    def test_pages_require_unique_ids_and_supported_kinds(self):
        for pages, line in (
            ([{"kind": "return"}], "pages"),
            ([{"id": "same", "kind": "return"}, {"id": "same", "kind": "schedule"}], "pages"),
            ([{"id": "bad", "kind": "unknown"}], "bad"),
            ([{"id": "bad", "kind": "return"}, "not-a-page"], "pages"),
        ):
            with self.assertRaises(DiagnosticError) as ctx:
                assemble_package(form="Form 1040", tax_year=2025,
                                 model={"pages": pages, "attachments": []})
            self.assertEqual(ctx.exception.diagnostic.line, line)

    def test_supported_nonreturn_page_kinds_are_accepted(self):
        result = assemble_package(
            form="Form 1040", tax_year=2025,
            model={"pages": [
                {"id": "return", "kind": "return"},
                {"id": "worksheet", "kind": "worksheet"},
                {"id": "statement", "kind": "statement"},
                {"id": "notes", "kind": "preparer_notes"},
            ], "attachments": []})
        self.assertEqual(result["copies"]["government"]["pages"], ["return", "worksheet", "statement"])
        self.assertEqual(result["copies"]["preparer"]["pages"],
                         ["return", "worksheet", "statement", "notes"])

    def test_malformed_attachment_audience_is_refused(self):
        for audience in ("government", ["government", 7]):
            with self.assertRaises(DiagnosticError) as ctx:
                assemble_package(
                    form="Form 1040",
                    tax_year=2025,
                    model={
                        "pages": [{"id": "return", "kind": "return"}],
                        "attachments": [{"id": "a", "audience": audience}],
                    },
                )
            self.assertEqual(ctx.exception.diagnostic.line, "a")
