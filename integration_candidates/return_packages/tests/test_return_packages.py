from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from return_packages import (Artifact, Audience, Catalog, ContractError, Fact,
                             FORM1120_2025, Kind, Rule, Scope, activate, package)


SCOPE = Scope("synthetic-return-1", 2025, "US-FED", "1120", "1" * 64)
CAT = FORM1120_2025


def facts(**overrides):
    values = {key: False for rule in CAT.rules for key in rule.when}
    values.update(overrides)
    return {k: Fact(v, "synthetic-confirmation") for k, v in values.items()}


def all_facts():
    return {k: Fact(True, "synthetic-confirmation") for r in CAT.rules for k in r.when}


def plan(**overrides):
    return activate(CAT, SCOPE, facts(**overrides))


def artifacts(p):
    return [Artifact(r.document_id, p.plan_id, sha256(r.document_id.encode()).hexdigest(), True)
            for r in p.active]


def ids(manifest):
    return [a.document_id for a in manifest.documents]


def codes(manifest):
    return {i.code for i in manifest.issues}


class ActivationTests(unittest.TestCase):
    def test_minimal_return(self):
        p = plan()
        self.assertEqual([r.document_id for r in p.active], ["1120"])
        self.assertFalse(p.issues)

    def test_each_authoritative_trigger(self):
        for flag, doc in [("qof_self_certification", "8996"), ("cogs_form_applicable", "1125-A"),
                          ("held_qof_investment", "8997"), ("personal_holding_company", "1120-PH"),
                          ("energy_efficient_deduction_claimed", "7205"),
                          ("other_deductions_reported", "1120-line26-statement")]:
            with self.subTest(flag=flag):
                p = plan(**{flag: True})
                self.assertIn(doc, [r.document_id for r in p.active])

    def test_unconditional_workpaper_is_dependency_only(self):
        p = plan(cogs_form_applicable=True)
        order = [r.document_id for r in p.active]
        self.assertLess(order.index("cogs-workpaper"), order.index("1125-A"))
        self.assertNotIn("other-deductions-workpaper", order)

    def test_statement_parent_and_workpaper_precede_statement(self):
        p = plan(other_deductions_reported=True)
        order = [r.document_id for r in p.active]
        self.assertLess(order.index("1120"), order.index("1120-line26-statement"))
        self.assertLess(order.index("other-deductions-workpaper"), order.index("1120-line26-statement"))

    def test_missing_fact_blocks(self):
        f = facts()
        del f["held_qof_investment"]
        p = activate(CAT, SCOPE, f)
        self.assertIn("UNKNOWN_APPLICABILITY", codes(p))
        self.assertFalse(package(p, Audience.GOVERNMENT, artifacts(p)).complete_for_selected_catalog)

    def test_unknown_fact_rejected(self):
        with self.assertRaises(ContractError):
            activate(CAT, SCOPE, {**facts(), "not-a-catalog-fact": Fact(False, "synthetic")})

    def test_integer_is_not_boolean(self):
        for value in (0, 1, None, "false"):
            with self.subTest(value=value), self.assertRaises(ContractError):
                Fact(value, "synthetic")

    def test_no_fallback_year_scope(self):
        for s in (replace(SCOPE, year=2024), replace(SCOPE, year=2026),
                  replace(SCOPE, jurisdiction="US-MS"), replace(SCOPE, form="1120-S")):
            with self.subTest(s=s), self.assertRaises(ContractError):
                activate(CAT, s, facts())

    def test_pre2010_scope_rejected(self):
        with self.assertRaises(ContractError):
            replace(SCOPE, year=2009)

    def test_deterministic_catalog_and_plan(self):
        p = activate(CAT, SCOPE, all_facts())
        q = activate(replace(CAT, rules=tuple(reversed(CAT.rules))), SCOPE,
                     dict(reversed(list(all_facts().items()))))
        self.assertEqual(p, q)

    def test_plan_binding_changes_on_evidence_catalog_revision_and_client(self):
        p = plan()
        for q in (activate(CAT, replace(SCOPE, revision="2" * 64), facts()),
                  activate(CAT, replace(SCOPE, return_id="synthetic-return-2"), facts()),
                  activate(replace(CAT, version="partial-v2"), SCOPE, facts()),
                  activate(CAT, SCOPE, {**facts(), "held_qof_investment": Fact(False, "new-evidence")}),
                  plan(held_qof_investment=True)):
            self.assertNotEqual(p.plan_id, q.plan_id)

    def test_explicit_false_dependency_is_not_forced(self):
        rules = (Rule("main", Kind.MAIN, 0, authority="authority"),
                 Rule("first", Kind.FORM, 1, ("yes",), ("second",), authority="authority"),
                 Rule("second", Kind.FORM, 2, ("no",), authority="authority"))
        p = activate(replace(CAT, rules=rules), SCOPE,
                     {"yes": Fact(True, "e"), "no": Fact(False, "e")})
        self.assertIn("DEPENDENCY_NOT_CONFIRMED", codes(p))
        self.assertNotIn("second", [r.document_id for r in p.active])

    def test_false_dominates_unknown_in_and_condition(self):
        rules = (Rule("main", Kind.MAIN, 0, authority="authority"),
                 Rule("conditional", Kind.FORM, 1, ("a", "b"), authority="authority"))
        p = activate(replace(CAT, rules=rules), SCOPE, {"a": Fact(False, "e")})
        self.assertFalse(p.issues)
        self.assertEqual([r.document_id for r in p.active], ["main"])


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.p = activate(CAT, SCOPE, all_facts())
        self.a = artifacts(self.p)

    def test_government_order_and_no_private_or_internal_items(self):
        m = package(self.p, Audience.GOVERNMENT, reversed(self.a))
        self.assertTrue(m.complete_for_selected_catalog)
        self.assertEqual(ids(m), ["1120", "8996", "1125-A", "8997", "1120-PH", "7205", "1120-line26-statement"])

    def test_client_package_contains_summary_but_not_private(self):
        m = package(self.p, Audience.CLIENT, self.a)
        self.assertTrue(m.complete_for_selected_catalog)
        self.assertEqual(ids(m), ids(package(self.p, Audience.GOVERNMENT, self.a)) + ["client-summary"])

    def test_preparer_includes_workpapers_and_private_notes(self):
        m = package(self.p, Audience.PREPARER, self.a)
        self.assertTrue(m.complete_for_selected_catalog)
        self.assertEqual(set(ids(m)), {r.document_id for r in self.p.active})

    def test_signature_only(self):
        m = package(self.p, Audience.SIGNATURE, self.a)
        self.assertTrue(m.complete_for_selected_catalog)
        self.assertEqual(ids(m), ["signature-instructions"])

    def test_no_signature_request_is_not_complete(self):
        p = plan()
        m = package(p, Audience.SIGNATURE, artifacts(p))
        self.assertIn("EMPTY_PACKAGE", codes(m))
        self.assertFalse(m.complete_for_selected_catalog)

    def test_missing_government_form(self):
        m = package(self.p, Audience.GOVERNMENT, [a for a in self.a if a.document_id != "8996"])
        self.assertIn("MISSING_ARTIFACT", codes(m))
        self.assertFalse(m.complete_for_selected_catalog)

    def test_missing_internal_dependency_blocks_but_never_exports(self):
        m = package(self.p, Audience.GOVERNMENT, [a for a in self.a if a.document_id != "cogs-workpaper"])
        self.assertIn("MISSING_ARTIFACT", codes(m))
        self.assertNotIn("cogs-workpaper", ids(m))
        self.assertFalse(m.complete_for_selected_catalog)

    def test_missing_private_note_does_not_block_government(self):
        a = [a for a in self.a if a.document_id != "review-notes"]
        self.assertTrue(package(self.p, Audience.GOVERNMENT, a).complete_for_selected_catalog)
        self.assertFalse(package(self.p, Audience.PREPARER, a).complete_for_selected_catalog)

    def test_unreviewed_artifact_not_exported(self):
        a = [replace(a, reviewed=False) if a.document_id == "1120" else a for a in self.a]
        m = package(self.p, Audience.GOVERNMENT, a)
        self.assertIn("UNREVIEWED_ARTIFACT", codes(m))
        self.assertNotIn("1120", ids(m))

    def test_stale_revision_rejected(self):
        p = activate(CAT, replace(SCOPE, revision="2" * 64), all_facts())
        m = package(p, Audience.GOVERNMENT, self.a)
        self.assertIn("STALE_ARTIFACT", codes(m))
        self.assertEqual(m.documents, ())

    def test_unlisted_artifact_never_exported(self):
        extra = Artifact("raw-taxpayer-source", self.p.plan_id, "a" * 64, True)
        self.assertEqual(package(self.p, Audience.GOVERNMENT, self.a + [extra]),
                         package(self.p, Audience.GOVERNMENT, self.a))

    def test_duplicate_artifacts_rejected(self):
        with self.assertRaises(ContractError):
            package(self.p, Audience.GOVERNMENT, self.a + [self.a[0]])

    def test_byte_digest_verification(self):
        a = self.a[0]
        self.assertTrue(a.verify_bytes(a.document_id.encode()))
        self.assertFalse(a.verify_bytes(b"tampered"))

    def test_unknown_audience_rejected(self):
        with self.assertRaises(ContractError):
            package(self.p, "government", self.a)

    def test_statement_order_by_parent(self):
        rules = (Rule("main", Kind.MAIN, 0, authority="irs"),
                 Rule("late-form", Kind.FORM, 5, authority="irs"),
                 Rule("early-form", Kind.FORM, 2, authority="irs"),
                 Rule("a-statement", Kind.STATEMENT, 1, parent="late-form", authority="irs"),
                 Rule("z-statement", Kind.STATEMENT, 4, parent="early-form", authority="irs"))
        p = activate(replace(CAT, rules=rules), SCOPE, {})
        self.assertEqual(ids(package(p, Audience.GOVERNMENT, artifacts(p))),
                         ["main", "early-form", "late-form", "z-statement", "a-statement"])


class ContractTests(unittest.TestCase):
    def test_unknown_dependency_rejected(self):
        with self.assertRaises(ContractError):
            replace(CAT, rules=CAT.rules + (Rule("extra", Kind.WORKPAPER, 1, dependencies=("absent",)),))

    def test_dependency_cycle_rejected(self):
        with self.assertRaises(ContractError):
            replace(CAT, rules=CAT.rules + (Rule("a", Kind.WORKPAPER, 1, dependencies=("b",)),
                                            Rule("b", Kind.WORKPAPER, 1, dependencies=("a",))))

    def test_invalid_statement_parent_rejected(self):
        with self.assertRaises(ContractError):
            replace(CAT, rules=CAT.rules + (Rule("extra", Kind.STATEMENT, 1, parent="review-notes", authority="irs"),))

    def test_direct_private_generation_dependency_rejected(self):
        with self.assertRaises(ContractError):
            replace(CAT, rules=CAT.rules + (Rule("extra", Kind.FORM, 1, dependencies=("review-notes",), authority="irs"),))

    def test_transitive_private_generation_dependency_blocks(self):
        rules = (Rule("main", Kind.MAIN, 0, dependencies=("work",), authority="irs"),
                 Rule("work", Kind.WORKPAPER, 1, dependencies=("note",)), Rule("note", Kind.PRIVATE, 1))
        p = activate(replace(CAT, rules=rules), SCOPE, {})
        self.assertIn("UNSAFE_TRANSITIVE_DEPENDENCY", codes(p))
        self.assertFalse(package(p, Audience.GOVERNMENT, artifacts(p)).complete_for_selected_catalog)

    def test_multiple_main_forms_rejected(self):
        with self.assertRaises(ContractError):
            replace(CAT, rules=CAT.rules + (Rule("extra-main", Kind.MAIN, 0, authority="irs"),))

    def test_duplicate_document_ids_rejected(self):
        with self.assertRaises(ContractError):
            replace(CAT, rules=CAT.rules + (CAT.rules[0],))

    def test_government_rule_requires_authority(self):
        with self.assertRaises(ContractError):
            Rule("extra", Kind.FORM, 1)

    def test_malformed_hash_and_review_state(self):
        with self.assertRaises(ContractError):
            Artifact("1120", "not-a-hash", "a" * 64, True)
        with self.assertRaises(ContractError):
            Artifact("1120", "a" * 64, "a" * 64, 1)


if __name__ == "__main__":
    unittest.main()
