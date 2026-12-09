"""Behavioral tests for preserving pending edits and save acknowledgements."""
from copy import deepcopy
import importlib
from pathlib import Path
import unittest

from taxora.storage import VersionConflict
from taxora.return_entry_screen import EntryField, EntrySection

try:
    session_module = importlib.import_module("taxora.ui_session")
except ModuleNotFoundError:
    session_module = None


def snapshot(data, revision=1, year=2024):
    return {"tax_year": year, "revision": revision, "data": deepcopy(data),
            "digest": "a" * 64, "saved_at": "2026-12-01T00:00:00Z"}


class ReturnSessionTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(session_module, "The UI session state is not implemented")
        self.session = session_module.ReturnSession()
        self.path = Path(r"P:\AI Projects\Taxora-Workspaces\synthetic-session.taxora")
        self.initial = {
            "identity": {"name": "Synthetic Example HOA"},
            "inputs": {"interest_income": "1000.00"},
            "input_sources": {"interest_income": "Synthetic statement, page 1"},
            "carryforwards": {"loss": "77.00"},
            "custom": {"keep": ["yes"]},
        }
        self.session.load(self.path, 2024, "1120-H", snapshot(self.initial))

    def test_entry_screen_model_uses_current_session_context_and_inputs(self):
        sections = (EntrySection("income", "Income", (
            EntryField("interest_income", "Interest income", "Form 1120-H", "2"),
        )),)
        model = self.session.entry_screen_model(sections)
        self.assertEqual(model.tax_year, 2024)
        self.assertEqual(model.sections[0].fields[0].value, "1000.00")
        self.session.edit_input("interest_income", "bad")
        self.assertEqual(self.session.entry_screen_model(sections).focus, "interest_income")

    def test_entry_screen_model_requires_open_return(self):
        session = session_module.ReturnSession()
        with self.assertRaises(ValueError):
            session.entry_screen_model(())

    def test_new_year_starts_blank_without_implicit_zero_inputs(self):
        self.session.load(self.path, 2023, "1120-H", None)
        self.assertEqual(self.session.data, {})
        self.assertEqual(self.session.revision, 0)
        self.assertFalse(self.session.dirty)
        self.assertIsNone(self.session.begin_save())

    def test_edit_retains_unrelated_draft_data(self):
        self.session.edit_input("interest_income", "2000.00")
        data = self.session.data
        self.assertEqual(data["inputs"]["interest_income"], "2000.00")
        self.assertEqual(data["identity"], self.initial["identity"])
        self.assertEqual(data["carryforwards"], self.initial["carryforwards"])
        self.assertEqual(data["custom"], self.initial["custom"])
        self.assertTrue(self.session.dirty)

    def test_edit_review_persists_json_review_without_replacing_inputs(self):
        changed = self.session.edit_review("hoa_income_classification", {
            "association_type": "residential",
            "items": [{"label": "Assessments", "category": "assessment_residential",
                       "amount": "1000.00"}],
            "status": "qualifies",
        })
        self.assertTrue(changed)
        self.assertEqual(self.session.data["inputs"], self.initial["inputs"])
        self.assertEqual(self.session.data["reviews"]["hoa_income_classification"]["status"],
                         "qualifies")
        self.assertTrue(self.session.dirty)

    def test_edit_review_rejects_non_json_values(self):
        with self.assertRaises(ValueError):
            self.session.edit_review("hoa_income_classification", {"items": {1, 2}})

    def test_schedule_review_is_included_in_save_ticket_without_replacing_inputs(self):
        self.session.edit_review("form1065_schedules", {"k1_partners": [{"1": "10.00"}]})
        ticket = self.session.begin_save()
        self.assertIsNotNone(ticket)
        self.assertEqual(ticket.data["reviews"]["form1065_schedules"]["k1_partners"][0]["1"],
                         "10.00")
        self.assertEqual(ticket.data["inputs"], self.initial["inputs"])

    def test_identical_value_does_not_create_false_manual_override(self):
        changed = self.session.edit_input("interest_income", "1000.00")
        self.assertFalse(changed)
        self.assertFalse(self.session.dirty)
        self.assertEqual(self.session.data, self.initial)

    def test_manual_edit_preserves_prior_source_as_one_override(self):
        self.session.edit_input("interest_income", "2")
        self.session.edit_input("interest_income", "2000.00")
        data = self.session.data
        self.assertEqual(data["input_sources"]["interest_income"], "Manual entry")
        overrides = data["_source_overrides"]
        self.assertEqual(len(overrides), 1)
        self.assertEqual(overrides[0]["field"], "interest_income")
        self.assertEqual(overrides[0]["previous_value"], "1000.00")
        self.assertEqual(overrides[0]["previous_source"], "Synthetic statement, page 1")

    def test_clearing_input_removes_value_and_imported_source_label(self):
        self.session.edit_input("interest_income", "")
        self.assertNotIn("interest_income", self.session.data["inputs"])
        self.assertNotIn("interest_income", self.session.data["input_sources"])
        self.assertEqual(self.session.data["_source_overrides"][0]["previous_value"], "1000.00")

    def test_explicit_zero_is_retained_as_an_entered_value(self):
        self.session.edit_input("interest_income", "0")
        self.assertEqual(self.session.data["inputs"]["interest_income"], "0")
        self.assertEqual(self.session.data["input_sources"]["interest_income"], "Manual entry")

    def test_edits_invalidate_previous_calculation_evidence(self):
        data = deepcopy(self.initial)
        data["_calculation"] = {"input_digest": "old", "lines": {"tax": "1.00"}}
        self.session.load(self.path, 2024, "1120-H", snapshot(data))
        self.session.edit_input("interest_income", "2000.00")
        self.assertNotIn("_calculation", self.session.data)

    def test_returned_data_cannot_change_internal_state(self):
        data = self.session.data
        data["inputs"]["interest_income"] = "99999"
        self.assertEqual(self.session.data["inputs"]["interest_income"], "1000.00")
        self.assertFalse(self.session.dirty)

    def test_pending_save_coalesces_later_edits_without_mutating_ticket(self):
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        self.session.edit_input("interest_income", "3000")
        self.session.edit_input("interest_income", "4000")
        self.assertIsNone(self.session.begin_save())
        self.assertEqual(ticket.expected_revision, 1)
        self.assertEqual(ticket.data["inputs"]["interest_income"], "2000")
        self.assertEqual(self.session.data["inputs"]["interest_income"], "4000")

    def test_acknowledgement_preserves_newer_edits_and_advances_revision(self):
        self.session.edit_input("interest_income", "2000")
        first = self.session.begin_save()
        self.session.edit_input("interest_income", "3000")
        self.assertTrue(self.session.acknowledge(first, snapshot(first.data, revision=2)))
        self.assertEqual(self.session.revision, 2)
        self.assertEqual(self.session.data["inputs"]["interest_income"], "3000")
        self.assertTrue(self.session.dirty)
        self.assertFalse(self.session.can_navigate)
        second = self.session.begin_save()
        self.assertEqual(second.expected_revision, 2)
        self.assertEqual(second.data["inputs"]["interest_income"], "3000")
        self.session.acknowledge(second, snapshot(second.data, revision=3))
        self.assertFalse(self.session.dirty)
        self.assertTrue(self.session.can_navigate)

    def test_matching_acknowledgement_records_saved_calculation_evidence(self):
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        persisted = deepcopy(ticket.data)
        persisted["_calculation"] = {"input_digest": "current", "lines": {"tax": "570.00"}}
        self.session.acknowledge(ticket, snapshot(persisted, revision=2))
        self.assertEqual(self.session.data["_calculation"], persisted["_calculation"])
        self.assertFalse(self.session.dirty)

    def test_wrong_revision_acknowledgement_cannot_mark_edits_saved(self):
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        with self.assertRaises(session_module.InvalidSaveAcknowledgement):
            self.session.acknowledge(ticket, snapshot(ticket.data, revision=9))
        self.assertTrue(self.session.dirty)
        self.assertEqual(self.session.revision, 1)
        self.assertIsNone(self.session.pending)
        self.assertIsNotNone(self.session.save_error)

    def test_failed_save_keeps_edits_and_requires_explicit_retry(self):
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        problem = OSError("Synthetic temporary I/O failure")
        self.assertTrue(self.session.reject(ticket, problem))
        self.assertTrue(self.session.dirty)
        self.assertEqual(self.session.data["inputs"]["interest_income"], "2000")
        self.assertIs(self.session.save_error, problem)
        self.assertIsNone(self.session.begin_save())
        self.session.retry_save()
        retried = self.session.begin_save()
        self.assertEqual(retried.expected_revision, 1)
        self.assertEqual(retried.data["inputs"]["interest_income"], "2000")

    def test_conflict_cannot_be_blindly_retried_or_silently_discarded(self):
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        self.session.reject(ticket, VersionConflict(2024, 1, 2))
        with self.assertRaises(VersionConflict):
            self.session.retry_save()
        with self.assertRaises(session_module.PendingEditsError):
            self.session.load(self.path, 2023, "1120-H", None)
        self.assertEqual(self.session.data["inputs"]["interest_income"], "2000")
        self.assertEqual(self.session.context.tax_year, 2024)

    def test_navigation_is_blocked_until_the_last_edit_is_saved(self):
        self.session.edit_input("interest_income", "2000")
        with self.assertRaises(session_module.PendingEditsError):
            self.session.load(self.path, 2023, "1120-H", None)
        ticket = self.session.begin_save()
        with self.assertRaises(session_module.PendingEditsError):
            self.session.load(self.path, 2023, "1120-H", None, discard=True)
        self.session.acknowledge(ticket, snapshot(ticket.data, revision=2))
        self.session.load(self.path, 2023, "1120-H", None)
        self.assertEqual(self.session.context.tax_year, 2023)

    def test_late_acknowledgement_cannot_replace_an_explicitly_reloaded_context(self):
        self.session.edit_input("interest_income", "2000")
        old = self.session.begin_save()
        self.session.reject(old, OSError("Synthetic lost response"))
        other = {"inputs": {"interest_income": "55.00"}}
        self.session.load(self.path, 2023, "1120-H", snapshot(other, revision=7, year=2023),
                          discard=True)
        self.assertFalse(self.session.acknowledge(old, snapshot(old.data, revision=2)))
        self.assertEqual(self.session.context.tax_year, 2023)
        self.assertEqual(self.session.revision, 7)
        self.assertEqual(self.session.data, other)

    def test_invalid_existing_input_container_is_preserved_instead_of_overwritten(self):
        with self.assertRaises(ValueError):
            self.session.load(self.path, 2023, "1120-H",
                              snapshot({"inputs": ["legacy"]}, year=2023))
        self.assertEqual(self.session.context.tax_year, 2024)
        self.assertEqual(self.session.data, self.initial)

    def test_boolean_or_pre_2010_year_cannot_be_loaded(self):
        for year in (2009, True, "2024", 2024.0):
            with self.subTest(year=year), self.assertRaises(ValueError):
                self.session.load(self.path, year, "1120-H", None)
        self.assertEqual(self.session.context.tax_year, 2024)


    def test_wrong_payload_acknowledgement_keeps_unsaved_input(self):
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        wrong = deepcopy(ticket.data)
        wrong["inputs"]["interest_income"] = "9999"
        with self.assertRaises(session_module.InvalidSaveAcknowledgement):
            self.session.acknowledge(ticket, snapshot(wrong, revision=2))
        self.assertTrue(self.session.dirty)
        self.assertEqual(self.session.data["inputs"]["interest_income"], "2000")

    def test_non_integer_revision_acknowledgement_is_rejected(self):
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        with self.assertRaises(session_module.InvalidSaveAcknowledgement):
            self.session.acknowledge(ticket, snapshot(ticket.data, revision=2.0))
        self.assertEqual(self.session.revision, 1)
        self.assertTrue(self.session.dirty)

    def test_clear_cannot_abandon_unsaved_or_in_flight_changes(self):
        self.session.edit_input("interest_income", "2000")
        with self.assertRaises(session_module.PendingEditsError):
            self.session.clear()
        ticket = self.session.begin_save()
        with self.assertRaises(session_module.PendingEditsError):
            self.session.clear()
        self.session.acknowledge(ticket, snapshot(ticket.data, revision=2))
        self.session.clear()
        self.assertIsNone(self.session.context)
        self.assertEqual(self.session.data, {})

    def test_rebase_preserves_remote_inputs_unknown_data_and_local_edits(self):
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        self.session.reject(ticket, VersionConflict(2024, 1, 2))
        remote = deepcopy(self.initial)
        remote["inputs"]["other_income"] = "700"
        remote["input_sources"]["other_income"] = "Synthetic second statement"
        remote["new_extension"] = {"kept": True}
        changed = self.session.rebase(snapshot(remote, revision=2))
        self.assertEqual(changed, ("interest_income",))
        self.assertEqual(self.session.data["inputs"],
                         {"interest_income": "2000", "other_income": "700"})
        self.assertEqual(self.session.data["new_extension"], {"kept": True})
        self.assertEqual(self.session.data["input_sources"]["other_income"],
                         "Synthetic second statement")
        self.assertEqual(self.session.begin_save().expected_revision, 2)

    def test_same_field_conflict_requires_explicit_review_before_overwrite(self):
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        self.session.reject(ticket, VersionConflict(2024, 1, 2))
        remote = deepcopy(self.initial)
        remote["inputs"]["interest_income"] = "3000"
        remote["input_sources"]["interest_income"] = "Synthetic corrected statement"
        with self.assertRaises(session_module.ConflictingFieldsError) as caught:
            self.session.rebase(snapshot(remote, revision=2))
        self.assertEqual(caught.exception.fields, ("interest_income",))
        self.assertEqual(self.session.revision, 1)
        self.assertEqual(self.session.data["inputs"]["interest_income"], "2000")
        self.session.rebase(snapshot(remote, revision=2), overwrite_conflicts=True)
        self.assertEqual(self.session.data["inputs"]["interest_income"], "2000")
        record = self.session.data["_source_overrides"][-1]
        self.assertEqual(record["previous_value"], "3000")
        self.assertEqual(record["previous_source"], "Synthetic corrected statement")
        self.assertEqual(record["replacement_kind"], "confirmed conflict resolution")

    def test_rebase_uses_last_saved_batch_as_base_even_with_newer_edits(self):
        self.session.edit_input("interest_income", "2000")
        first = self.session.begin_save()
        self.session.edit_input("interest_income", "4000")
        self.session.acknowledge(first, snapshot(first.data, revision=2))
        second = self.session.begin_save()
        self.session.reject(second, VersionConflict(2024, 2, 3))
        remote = deepcopy(first.data)
        remote["inputs"]["other_income"] = "12"
        self.session.rebase(snapshot(remote, revision=3))
        self.assertEqual(self.session.data["inputs"]["interest_income"], "4000")
        self.assertEqual(self.session.data["inputs"]["other_income"], "12")
        self.assertEqual(len(self.session.data["_source_overrides"]), 1)
        self.assertEqual(self.session.begin_save().expected_revision, 3)

    def test_rebase_preserves_locally_cleared_values(self):
        self.session.edit_input("interest_income", "")
        ticket = self.session.begin_save()
        self.session.reject(ticket, VersionConflict(2024, 1, 2))
        remote = deepcopy(self.initial)
        remote["extension"] = "remote"
        self.session.rebase(snapshot(remote, revision=2))
        self.assertNotIn("interest_income", self.session.inputs)
        self.assertNotIn("interest_income", self.session.input_sources)
        self.assertEqual(self.session.data["extension"], "remote")


    def test_saved_form_must_match_the_context_before_loading(self):
        different = deepcopy(self.initial)
        different["form"] = "1065"
        with self.assertRaises(ValueError):
            self.session.load(self.path, 2024, "1120-H", snapshot(different))
        self.assertEqual(self.session.context.form, "1120-H")
        self.assertEqual(self.session.data, self.initial)

    def test_rebase_cannot_cross_return_forms_even_after_conflict_confirmation(self):
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        self.session.reject(ticket, VersionConflict(2024, 1, 2))
        remote = deepcopy(self.initial)
        remote["form"] = "1065"
        before = self.session.data
        for confirmed in (False, True):
            with self.subTest(confirmed=confirmed), self.assertRaises(ValueError):
                self.session.rebase(snapshot(remote, revision=2),
                                    overwrite_conflicts=confirmed)
        self.assertEqual(self.session.context.form, "1120-H")
        self.assertEqual(self.session.revision, 1)
        self.assertEqual(self.session.data, before)
        self.assertIsInstance(self.session.save_error, VersionConflict)

    def test_acknowledgement_distinguishes_boolean_from_integer_in_unknown_data(self):
        data = deepcopy(self.initial)
        data["custom"]["flags"] = [True]
        self.session.load(self.path, 2024, "1120-H", snapshot(data))
        self.session.edit_input("interest_income", "2000")
        ticket = self.session.begin_save()
        returned = deepcopy(ticket.data)
        returned["custom"]["flags"][0] = 1
        with self.assertRaises(session_module.InvalidSaveAcknowledgement):
            self.session.acknowledge(ticket, snapshot(returned, revision=2))
        self.assertIs(self.session.data["custom"]["flags"][0], True)
        self.assertEqual(self.session.revision, 1)
        self.assertTrue(self.session.dirty)


    def test_new_draft_save_ticket_records_the_selected_return_form(self):
        self.session.load(self.path, 2023, "1065", None)
        self.session.edit_input("ordinary_income", "120.00")
        ticket = self.session.begin_save()
        self.assertEqual(ticket.data.get("form"), "1065")
        self.assertEqual(ticket.data["inputs"], {"ordinary_income": "120.00"})
        self.session.acknowledge(ticket, snapshot(ticket.data, revision=1, year=2023))
        self.assertEqual(self.session.data["form"], "1065")

    def test_unmarked_saved_draft_cannot_be_loaded_under_an_arbitrary_form(self):
        with self.assertRaises(ValueError):
            self.session.load(self.path, 2024, "1040", snapshot(self.initial))
        self.assertEqual(self.session.context.form, "1120-H")
        self.assertEqual(self.session.data, self.initial)

    def test_rebase_rejects_removal_of_an_established_form(self):
        for form in ("1120-H", "1040"):
            for confirmed in (False, True):
                with self.subTest(form=form, confirmed=confirmed):
                    base = deepcopy(self.initial)
                    base["form"] = form
                    session = session_module.ReturnSession()
                    session.load(self.path, 2024, form, snapshot(base))
                    session.edit_input("interest_income", "2000")
                    ticket = session.begin_save()
                    session.reject(ticket, VersionConflict(2024, 1, 2))
                    before = session.data
                    remote = deepcopy(base)
                    del remote["form"]
                    with self.assertRaises(ValueError):
                        session.rebase(snapshot(remote, revision=2),
                                       overwrite_conflicts=confirmed)
                    self.assertEqual(session.data, before)
                    self.assertEqual(session.revision, 1)
                    self.assertEqual(session.context.form, form)
                    self.assertIsInstance(session.save_error, VersionConflict)

    def test_metadata_submission_preserves_unrelated_external_changes(self):
        self.assertTrue(hasattr(session_module, "client_changes"),
                        "Changed-field metadata submission is not implemented")
        original = {"client_code": "SYN", "display_name": "Old synthetic name",
                    "preparer": "Preparer A", "reviewer": "Reviewer A"}
        submitted = {**original, "display_name": "New synthetic name"}
        latest = {**original, "reviewer": "Reviewer B"}
        changes = session_module.client_changes(original, submitted)
        latest.update(changes)
        self.assertEqual(changes, {"display_name": "New synthetic name"})
        self.assertEqual(latest["reviewer"], "Reviewer B")
        self.assertEqual(latest["display_name"], "New synthetic name")

    def test_metadata_noop_has_no_write_fields_and_protects_identity(self):
        self.assertTrue(hasattr(session_module, "client_changes"),
                        "Changed-field metadata submission is not implemented")
        original = {"client_code": "SYN", "display_name": "Synthetic",
                    "preparer": "", "reviewer": ""}
        self.assertEqual(session_module.client_changes(original, dict(original)), {})
        for submitted in ({"client_number": "OTHER"}, {"client_id": "OTHER"},
                          {"entity_type": "Other"}, {"reviewer": 1}):
            with self.subTest(submitted=submitted), self.assertRaises(ValueError):
                session_module.client_changes(original, submitted)


    def test_worksheet_rows_follow_return_order_without_changing_engine_evidence(self):
        self.assertTrue(hasattr(session_module, "worksheet_rows"),
                        "Return worksheet ordering is not implemented")
        ordered = ["line8", "line16", "line17", "line18", "line19", "line20",
                   "tax_after_credits", "line22", "line23g", "line24", "line25"]
        topological = ["line16", "line18", "line23g", "line8", "line17", "line19",
                       "line20", "tax_after_credits", "line22", "line24", "line25"]
        result = {"tax_year": 2024, "form": "1120-H",
                  "lines": {key: str(index) for index, key in enumerate(topological)},
                  "trace": {key: {"label": "Line " + key.removeprefix("line") + ": description",
                                  "sources": ["official-source"],
                                  "inputs": ["interest"]} for key in topological}}
        before = deepcopy(result)
        rows = session_module.worksheet_rows(result)
        self.assertEqual([row[0] for row in rows], ordered)
        self.assertEqual(dict((key, amount) for key, label, amount in rows),
                         result["lines"])
        self.assertEqual(result, before)
        other = deepcopy(result)
        other["form"] = "1040"
        self.assertEqual([row[0] for row in session_module.worksheet_rows(other)],
                         topological)

    def test_worksheet_labels_strip_only_their_own_line_prefix(self):
        self.assertTrue(hasattr(session_module, "worksheet_rows"),
                        "Return worksheet ordering is not implemented")
        result = {"form": "1120-H", "lines": {"line8": "1", "line16": "2",
                  "line17": "3", "line18": "4", "line23g": "5", "line24": "6",
                  "tax_after_credits": "7", "extension": "8"},
                  "trace": {"line8": {"label": "Line 80: Leave this reference"},
                            "line16": {"label": "Line 16 - Total deductions"},
                            "line17": {"label": "Taxable income"},
                            "line18": {"label": "Line 18"},
                            "line23g": {"label": "Line 23g: Total payments"},
                            "line24": {"label": "Line 24 \u2014 Amount owed"},
                            "tax_after_credits": {"label": "Tax after credits"}}}
        rows = {key: label for key, label, amount in session_module.worksheet_rows(result)}
        self.assertEqual(rows["line8"], "Line 80: Leave this reference")
        self.assertEqual(rows["line16"], "Total deductions")
        self.assertEqual(rows["line17"], "Taxable income")
        self.assertEqual(rows["line18"], "Line 18")
        self.assertEqual(rows["line23g"], "Total payments")
        self.assertEqual(rows["line24"], "Amount owed")
        self.assertEqual(rows["tax_after_credits"], "Tax after credits")
        self.assertEqual(rows["extension"], "extension")

    def test_worksheet_labels_match_installed_core_number_prefixes(self):
        result = {"form": "1120-H",
                  "lines": {"line23g": "200.00", "line16": "90.25", "line8": "1000.10"},
                  "trace": {"line8": {"label": "8  Gross income, excluding exempt function income"},
                            "line16": {"label": "16  Total deductions"},
                            "line23g": {"label": "23g  Total payments"}}}
        before = deepcopy(result)
        self.assertEqual(session_module.worksheet_rows(result),
                         [("line8", "Gross income, excluding exempt function income", "1000.10"),
                          ("line16", "Total deductions", "90.25"),
                          ("line23g", "Total payments", "200.00")])
        self.assertEqual(result, before)


if __name__ == "__main__":
    unittest.main()
