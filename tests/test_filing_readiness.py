import json
import unittest

from taxora.diagnostics import DiagnosticError, Target, make, refuse
from taxora.filing_readiness import (
    ReviewGateInputError,
    batch_preflight,
    evaluate_case,
)
from taxora.return_review import checklist_text, review_workspace_model


def clean_case(**overrides):
    case = {
        "client_id": "client-1",
        "return_id": "return-2025",
        "tax_year": 2025,
        "form": "1040",
        "result": {"form": "1040", "tax_year": 2025, "component_reconciled": True,
                   "can_finalize": False, "can_file": False, "can_efile": False,
                   "open_items": []},
        "diagnostics": (),
        "required_attachments": (),
        "attachments": (),
        "review": {"reviewed": True, "reviewer": "Alex Reviewer",
                   "reviewed_at": "2026-12-19T12:00:00Z"},
        "unsupported_forms": (),
    }
    case.update(overrides)
    return case


class ReadinessGateTests(unittest.TestCase):
    def test_clean_reviewed_return_is_fileable(self):
        report = evaluate_case(**clean_case())
        self.assertTrue(report["fileable"])
        self.assertEqual(report["status"], "ready")
        self.assertEqual(report["blocker_count"], 0)
        self.assertFalse(report["can_efile"])
        self.assertEqual(report["schema"], "taxora/filing-readiness/1")
        self.assertTrue(all(item["ok"] for item in report["checklist"]))
        self.assertEqual(len(report["report_digest"]), 64)
        json.dumps(report)
        self.assertEqual(report, evaluate_case(**clean_case()))

    def test_engine_admission_flags_do_not_make_a_clean_case_blocked(self):
        # Engine results always set can_finalize/can_file false; the gate decides itself.
        report = evaluate_case(**clean_case(form="Form 1040"))
        self.assertTrue(report["fileable"])
        self.assertFalse(report["can_efile"])
        self.assertEqual(report["blockers"], [])

    def test_missing_or_unreviewed_signoff_blocks(self):
        stamp = {"reviewed": True, "reviewer": "Alex", "reviewed_at": "2026-12-19T12:00:00Z"}
        for review in (None, {}, {"reviewed": False, **stamp},
                       {"reviewed": True, "reviewer": " ", "reviewed_at": stamp["reviewed_at"]},
                       {"reviewed": True, "reviewer": "Alex"},
                       {"reviewed": True, "reviewer": "Alex", "reviewed_at": "x",
                        "revision": 7}):
            with self.subTest(review=review):
                report = evaluate_case(**clean_case(result={**clean_case()["result"], "revision": 3},
                                                    review=review))
                self.assertFalse(report["fileable"])
                self.assertTrue(any(item["form"] == "Review" for item in report["blockers"]))
                self.assertFalse(next(i for i in report["checklist"] if i["id"] == "review")["ok"])

    def test_signoff_must_match_result_revision_and_digest(self):
        result = {**clean_case()["result"], "revision": 2, "snapshot_digest": "a" * 64}
        review = {"reviewed": True, "reviewer": "Alex", "reviewed_at": "2026-12-19",
                  "revision": 1, "snapshot_digest": "b" * 64}
        report = evaluate_case(**clean_case(result=result, review=review))
        lines = {(item["form"], item["line"]) for item in report["blockers"]}
        self.assertIn(("Review", "revision"), lines)
        self.assertIn(("Review", "snapshot_digest"), lines)
        good = {**review, "revision": 2, "snapshot_digest": "a" * 64}
        self.assertTrue(evaluate_case(**clean_case(result=result, review=good))["fileable"])

    def test_blockers_warnings_and_info_are_grouped_and_only_blockers_block(self):
        blocker = make("blocker", "Form 8829", "38", "Home office deduction exceeds gross income limit.",
                       "Reduce line 38 to line 37.", Target("8829", "8829:p1:38"))
        warning = make("warning", "Schedule C", "30", "Review the office expense percentage.",
                       "Confirm the business-use percentage.")
        info = make("info", "Form 1040", "1", "Name matches the prior year.", "No action needed.")
        report = evaluate_case(**clean_case(diagnostics=[blocker, warning, info]))
        self.assertFalse(report["fileable"])
        self.assertEqual((report["blocker_count"], report["warning_count"], report["info_count"]), (1, 1, 1))
        self.assertEqual(report["blockers"][0]["target"], {"screen": "8829", "field": "8829:p1:38"})
        self.assertNotIn("Form 8829", report["groups"]["warning"])
        self.assertIn("Form 8829", report["groups"]["blocker"])
        self.assertIn("38", report["groups"]["blocker"]["Form 8829"])
        self.assertFalse(next(i for i in report["checklist"] if i["id"] == "blockers")["ok"])
        self.assertTrue(report["warnings"][0]["fix"].startswith("Confirm"))

        warned = evaluate_case(**clean_case(diagnostics=[warning, info]))
        self.assertTrue(warned["fileable"])
        self.assertEqual(warned["warning_count"], 1)

    def test_dict_and_exception_diagnostics_are_accepted(self):
        report = evaluate_case(**clean_case(diagnostics=[
            {"severity": "warning", "form": "Form 1040", "line": "16", "message": "Check tax.",
             "fix": "Confirm line 16.", "target": {"screen": "1040", "field": "1040:p1:16"}},
            refuse("Form 1040", "24", "Withholding exceeds tax.", "Correct line 25a.", Target("1040", "1040:p2:25a")),
        ]))
        self.assertFalse(report["fileable"])
        self.assertEqual(report["blockers"][0]["target"]["field"], "1040:p2:25a")
        self.assertEqual(report["warnings"][0]["target"]["field"], "1040:p1:16")

    def test_required_attachments_and_unsupported_forms_block(self):
        report = evaluate_case(**clean_case(
            required_attachments=["Schedule 1", {"name": "Form 8949"}],
            attachments=[{"name": "Schedule 1", "id": "att-1"}],
            unsupported_forms=["Form 7203"]))
        self.assertFalse(report["fileable"])
        messages = " ".join(item["message"] for item in report["blockers"])
        self.assertIn("Form 8949", messages)
        self.assertIn("Form 7203", messages)
        self.assertFalse(next(i for i in report["checklist"] if i["id"] == "attachments")["ok"])
        self.assertFalse(next(i for i in report["checklist"] if i["id"] == "unsupported_forms")["ok"])
        complete = evaluate_case(**clean_case(
            required_attachments=["Schedule 1", "Form 8949"],
            attachments=[{"name": "Form 8949"}, "schedule 1"]))
        self.assertTrue(complete["fileable"])

    def test_result_failures_and_identity_mismatches_block(self):
        base = clean_case()["result"]
        for result, expected_line in (
            ({**base, "component_reconciled": False}, "reconciliation"),
            ({**base, "return_complete": False}, "completeness"),
            ({**base, "coverage_verified": False}, "completeness"),
            ({**base, "open_items": ["Unmapped item"]}, "open items"),
            ({**base, "unsupported_items": ["Statement X"]}, "unsupported items"),
            ({**base, "diagnostics": "bad"}, "diagnostics"),
            ({**base, "form": "1120-S"}, "form"),
            ({**base, "tax_year": 2024}, "tax year"),
            ({**base, "client_id": "other"}, "client"),
            ({**base, "return_id": "other-return"}, "return"),
        ):
            with self.subTest(expected_line=expected_line):
                report = evaluate_case(**clean_case(result=result))
                self.assertFalse(report["fileable"])
                self.assertTrue(any(item["line"] == expected_line for item in report["blockers"]),
                                (expected_line, report["blockers"]))
        missing = evaluate_case(**clean_case(result=None))
        self.assertFalse(missing["fileable"])
        self.assertEqual(missing["blockers"][0]["line"], "calculation")

    def test_result_diagnostics_and_result_unsupported_forms_are_collected(self):
        result = {**clean_case()["result"], "diagnostics": [
            {"severity": "blocker", "form": "Form 8839", "line": "38", "message": "Bad input.",
             "fix": "Correct line 38."}], "unsupported_forms": ["Schedule E"]}
        report = evaluate_case(**clean_case(result=result))
        self.assertFalse(report["fileable"])
        self.assertTrue(any(item["form"] == "Form 8839" for item in report["blockers"]))
        self.assertTrue(any("Schedule E" in item["message"] for item in report["blockers"]))

    def test_malformed_inputs_are_refused(self):
        for overrides in ({"tax_year": 2009}, {"tax_year": "2025"}, {"client_id": " "},
                          {"diagnostics": "x"}, {"required_attachments": "Schedule 1"},
                          {"unsupported_forms": "Form 7203"}, {"attachments": [1]}):
            with self.subTest(overrides=overrides), self.assertRaises((ValueError, ReviewGateInputError)):
                evaluate_case(**clean_case(**overrides))

    def test_report_digest_changes_with_blockers(self):
        clean = evaluate_case(**clean_case())
        blocked = evaluate_case(**clean_case(diagnostics=[make("blocker", "Form 1040", "1",
                                                                "Issue.", "Fix it.")]))
        self.assertNotEqual(clean["report_digest"], blocked["report_digest"])
        self.assertEqual(report_digest_stable(blocked), blocked["report_digest"])


def report_digest_stable(report):
    from taxora.filing_readiness import _canonical_digest
    return _canonical_digest({key: value for key, value in report.items() if key != "report_digest"})


class BatchPreflightTests(unittest.TestCase):
    def test_batch_sorts_cases_and_requires_every_case_ready(self):
        ready = clean_case(client_id="b-client", return_id="r2")
        blocked = clean_case(client_id="a-client", return_id="r1", review=None)
        batch = batch_preflight([ready, blocked])
        self.assertFalse(batch["ready"])
        self.assertEqual(batch["status"], "blocked")
        self.assertEqual((batch["case_count"], batch["ready_count"], batch["blocked_count"]), (2, 1, 1))
        self.assertEqual([case["client_id"] for case in batch["cases"]], ["a-client", "b-client"])
        self.assertEqual(batch["blocker_count"], 1)
        self.assertEqual(len(batch["report_digest"]), 64)
        json.dumps(batch)
        all_ready = batch_preflight([ready])
        self.assertTrue(all_ready["ready"])
        self.assertEqual(all_ready["status"], "ready")

    def test_bad_and_duplicate_cases_never_disappear_or_become_ready(self):
        good = clean_case()
        batch = batch_preflight([good, dict(good), "not a mapping", {"client_id": "x"}])
        self.assertFalse(batch["ready"])
        self.assertEqual(batch["case_count"], 4)
        self.assertEqual(batch["blocked_count"], 3)
        self.assertTrue(any("Duplicate preflight case" in b["message"]
                            for case in batch["cases"] for b in case["blockers"]))
        self.assertTrue(any("could not be evaluated" in b["message"]
                            for case in batch["cases"] for b in case["blockers"]))

    def test_empty_batch_and_non_batch_input(self):
        empty = batch_preflight([])
        self.assertFalse(empty["ready"])
        self.assertEqual(empty["status"], "empty")
        self.assertEqual(empty["case_count"], 0)
        for bad in ("cases", None, {"client_id": "x"}):
            with self.assertRaises(ReviewGateInputError):
                batch_preflight(bad)


class ReviewWorkspaceTests(unittest.TestCase):
    def report(self):
        return evaluate_case(**clean_case(diagnostics=[
            make("warning", "Form 1040", "16", "Check tax.", "Confirm line 16."),
            make("blocker", "Form 8829", "38", "Limit exceeded.", "Reduce line 38.", Target("8829", "8829:p1:38")),
        ]))

    def test_checklist_text_is_concise_and_complete(self):
        text = checklist_text(self.report())
        self.assertIn("Review checklist: 1040 tax year 2025", text)
        self.assertIn("Status: BLOCKED", text)
        self.assertIn("[ ] No blocking diagnostics remain", text)
        self.assertIn("[x] Every required attachment is present", text)
        self.assertIn("[BLOCKER] Form 8829 line 38: Limit exceeded. Fix: Reduce line 38.", text)
        self.assertIn("[WARNING] Form 1040 line 16: Check tax. Fix: Confirm line 16.", text)
        clean = checklist_text(evaluate_case(**clean_case()))
        self.assertIn("Status: READY", clean)

    def test_workspace_model_follows_design_rules(self):
        report = self.report()
        model = review_workspace_model(report)
        self.assertEqual(model["screen"], "review_filing_gate")
        self.assertEqual(model["status_label"], "BLOCKED")
        self.assertEqual(model["columns"], ("Severity", "Form", "Line", "Issue", "Fix"))
        self.assertEqual([row["severity_label"] for row in model["rows"]], ["BLOCKER", "WARNING"])
        self.assertEqual(model["rows"][0]["target"], {"screen": "8829", "field": "8829:p1:38"})
        self.assertEqual(model["initial_focus"], 0)
        self.assertEqual(model["selected"], 0)
        self.assertEqual(model["keyboard"]["next"], "Down")
        self.assertEqual(model["keyboard"]["jump"], "Return")
        self.assertTrue(model["labels"]["diagnostics"])
        self.assertFalse(model["fileable"])
        self.assertFalse(model["can_efile"])
        selected = review_workspace_model(report, selected=1)
        self.assertEqual(selected["selected"], 1)
        clean = review_workspace_model(evaluate_case(**clean_case()))
        self.assertEqual(clean["rows"], [])
        self.assertIsNone(clean["selected"])
        self.assertIsNone(clean["initial_focus"])
        self.assertIn("No diagnostics", clean["empty_state"])
        self.assertEqual(clean["status_label"], "READY")

    def test_workspace_rejects_bad_report_and_selection(self):
        for bad in (None, {}, {"schema": "other"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                checklist_text(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                review_workspace_model(bad)
        report = self.report()
        for selected in (-1, 2, "0", True):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                review_workspace_model(report, selected=selected)


if __name__ == "__main__":
    unittest.main()
