"""Agent 4 acceptance tests for fail-closed reviewed Form 1040 packages."""
import unittest
import hashlib
import json

from taxora.diagnostics import DiagnosticError
from taxora.package_assembly import assemble_2025_1040_draft_package


class Agent4ReturnPackageTests(unittest.TestCase):
    def reviewed(self, schedules):
        input_digest = hashlib.sha256(b"synthetic-current-inputs").hexdigest()
        digests = {key: {"status": "reviewed", "input_digest": input_digest,
                         "result_digest": hashlib.sha256(json.dumps(
                             value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()}
                   for key, value in schedules.items()}
        return input_digest, digests

    def result(self, **changes):
        result = {
            "form": "1040", "tax_year": 2025, "jurisdiction": "US",
            "lines": {"2b": "100.00", "3b": "20.00", "8": "0.00",
                      "9": "120.00", "11a": "120.00", "11b": "120.00"},
            "reviewed_schedules": {"schedule2": {"21": "0.00"}},
            "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                             "message": "Some return coverage remains unavailable."}],
            "can_file": False,
        }
        result.update(changes)
        if "input_digest" not in result:
            result["input_digest"] = hashlib.sha256(b"synthetic-current-inputs").hexdigest()
        return result

    def assemble(self, result):
        return assemble_2025_1040_draft_package(
            result, current_input_digest=result["input_digest"],
            reviewed_source_digests=self.reviewed(result["reviewed_schedules"])[1])

    def test_mixed_reviewed_schedules_are_deterministic_in_catalog_order(self):
        result = self.result(reviewed_schedules={
            "schedule3": {"8": "25.00", "15": "25.00"},
            "schedule2": {"3": "0.00", "21": "10.00"},
            "schedule1_income": {"line8": "5.00", "line4": "0.00"},
        }, lines={"2b": "100.00", "3b": "20.00", "8": "5.00",
                  "17": "0.00", "20": "25.00", "23": "10.00",
                  "31": "25.00", "9": "125.00",
                  "11a": "125.00", "11b": "125.00"})
        package = self.assemble(result)
        names = [a["name"] for a in package["attachments"]]
        self.assertEqual(names, ["Schedule 1", "Schedule 2", "Schedule 3"])
        self.assertEqual([a["sequence"] for a in package["attachments"]], [1, 3, 4])
        ids = [p["id"] for p in package["pages"]] + [a["id"] for a in package["attachments"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len({p["sequence"] for p in package["pages"]}), len(package["pages"]))
        self.assertEqual(package["attachments"][0]["page_id"], "schedule-01-schedule1_income-page-1")
        self.assertIn("diagnostic-1", [p["id"] for p in package["pages"]])
        self.assertFalse(package["fileable"])
        self.assertFalse(package["return_complete"])

    def test_missing_partial_or_unreviewed_source_blocks_package(self):
        good = self.result(reviewed_schedules={"schedule1_income": {"line8": "0.00", "line4": "0.00"}},
                           lines={"2b": "0.00", "3b": "0.00", "8": "0.00",
                                  "9": "0.00", "11a": "0.00", "11b": "0.00"})
        for candidate in (
            self.result(),
            self.result(reviewed_schedules={"schedule2": {"21": "0.00"},
                                            "schedule3": {"8": "1.00"}}),
            {**good, "stale": True},
            {**good, "unreviewed_sources": ["schedule1_income"]},
        ):
            with self.subTest(candidate=candidate), self.assertRaises(DiagnosticError):
                self.assemble(candidate)

    def test_form1040_line_reconciliation_required(self):
        result = self.result(
            reviewed_schedules={"schedule1_income": {"line8": "5.00", "line4": "0.00"}},
            lines={"2b": "100.00", "3b": "20.00", "8": "7.00",
                   "9": "127.00", "11a": "127.00", "11b": "127.00"})
        with self.assertRaises(DiagnosticError):
            self.assemble(result)

    def test_missing_required_schedule_and_stale_source_digest_block(self):
        missing = self.result(lines={"2b": "0.00", "3b": "0.00", "8": "5.00",
                                     "9": "5.00", "11a": "5.00", "11b": "5.00"},
                              reviewed_schedules={})
        with self.assertRaises(DiagnosticError):
            self.assemble(missing)

        schedules = {"schedule1_income": {"line8": "0.00", "line4": "0.00"}}
        stale = self.result(reviewed_schedules=schedules)
        evidence = self.reviewed(schedules)[1]
        evidence["schedule1_income"]["result_digest"] = "0" * 64
        with self.assertRaises(DiagnosticError):
            assemble_2025_1040_draft_package(
                stale, current_input_digest=stale["input_digest"],
                reviewed_source_digests=evidence)

    def test_generic_envelope_cannot_claim_fileable_or_complete(self):
        from taxora.package_assembly import assemble_package
        generic = {"pages": [{"id": "return", "kind": "return"}], "attachments": []}
        with self.assertRaises(DiagnosticError):
            assemble_package(form="1040", tax_year=2025, model=generic, fileable=True)

    def test_result_and_live_input_digest_must_match(self):
        schedules = {"schedule1_income": {"line8": "0.00", "line4": "0.00"}}
        result = self.result(reviewed_schedules=schedules)
        evidence = self.reviewed(schedules)[1]
        with self.assertRaises(DiagnosticError):
            assemble_2025_1040_draft_package(
                result, current_input_digest="f" * 64,
                reviewed_source_digests=evidence)


if __name__ == "__main__":
    unittest.main()
