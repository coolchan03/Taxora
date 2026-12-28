import json
import unittest

from taxora.diagnostics import DiagnosticError
from taxora.filing_readiness import evaluate_case
from taxora.filing_state import (
    EFILE_AVAILABLE,
    EFILE_STATES,
    REPORT_SCHEMA,
    SCHEMA,
    STATES,
    efiling_status,
    filing_state_for_report,
    filing_state_label,
    new_filing_state,
    record_approved,
    record_calculated,
    record_checked,
    record_efile_acknowledgment,
    record_printed,
    record_reviewed,
    record_transmission,
    submit_efile,
)

DIGEST = "a" * 64


def draft():
    return new_filing_state(client_id="client-1", return_id="return-2025", tax_year=2025, form="1040")


def calculated():
    return record_calculated(draft(), revision=3, digest=DIGEST, calculated_at="2026-12-25T10:00:00Z")


def checked():
    return record_checked(calculated(), checker="Casey Checker", checked_at="2026-12-25T10:05:00Z")


def reviewed():
    return record_reviewed(checked(), reviewer="Riley Reviewer", reviewed_at="2026-12-25T10:10:00Z")


def approved():
    return record_approved(reviewed(), approver="Avery Approver", approved_at="2026-12-25T10:15:00Z")


def transmitted():
    return record_transmission(approved(), transporter="Authorized Provider", submission_id="SUB-1",
                               transmitted_at="2026-12-25T10:20:00Z", transporter_authorized=True)


def assert_refused(test, call, form, line=None):
    with test.assertRaises(DiagnosticError) as caught:
        call()
    test.assertEqual(caught.exception.diagnostic.form, form)
    if line is not None:
        test.assertEqual(caught.exception.diagnostic.line, line)
    test.assertTrue(caught.exception.diagnostic.message)
    test.assertTrue(caught.exception.diagnostic.fix)
    return caught.exception


class FilingStateModelTests(unittest.TestCase):
    def test_new_state_is_draft_and_efiling_is_not_available(self):
        state = draft()
        self.assertEqual(state["schema"], SCHEMA)
        self.assertEqual(state["state"], "draft")
        self.assertIsNone(state["attempt"])
        self.assertTrue(all(value is None for value in state["evidence"].values()))
        self.assertEqual(state["efile"]["status"], "not_submitted")
        self.assertFalse(state["efile"]["available"])
        self.assertFalse(state["e_file_available"])
        self.assertEqual(state["history"], [])
        self.assertEqual(len(state["state_digest"]), 64)
        self.assertIn("draft", STATES)
        for name in ("calculated", "checked", "reviewed", "printed", "approved", "filed"):
            self.assertIn(name, STATES)
            self.assertIn(name, state["evidence"])
        self.assertEqual(set(EFILE_STATES), {"not_submitted", "transmitted", "accepted", "rejected"})
        self.assertFalse(EFILE_AVAILABLE)
        status = efiling_status()
        self.assertFalse(status["available"])
        self.assertEqual(status["status"], "not_available")
        self.assertIn("no authorized e-file transmitter", status["message"])
        self.assertTrue(status["requirements"])
        self.assertIn("Draft, not calculated.", filing_state_label(state))
        self.assertIn("E-filing is not available", filing_state_label(state))

    def test_steps_require_evidence_and_append_history_without_mutating_old_records(self):
        states = [draft()]
        first = record_calculated(states[0], revision=3, digest=DIGEST,
                                  calculated_at="2026-12-25T10:00:00Z")
        self.assertEqual(states[0]["state"], "draft")
        self.assertEqual(states[0]["history"], [])
        self.assertEqual(first["state"], "calculated")
        self.assertEqual(first["attempt"], {"revision": 3, "digest": DIGEST})
        self.assertEqual(first["evidence"]["calculated"]["revision"], 3)
        states.append(first)
        second = record_checked(first, checker="Casey Checker", checked_at="2026-12-25T10:05:00Z")
        self.assertEqual(second["state"], "checked")
        self.assertEqual(second["evidence"]["checked"]["checker"], "Casey Checker")
        self.assertEqual(second["evidence"]["checked"]["revision"], 3)
        states.append(second)
        third = record_reviewed(second, reviewer="Riley Reviewer", reviewed_at="2026-12-25T10:10:00Z")
        self.assertEqual(third["state"], "reviewed")
        self.assertEqual(third["evidence"]["reviewed"]["reviewer"], "Riley Reviewer")
        states.append(third)
        fourth = record_approved(third, approver="Avery Approver", approved_at="2026-12-25T10:15:00Z")
        self.assertEqual(fourth["state"], "approved")
        self.assertEqual(fourth["evidence"]["approved"]["approver"], "Avery Approver")
        states.append(fourth)
        self.assertEqual([event["event"] for event in fourth["history"]],
                         ["calculated", "checked", "reviewed", "approved"])
        self.assertEqual([event["seq"] for event in fourth["history"]], [1, 2, 3, 4])
        self.assertIn("Approved, not filed.", filing_state_label(fourth))
        self.assertIn("E-filing is not available", filing_state_label(fourth))
        self.assertEqual(len({state["state_digest"] for state in states}), len(states))
        for older, newer in zip(states, states[1:]):
            self.assertLess(len(older["history"]), len(newer["history"]))
            self.assertEqual(newer["history"][:len(older["history"])], older["history"])
        self.assertNotIn("filed", fourth["state"])
        self.assertIsNone(fourth["evidence"]["filed"])

    def test_out_of_order_repeated_and_stale_events_are_refused(self):
        error = assert_refused(self, lambda: record_checked(draft(), checker="Casey",
                                                            checked_at="2026-12-25T10:05:00Z"),
                               "Filing state", "checked")
        self.assertIn("calculated before", error.diagnostic.message)
        assert_refused(self, lambda: record_reviewed(calculated(), reviewer="Riley",
                                                     reviewed_at="2026-12-25T10:10:00Z"),
                       "Filing state", "reviewed")
        assert_refused(self, lambda: record_approved(checked(), approver="Avery",
                                                     approved_at="2026-12-25T10:15:00Z"),
                       "Filing state", "approved")
        assert_refused(self, lambda: record_efile_acknowledgment(
            reviewed(), transporter="P", submission_id="SUB-1", disposition="accepted",
            acknowledged_at="2026-12-25T11:00:00Z", transporter_authorized=True),
            "E-filing", "acknowledgment")
        calc = calculated()
        assert_refused(self, lambda: record_calculated(calc, revision=4, digest=DIGEST,
                                                       calculated_at="2026-12-25T10:00:00Z"),
                       "Filing state", "calculated")
        assert_refused(self, lambda: record_checked(calc, checker="Casey",
                                                    checked_at="2026-12-25T10:05:00Z", revision=2),
                       "Filing state", "revision")
        assert_refused(self, lambda: record_checked(calc, checker="Casey",
                                                    checked_at="2026-12-25T10:05:00Z", digest="b" * 64),
                       "Filing state", "digest")
        chk = checked()
        assert_refused(self, lambda: record_checked(chk, checker="Casey",
                                                    checked_at="2026-12-25T10:06:00Z"),
                       "Filing state", "checked")
        rev = reviewed()
        assert_refused(self, lambda: record_reviewed(rev, reviewer="Riley",
                                                     reviewed_at="2026-12-25T10:11:00Z"),
                       "Filing state", "reviewed")
        appr = approved()
        assert_refused(self, lambda: record_approved(appr, approver="Avery",
                                                     approved_at="2026-12-25T10:16:00Z"),
                       "Filing state", "approved")
        assert_refused(self, lambda: record_printed(calculated(), printed_at="2026-12-25T10:30:00Z",
                                                    digest="c" * 64),
                       "Filing state", "digest")
        self.assertEqual(appr["state"], "approved")

    def test_printing_never_advances_review_approval_or_filing(self):
        printed = record_printed(calculated(), printed_at="2026-12-25T10:30:00Z")
        self.assertEqual(printed["state"], "printed")
        self.assertIsNone(printed["evidence"]["checked"])
        self.assertIsNone(printed["evidence"]["reviewed"])
        self.assertIsNone(printed["evidence"]["approved"])
        self.assertIsNone(printed["evidence"]["filed"])
        self.assertFalse(printed["evidence"]["printed"]["filed"])
        self.assertIn("not checked, reviewed or filed", filing_state_label(printed))
        assert_refused(self, lambda: record_approved(printed, approver="Avery",
                                                     approved_at="2026-12-25T10:35:00Z"),
                       "Filing state", "approved")
        assert_refused(self, lambda: record_efile_acknowledgment(
            printed, transporter="P", submission_id="SUB-1", disposition="accepted",
            acknowledged_at="2026-12-25T11:00:00Z", transporter_authorized=True),
            "E-filing", "acknowledgment")
        assert_refused(self, lambda: record_printed(printed, printed_at="2026-12-25T10:31:00Z"),
                       "Filing state", "printed")
        reviewed_printed = record_printed(reviewed(), printed_at="2026-12-25T10:32:00Z")
        self.assertEqual(reviewed_printed["state"], "reviewed")
        self.assertIsNotNone(reviewed_printed["evidence"]["printed"])
        self.assertIn("printed copy is not a filing", filing_state_label(reviewed_printed))
        approved_printed = record_approved(reviewed_printed, approver="Avery",
                                           approved_at="2026-12-25T10:35:00Z")
        self.assertEqual(approved_printed["state"], "approved")
        assert_refused(self, lambda: record_printed(approved_printed, printed_at="2026-12-25T10:36:00Z"),
                       "Filing state", "printed")

    def test_submit_efile_always_refuses_and_sets_nothing(self):
        for value in (None, draft(), calculated(), approved()):
            error = assert_refused(self, lambda value=value: submit_efile(value), "E-filing", "submit")
            self.assertIn("no authorized e-file transmitter", error.diagnostic.message)
            self.assertIn("E-filing is not available", error.diagnostic.message)
            self.assertIn("authorized e-file provider", error.diagnostic.fix)
        approved_state = approved()
        with self.assertRaises(DiagnosticError):
            submit_efile(approved_state)
        self.assertEqual(approved_state["state"], "approved")
        self.assertEqual(approved_state["efile"]["status"], "not_submitted")
        self.assertIsNone(approved_state["evidence"]["filed"])

    def test_unauthorized_or_fabricated_acknowledgment_is_refused(self):
        appr = approved()
        for kwargs in (
            {"transporter": "Unknown", "submission_id": "SUB-1", "disposition": "accepted",
             "acknowledged_at": "2026-12-25T11:00:00Z"},
            {"transporter": "Unknown", "submission_id": "SUB-1", "disposition": "accepted",
             "acknowledged_at": "2026-12-25T11:00:00Z", "transporter_authorized": False},
            {"transporter": "Unknown", "submission_id": "SUB-1", "disposition": "accepted",
             "acknowledged_at": "2026-12-25T11:00:00Z", "transporter_authorized": "yes"},
        ):
            with self.subTest(kwargs=kwargs):
                assert_refused(self, lambda kwargs=kwargs: record_efile_acknowledgment(appr, **kwargs),
                               "E-filing", "acknowledgment")
        assert_refused(self, lambda: record_efile_acknowledgment(
            appr, transporter="P", submission_id="SUB-1", disposition="maybe",
            acknowledged_at="2026-12-25T11:00:00Z", transporter_authorized=True),
            "E-filing", "disposition")
        assert_refused(self, lambda: record_efile_acknowledgment(
            appr, transporter=" ", submission_id="SUB-1", disposition="accepted",
            acknowledged_at="2026-12-25T11:00:00Z", transporter_authorized=True),
            "E-filing", "transporter")
        assert_refused(self, lambda: record_transmission(
            appr, transporter="Unknown", submission_id="SUB-1",
            transmitted_at="2026-12-25T10:20:00Z"),
            "E-filing", "transmitter")
        self.assertEqual(appr["state"], "approved")
        self.assertEqual(appr["efile"]["status"], "not_submitted")
        self.assertEqual(len(appr["history"]), 4)

    def test_authorized_external_acknowledgment_can_set_accepted_and_filed(self):
        moved = transmitted()
        self.assertEqual(moved["state"], "approved")
        self.assertEqual(moved["efile"]["status"], "transmitted")
        self.assertEqual(moved["efile"]["submission_id"], "SUB-1")
        self.assertTrue(moved["efile"]["transporter_authorized"])
        filed = record_efile_acknowledgment(
            moved, transporter="Authorized Provider", submission_id="SUB-1", disposition="accepted",
            acknowledged_at="2026-12-25T11:00:00Z", transporter_authorized=True)
        self.assertEqual(filed["state"], "filed")
        self.assertEqual(filed["efile"]["status"], "accepted")
        self.assertEqual(filed["efile"]["submission_id"], "SUB-1")
        self.assertEqual(filed["evidence"]["filed"]["disposition"], "accepted")
        self.assertEqual([event["event"] for event in filed["history"]][-2:], ["transmitted", "accepted"])
        label = filing_state_label(filed)
        self.assertIn("Filed: accepted by an authorized e-file provider", label)
        self.assertIn("Taxora did not transmit it", label)
        self.assertIn("E-filing is not available", label)
        assert_refused(self, lambda: record_efile_acknowledgment(
            filed, transporter="Authorized Provider", submission_id="SUB-1", disposition="accepted",
            acknowledged_at="2026-12-25T11:05:00Z", transporter_authorized=True),
            "E-filing", "acknowledgment")
        assert_refused(self, lambda: record_printed(filed, printed_at="2026-12-25T11:10:00Z"),
                       "Filing state", "printed")
        direct = record_efile_acknowledgment(
            approved(), transporter="Authorized Provider", submission_id="SUB-9", disposition="accepted",
            acknowledged_at="2026-12-25T11:00:00Z", transporter_authorized=True)
        self.assertEqual(direct["state"], "filed")
        self.assertEqual(direct["efile"]["status"], "accepted")
        self.assertIsNone(direct["efile"]["transmitted_at"])
        assert_refused(self, lambda: record_efile_acknowledgment(
            moved, transporter="Authorized Provider", submission_id="SUB-2", disposition="accepted",
            acknowledged_at="2026-12-25T11:00:00Z", transporter_authorized=True),
            "E-filing", "submission_id")

    def test_rejection_needs_reason_and_does_not_set_filed(self):
        moved = transmitted()
        assert_refused(self, lambda: record_efile_acknowledgment(
            moved, transporter="Authorized Provider", submission_id="SUB-1", disposition="rejected",
            acknowledged_at="2026-12-25T11:00:00Z", transporter_authorized=True),
            "E-filing", "reason")
        rejected = record_efile_acknowledgment(
            moved, transporter="Authorized Provider", submission_id="SUB-1", disposition="rejected",
            acknowledged_at="2026-12-25T11:00:00Z", transporter_authorized=True,
            reason="Business rule F1040-123 failed.")
        self.assertEqual(rejected["efile"]["status"], "rejected")
        self.assertEqual(rejected["efile"]["reason"], "Business rule F1040-123 failed.")
        self.assertEqual(rejected["state"], "approved")
        self.assertIsNone(rejected["evidence"]["filed"])
        self.assertNotIn("Filed:", filing_state_label(rejected))
        assert_refused(self, lambda: record_efile_acknowledgment(
            rejected, transporter="Authorized Provider", submission_id="SUB-1", disposition="accepted",
            acknowledged_at="2026-12-25T11:05:00Z", transporter_authorized=True),
            "E-filing", "acknowledgment")
        assert_refused(self, lambda: record_transmission(
            rejected, transporter="Authorized Provider", submission_id="SUB-1",
            transmitted_at="2026-12-25T11:10:00Z", transporter_authorized=True),
            "E-filing", "submission_id")
        resent = record_transmission(
            rejected, transporter="Authorized Provider", submission_id="SUB-2",
            transmitted_at="2026-12-25T11:10:00Z", transporter_authorized=True)
        self.assertEqual(resent["efile"]["status"], "transmitted")
        self.assertEqual(resent["efile"]["submission_id"], "SUB-2")
        refiled = record_efile_acknowledgment(
            resent, transporter="Authorized Provider", submission_id="SUB-2", disposition="accepted",
            acknowledged_at="2026-12-25T11:20:00Z", transporter_authorized=True)
        self.assertEqual(refiled["state"], "filed")
        self.assertEqual(refiled["efile"]["status"], "accepted")

    def test_bad_inputs_raise_structured_refusals(self):
        for call in (
            lambda: new_filing_state(client_id=" ", return_id="r", tax_year=2025),
            lambda: new_filing_state(client_id="c", return_id="r", tax_year=1999),
            lambda: new_filing_state(client_id="c", return_id="r", tax_year=2025, form=7),
            lambda: record_calculated(draft(), revision=0, digest=DIGEST,
                                      calculated_at="2026-12-25T10:00:00Z"),
            lambda: record_calculated(draft(), revision=True, digest=DIGEST,
                                      calculated_at="2026-12-25T10:00:00Z"),
            lambda: record_calculated(draft(), revision=1, digest=" ",
                                      calculated_at="2026-12-25T10:00:00Z"),
            lambda: record_calculated(draft(), revision=1, digest=DIGEST,
                                      calculated_at="not a date"),
            lambda: record_checked(calculated(), checker=" ", checked_at="2026-12-25T10:05:00Z"),
            lambda: record_reviewed(checked(), reviewer=" ", reviewed_at="2026-12-25T10:10:00Z"),
            lambda: record_approved(reviewed(), approver=" ", approved_at="2026-12-25T10:15:00Z"),
            lambda: record_printed(calculated(), printed_at="2026-12-25T10:20:00Z", copy=" "),
            lambda: record_transmission(approved(), transporter="P", submission_id=" ",
                                        transmitted_at="2026-12-25T10:20:00Z",
                                        transporter_authorized=True),
            lambda: record_calculated({"schema": "other"}, revision=1, digest=DIGEST,
                                      calculated_at="2026-12-25T10:00:00Z"),
            lambda: filing_state_label({"schema": "other"}),
        ):
            with self.subTest(call=call):
                with self.assertRaises(DiagnosticError) as caught:
                    call()
                self.assertTrue(caught.exception.diagnostic.form)
                self.assertTrue(caught.exception.diagnostic.fix)
        self.assertEqual(record_calculated(draft(), revision="A", digest=DIGEST,
                                           calculated_at="2026-12-25")["attempt"]["revision"], "A")


def readiness_case(**overrides):
    case = {
        "client_id": "client-1",
        "return_id": "return-2025",
        "tax_year": 2025,
        "form": "1040",
        "result": {"form": "1040", "tax_year": 2025, "component_reconciled": True,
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


class ReadinessReportFilingStateTests(unittest.TestCase):
    def test_report_filing_state_is_derived_from_the_checklist(self):
        clean = evaluate_case(**readiness_case())
        section = clean["filing_state"]
        self.assertEqual(section["schema"], REPORT_SCHEMA)
        self.assertEqual(section["state"], "reviewed")
        self.assertTrue(section["calculated"])
        self.assertTrue(section["checked"])
        self.assertTrue(section["reviewed"])
        self.assertFalse(section["printed"])
        self.assertFalse(section["approved"])
        self.assertFalse(section["filed"])
        self.assertFalse(section["e_file_available"])
        self.assertFalse(section["efile"]["available"])
        self.assertIn("Reviewed, not approved.", section["label"])
        self.assertIn("E-filing is not available", section["label"])
        self.assertTrue(clean["fileable"])
        self.assertFalse(clean["can_efile"])
        self.assertEqual(filing_state_label(clean), section["label"])
        json.dumps(clean)

        unchecked = evaluate_case(**readiness_case(review=None))
        self.assertFalse(unchecked["fileable"])
        self.assertEqual(unchecked["filing_state"]["state"], "checked")
        self.assertTrue(unchecked["filing_state"]["checked"])
        self.assertFalse(unchecked["filing_state"]["reviewed"])
        self.assertIn("Checked, not reviewed.", filing_state_label(unchecked))

        blocked = evaluate_case(**readiness_case(diagnostics=("Review line 16.",)))
        self.assertEqual(blocked["filing_state"]["state"], "calculated")
        self.assertFalse(blocked["filing_state"]["checked"])
        self.assertIn("Calculated, not checked.", filing_state_label(blocked))

        missing = evaluate_case(**readiness_case(result=None))
        self.assertEqual(missing["filing_state"]["state"], "draft")
        self.assertFalse(missing["filing_state"]["calculated"])
        self.assertIn("Draft, not calculated.", filing_state_label(missing))

        error = evaluate_case(**readiness_case(result="not a mapping"))
        self.assertEqual(error["filing_state"]["state"], "draft")
        self.assertFalse(error["fileable"])

    def test_readiness_report_never_claims_printed_approved_or_filed(self):
        cases = [
            evaluate_case(**readiness_case()),
            evaluate_case(**readiness_case(review=None)),
            evaluate_case(**readiness_case(result=None)),
            evaluate_case(**readiness_case(attachments=["Schedule 1"], required_attachments=["Form 8949"])),
        ]
        for report in cases:
            section = report["filing_state"]
            self.assertFalse(section["printed"])
            self.assertFalse(section["approved"])
            self.assertFalse(section["filed"])
            self.assertNotEqual(section["state"], "printed")
            self.assertNotEqual(section["state"], "approved")
            self.assertNotEqual(section["state"], "filed")
            self.assertFalse(section["efile"]["available"])
            self.assertNotEqual(section["efile"]["status"], "accepted")
            self.assertNotIn("Filed:", section["label"])
            self.assertNotIn("Approved, not filed", section["label"])
            self.assertIn("E-filing is not available", section["label"])
            self.assertFalse(report["can_efile"])

    def test_filing_state_for_report_direct(self):
        checklist = [
            {"id": "identity", "ok": True}, {"id": "calculation", "ok": True},
            {"id": "unsupported_forms", "ok": True}, {"id": "attachments", "ok": True},
            {"id": "blockers", "ok": False}, {"id": "review", "ok": True},
        ]
        section = filing_state_for_report(checklist, has_calculation=True)
        self.assertEqual(section["state"], "calculated")
        self.assertFalse(section["checked"])
        self.assertFalse(section["reviewed"])
        self.assertEqual(filing_state_for_report(None, has_calculation=False)["state"], "draft")
        section["efile"]["requirements"].append("mutated")
        self.assertNotIn("mutated", efiling_status()["requirements"])


if __name__ == "__main__":
    unittest.main()
