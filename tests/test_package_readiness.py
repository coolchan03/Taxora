"""Filing-readiness wiring into the 2025 Form 1040 draft package manifest."""
import unittest

from taxora.diagnostics import DiagnosticError
from taxora.package_assembly import (
    PackageAssemblyError,
    assemble_2025_1040_draft_package,
    assemble_package,
)

DIGEST = "a" * 64
REVIEW = {"reviewed": True, "reviewer": "Alex Reviewer",
          "reviewed_at": "2026-12-25T12:00:00Z"}


def draft_result(**overrides):
    result = {
        "form": "1040",
        "tax_year": 2025,
        "client_id": "client-1",
        "return_id": "return-1",
        "lines": {"1a": "10000.00"},
        "reviewed_schedules": {},
        "input_digest": DIGEST,
        "diagnostics": [],
        "can_finalize": False,
        "can_file": False,
        "can_efile": False,
    }
    result.update(overrides)
    return result


def build(result=None, **kwargs):
    return assemble_2025_1040_draft_package(
        draft_result() if result is None else result,
        current_input_digest=DIGEST,
        reviewed_source_digests={},
        **kwargs,
    )


class PackageReadinessWiringTests(unittest.TestCase):
    def test_draft_package_includes_a_blocked_readiness_report_without_signoff(self):
        package = build()
        report = package["filing_readiness"]
        self.assertEqual(report["schema"], "taxora/filing-readiness/1")
        self.assertEqual(package["filing_readiness_digest"], report["report_digest"])
        self.assertEqual(len(package["filing_readiness_digest"]), 64)
        self.assertFalse(report["fileable"])
        self.assertEqual(report["status"], "blocked")
        self.assertTrue(any(item["form"] == "Review" for item in report["blockers"]))
        self.assertFalse(report["can_efile"])
        # Draft assembly is still allowed and still not fileable.
        self.assertFalse(package["fileable"])
        self.assertFalse(package["return_complete"])
        self.assertEqual(package["coverage"], "partial")
        self.assertTrue(any(d.get("code") == "PACKAGE_NOT_FILEABLE"
                            for d in package["diagnostics"]))

    def test_reviewer_signoff_makes_the_return_gate_ready_but_package_stays_draft(self):
        package = build(review=REVIEW)
        report = package["filing_readiness"]
        self.assertTrue(report["fileable"])
        self.assertEqual(report["status"], "ready")
        self.assertEqual(report["blocker_count"], 0)
        self.assertEqual(report["checklist"], [dict(item, ok=True) for item in report["checklist"]])
        self.assertFalse(report["can_efile"])
        # The envelope carries partial coverage on purpose and is never marked fileable here.
        self.assertFalse(package["fileable"])
        self.assertFalse(package["return_complete"])
        self.assertEqual(package["coverage"], "partial")

    def test_result_blockers_flow_into_the_package_readiness_report(self):
        blocker = {"severity": "blocker", "form": "Form 1040", "line": "16",
                   "message": "Tax line does not reconcile.", "fix": "Recheck line 16."}
        package = build(result=draft_result(diagnostics=[blocker]), review=REVIEW)
        report = package["filing_readiness"]
        self.assertFalse(report["fileable"])
        self.assertEqual(report["blocker_count"], 1)
        self.assertIn("Tax line does not reconcile.", [b["message"] for b in report["blockers"]])
        # Draft package assembly still succeeds and preserves the return diagnostic.
        self.assertIn(blocker, package["diagnostics"])

    def test_readiness_digest_tracks_signoff_changes(self):
        blocked = build()
        ready = build(review=REVIEW)
        self.assertNotEqual(blocked["filing_readiness_digest"], ready["filing_readiness_digest"])
        self.assertEqual(blocked["filing_readiness"]["blocker_count"], 1)
        self.assertEqual(ready["filing_readiness"]["blocker_count"], 0)

    def test_missing_schedule_attachment_blocks_readiness_and_package(self):
        # A line-triggered Schedule 1 with no reviewed schedule refuses assembly before the gate.
        bad = draft_result(lines={"1a": "10000.00", "8": "500.00"})
        with self.assertRaises(DiagnosticError) as ctx:
            build(result=bad)
        self.assertEqual(ctx.exception.diagnostic.line, "required attachments")

    def test_malformed_result_diagnostic_is_reported_as_package_refusal(self):
        bad = draft_result(diagnostics=[{"severity": "blocker", "form": "Form 1040", "line": "16",
                                         "message": "Missing fix."}])
        with self.assertRaises(PackageAssemblyError) as ctx:
            build(result=bad)
        self.assertEqual(ctx.exception.diagnostic.line, "filing readiness")
        self.assertIn("could not evaluate", ctx.exception.diagnostic.message)

    def test_fileable_true_is_refused_when_gate_blocks_or_coverage_is_partial(self):
        with self.assertRaises(PackageAssemblyError) as ctx:
            build(fileable=True)
        self.assertEqual(ctx.exception.diagnostic.line, "filing state")
        self.assertIn("readiness gate blocks", ctx.exception.diagnostic.message)
        # Even with a clean reviewer sign-off, this partial-coverage draft is never fileable.
        with self.assertRaises(PackageAssemblyError) as ctx:
            build(review=REVIEW, fileable=True)
        self.assertEqual(ctx.exception.diagnostic.line, "filing state")
        self.assertIn("full return coverage", ctx.exception.diagnostic.message)
        with self.assertRaises(PackageAssemblyError) as ctx:
            build(fileable="yes")
        self.assertEqual(ctx.exception.diagnostic.line, "filing state")

    def test_generic_package_assembler_still_refuses_fileable(self):
        model = {"pages": [{"id": "return", "kind": "return"}], "attachments": []}
        with self.assertRaises(PackageAssemblyError):
            assemble_package(form="Form 1040", tax_year=2025, model=model, fileable=True)


if __name__ == "__main__":
    unittest.main()
