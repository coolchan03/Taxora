"""Synthetic cases only. This suite does not certify statutory tax rules."""
from dataclasses import replace
from decimal import Decimal, localcontext
import json
import unittest
from uuid import UUID

from integration_candidates.diagnostics.diagnostics import (
    CalculationReceipt, Condition, EngineState, Fact, FactState, Kind,
    Output, OutputState, Policy, PolicyError, Requirement, ReviewReceipt,
    Scope, Severity, Snapshot, Stage, decimal_to_cents, diagnose,
)


def uid(n):
    return str(UUID(int=n))


SCOPE = Scope(2025, "US-FED", "1065")
POLICY = Policy(SCOPE, "diagnostic-r1", "rule-r2", (
    Requirement("identity.ref", Kind.TEXT),
    Requirement("activity.has_payroll", Kind.FLAG),
    Requirement("income.receipts", Kind.CENTS),
    Requirement("expense.payroll", Kind.CENTS, (Condition("activity.has_payroll"),)),
    Requirement("internal.memo", Kind.TEXT, advisory=True),
), (
    Requirement("form.synthetic.total", Kind.CENTS),
    Requirement("form.synthetic.payroll", Kind.CENTS, (Condition("activity.has_payroll"),)),
))


def confirmed(value):
    return Fact(FactState.CONFIRMED, value, uid(11))


def verified(value):
    return Output(OutputState.VERIFIED, value, uid(12))


def snap(**kwargs):
    base = {"identity.ref": confirmed("SYNTHETIC-IDENTITY"),
            "activity.has_payroll": confirmed(False), "income.receipts": confirmed(0),
            "internal.memo": confirmed("SYNTHETIC-MEMO")}
    base.update(kwargs)
    return Snapshot(SCOPE, uid(1), base)


def receipt(s, **kwargs):
    base = dict(scope=s.scope, snapshot_id=s.snapshot_id, policy_revision=POLICY.revision,
                rule_revision=POLICY.rule_revision, run_id=uid(2), state=EngineState.COMPLETE,
                coverage_confirmed=True, dependencies_confirmed=True,
                outputs={"form.synthetic.total": verified(0)})
    base.update(kwargs)
    return CalculationReceipt(**base)


def approval(s, c, **kwargs):
    base = dict(snapshot_id=s.snapshot_id, policy_revision=c.policy_revision,
                run_id=c.run_id, reviewer_ref=uid(3))
    base.update(kwargs)
    return ReviewReceipt(**base)


def codes(report):
    return {(i.code, i.target) for i in report.issues}


class InputTests(unittest.TestCase):
    def test_zero_and_false_are_confirmed_not_missing(self):
        r = diagnose(snap(), POLICY)
        self.assertTrue(r.ready(Stage.CALCULATION))
        self.assertFalse(r.ready(Stage.REVIEW))
        self.assertEqual(codes(r), {("CALCULATION_MISSING", "return")})

    def test_negative_and_large_integer_cents_exact(self):
        for value in (-12345, 10**40 + 1):
            with self.subTest(value=value):
                self.assertTrue(diagnose(snap(**{"income.receipts": confirmed(value)}), POLICY).ready(Stage.CALCULATION))

    def test_absent_and_explicit_missing(self):
        for facts in ({}, {"income.receipts": Fact(FactState.MISSING)}):
            r = diagnose(Snapshot(SCOPE, uid(1), facts), POLICY)
            self.assertIn(("INPUT_MISSING", "income.receipts"), codes(r))
            self.assertFalse(r.ready(Stage.CALCULATION))

    def test_ocr_proposal_not_confirmed(self):
        r = diagnose(snap(**{"income.receipts": Fact(FactState.PROPOSED, 123, uid(11))}), POLICY)
        self.assertIn(("INPUT_UNCONFIRMED", "income.receipts"), codes(r))
        self.assertFalse(r.ready(Stage.REVIEW))

    def test_missing_evidence(self):
        r = diagnose(snap(**{"income.receipts": Fact(FactState.CONFIRMED, 0)}), POLICY)
        self.assertIn(("INPUT_EVIDENCE_MISSING", "income.receipts"), codes(r))

    def test_required_not_applicable_blocks(self):
        r = diagnose(snap(**{"income.receipts": Fact(FactState.NOT_APPLICABLE)}), POLICY)
        self.assertIn(("INPUT_INAPPLICABLE", "income.receipts"), codes(r))

    def test_wrong_types_never_coerced_to_money(self):
        for value in (True, 0.0, float("nan"), float("inf"), "0", None):
            with self.subTest(value=value):
                r = diagnose(snap(**{"income.receipts": confirmed(value)}), POLICY)
                self.assertIn(("INPUT_INVALID", "income.receipts"), codes(r))

    def test_blank_or_control_text_blocks(self):
        for value in ("", "  ", "abc\nxyz", 5):
            r = diagnose(snap(**{"identity.ref": confirmed(value)}), POLICY)
            self.assertIn(("INPUT_INVALID", "identity.ref"), codes(r))

    def test_conditional_true_requires_input(self):
        r = diagnose(snap(**{"activity.has_payroll": confirmed(True)}), POLICY)
        self.assertIn(("INPUT_MISSING", "expense.payroll"), codes(r))
        self.assertFalse(r.ready(Stage.CALCULATION))

    def test_conditional_unknown_does_not_skip_requirement(self):
        r = diagnose(snap(**{"activity.has_payroll": Fact(FactState.PROPOSED, False)}), POLICY)
        self.assertIn(("APPLICABILITY_UNKNOWN", "expense.payroll"), codes(r))
        self.assertFalse(r.ready(Stage.CALCULATION))

    def test_condition_explicit_false_skips_even_missing_input(self):
        r = diagnose(snap(**{"expense.payroll": Fact(FactState.NOT_APPLICABLE)}), POLICY)
        self.assertTrue(r.ready(Stage.CALCULATION))

    def test_condition_can_require_false(self):
        p = replace(POLICY, inputs=POLICY.inputs + (
            Requirement("other.evidence", Kind.TEXT, (Condition("activity.has_payroll", False),)),))
        r = diagnose(snap(), p)
        self.assertIn(("INPUT_MISSING", "other.evidence"), codes(r))

    def test_flags_are_not_integer_truthiness(self):
        r = diagnose(snap(**{"activity.has_payroll": confirmed(0)}), POLICY)
        self.assertIn(("INPUT_INVALID", "activity.has_payroll"), codes(r))

    def test_advisory_does_not_block_calculation(self):
        r = diagnose(snap(**{"internal.memo": Fact(FactState.MISSING)}), POLICY)
        warnings = [i for i in r.issues if i.severity is Severity.WARNING]
        self.assertEqual([i.issue_id for i in warnings], ["INPUT_MISSING:internal.memo"])
        self.assertTrue(r.ready(Stage.CALCULATION))

    def test_downstream_noise_suppressed_when_input_blocked(self):
        s = snap(**{"income.receipts": Fact(FactState.MISSING)})
        r = diagnose(s, POLICY, receipt(s, state=EngineState.FAILED))
        self.assertEqual(codes(r), {("INPUT_MISSING", "income.receipts")})


class CalculationTests(unittest.TestCase):
    def test_no_policy_or_wrong_scope_fails_closed(self):
        s = snap()
        self.assertFalse(diagnose(s, None).ready(Stage.CALCULATION))
        for scope in (Scope(2024, "US-FED", "1065"), Scope(2025, "US-MS", "1065"),
                      Scope(2025, "US-FED", "1120S")):
            r = diagnose(s, replace(POLICY, scope=scope))
            self.assertIn(("POLICY_SCOPE_MISMATCH", "return"), codes(r))
            self.assertFalse(r.ready(Stage.CALCULATION))

    def test_stale_calculation_all_scope_and_revision_variants(self):
        s = snap()
        for changes in ({"snapshot_id": uid(9)}, {"policy_revision": "old"}, {"rule_revision": "old"},
                        {"scope": Scope(2024, "US-FED", "1065")}):
            r = diagnose(s, POLICY, receipt(s, **changes))
            self.assertIn(("CALCULATION_STALE", "return"), codes(r))
            self.assertFalse(r.ready(Stage.REVIEW))

    def test_failed_incomplete_unsupported_states_block(self):
        s = snap()
        for state in (EngineState.FAILED, EngineState.INCOMPLETE, EngineState.UNSUPPORTED):
            r = diagnose(s, POLICY, receipt(s, state=state))
            self.assertIn(("CALCULATION_" + state.name, "return"), codes(r))
            self.assertFalse(r.ready(Stage.REVIEW))

    def test_coverage_and_dependency_attestations_both_required(self):
        s = snap()
        r = diagnose(s, POLICY, receipt(s, coverage_confirmed=False, dependencies_confirmed=False))
        self.assertIn(("COVERAGE_UNCONFIRMED", "return"), codes(r))
        self.assertIn(("DEPENDENCIES_UNCONFIRMED", "return"), codes(r))
        self.assertFalse(r.ready(Stage.REVIEW))

    def test_unverified_default_zero_is_not_a_result(self):
        s = snap()
        r = diagnose(s, POLICY, receipt(s, outputs={"form.synthetic.total": Output(OutputState.DEFAULTED, 0)}))
        self.assertIn(("OUTPUT_DEFAULTED", "form.synthetic.total"), codes(r))
        self.assertFalse(r.ready(Stage.REVIEW))

    def test_each_nonverified_output_state_blocks(self):
        s = snap()
        for state in (OutputState.MISSING, OutputState.FAILED, OutputState.UNSUPPORTED):
            r = diagnose(s, POLICY, receipt(s, outputs={"form.synthetic.total": Output(state)}))
            self.assertIn(("OUTPUT_" + state.name, "form.synthetic.total"), codes(r))

    def test_missing_output_and_invalid_verified_amount(self):
        s = snap()
        self.assertIn(("OUTPUT_MISSING", "form.synthetic.total"), codes(diagnose(s, POLICY, receipt(s, outputs={}))))
        for value in (False, "0", 0.1, float("inf"), None):
            r = diagnose(s, POLICY, receipt(s, outputs={"form.synthetic.total": verified(value)}))
            self.assertIn(("OUTPUT_INVALID", "form.synthetic.total"), codes(r))

    def test_verified_output_requires_trace(self):
        s = snap()
        r = diagnose(s, POLICY, receipt(s, outputs={"form.synthetic.total": Output(OutputState.VERIFIED, 0)}))
        self.assertIn(("OUTPUT_TRACE_MISSING", "form.synthetic.total"), codes(r))

    def test_conditional_output_activated(self):
        s = snap(**{"activity.has_payroll": confirmed(True), "expense.payroll": confirmed(0)})
        r = diagnose(s, POLICY, receipt(s))
        self.assertIn(("OUTPUT_MISSING", "form.synthetic.payroll"), codes(r))
        c = receipt(s, outputs={"form.synthetic.total": verified(0), "form.synthetic.payroll": verified(0)})
        self.assertTrue(diagnose(s, POLICY, c).ready(Stage.REVIEW))

    def test_pass_calculation_still_requires_review(self):
        s = snap()
        r = diagnose(s, POLICY, receipt(s))
        self.assertTrue(r.ready(Stage.REVIEW))
        self.assertFalse(r.ready(Stage.FINALIZATION))
        self.assertIn(("REVIEW_MISSING", "return"), codes(r))

    def test_complete_synthetic_local_review(self):
        s = snap()
        c = receipt(s)
        r = diagnose(s, POLICY, c, approval(s, c))
        self.assertEqual(r.issues, ())
        self.assertTrue(r.ready(Stage.FINALIZATION))
        self.assertNotIn("efile_ready", r.as_dict())

    def test_stale_review_never_authorizes_new_calculation(self):
        s = snap()
        c = receipt(s)
        for changes in ({"snapshot_id": uid(9)}, {"policy_revision": "old"}, {"run_id": uid(9)}):
            r = diagnose(s, POLICY, c, approval(s, c, **changes))
            self.assertIn(("REVIEW_STALE", "return"), codes(r))
            self.assertFalse(r.ready(Stage.FINALIZATION))

    def test_warning_acknowledgment_is_exact_and_bound_to_run(self):
        s = snap(**{"internal.memo": Fact(FactState.MISSING)})
        c = receipt(s)
        self.assertFalse(diagnose(s, POLICY, c, approval(s, c)).ready(Stage.FINALIZATION))
        ack = approval(s, c, acknowledged_warnings=("INPUT_MISSING:internal.memo",))
        self.assertTrue(diagnose(s, POLICY, c, ack).ready(Stage.FINALIZATION))
        self.assertFalse(diagnose(s, POLICY, replace(c, run_id=uid(99)), ack).ready(Stage.FINALIZATION))

    def test_review_cannot_override_blocker(self):
        s = snap(**{"income.receipts": Fact(FactState.MISSING)})
        c = receipt(s)
        r = diagnose(s, POLICY, c, approval(s, c, acknowledged_warnings=("INPUT_MISSING:income.receipts",)))
        self.assertFalse(r.ready(Stage.FINALIZATION))


class DecimalAdapterTests(unittest.TestCase):
    def test_exact_decimal_conversion_including_trailing_zeros(self):
        for source, expected in (("0", 0), ("0.0100", 1), ("-12.34", -1234),
                                 ("1E+3", 100000), ("-0.00", 0)):
            self.assertEqual(decimal_to_cents(Decimal(source)), expected)

    def test_ambient_decimal_context_cannot_round_amount(self):
        with localcontext() as ctx:
            ctx.prec = 2
            self.assertEqual(decimal_to_cents(Decimal("12345678901234567890.12")), 1234567890123456789012)

    def test_subcent_nonfinite_and_wrong_type_rejected(self):
        for value in (Decimal("0.001"), Decimal("-0.009"), Decimal("NaN"),
                      Decimal("Infinity"), 1, 0.1, "1.00"):
            with self.assertRaises(PolicyError):
                decimal_to_cents(value)

    def test_extreme_decimal_exponents_rejected_without_expanding(self):
        for value in (Decimal("1e999999"), Decimal("1e-999999")):
            with self.assertRaises(PolicyError):
                decimal_to_cents(value)


class ContractTests(unittest.TestCase):
    def test_reject_pre2010_and_invalid_scope(self):
        for args in ((2009, "US-FED", "1065"), (True, "US-FED", "1065"), (2025, "US", "1065")):
            with self.assertRaises(PolicyError):
                Scope(*args)

    def test_policy_requires_nonempty_and_unconditional_inventory(self):
        for changes in ({"inputs": ()}, {"outputs": ()},
                        {"outputs": (Requirement("x", Kind.CENTS, (Condition("activity.has_payroll"),)),)},
                        {"outputs": (Requirement("x", Kind.CENTS, advisory=True),)}):
            with self.assertRaises(PolicyError):
                replace(POLICY, **changes)

    def test_bad_condition_reference_rejected(self):
        for key in ("nonexistent", "income.receipts", "internal.memo"):
            with self.assertRaises(PolicyError):
                replace(POLICY, outputs=POLICY.outputs + (Requirement("x", Kind.CENTS, (Condition(key),)),))

    def test_duplicate_requirements_rejected(self):
        with self.assertRaises(PolicyError):
            replace(POLICY, inputs=POLICY.inputs + (POLICY.inputs[0],))
        with self.assertRaises(PolicyError):
            Requirement("x", Kind.CENTS, (Condition("flag"), Condition("flag", False)))

    def test_snapshot_and_receipt_copy_mappings(self):
        s = snap()
        facts = dict(s.facts)
        copied = Snapshot(s.scope, s.snapshot_id, facts)
        facts.clear()
        self.assertTrue(diagnose(copied, POLICY).ready(Stage.CALCULATION))
        with self.assertRaises(TypeError):
            copied.facts["income.receipts"] = confirmed(7)
        out = {"form.synthetic.total": verified(0)}
        c = receipt(s, outputs=out)
        out.clear()
        self.assertTrue(diagnose(s, POLICY, c).ready(Stage.REVIEW))
        with self.assertRaises(TypeError):
            c.outputs["form.synthetic.total"] = verified(7)

    def test_metadata_and_receipt_types_fail_closed(self):
        s = snap()
        for changes in ({"coverage_confirmed": 1}, {"dependencies_confirmed": "yes"},
                        {"run_id": "123-45-6789"}, {"state": "complete"}):
            with self.assertRaises(PolicyError):
                receipt(s, **changes)
        with self.assertRaises(PolicyError):
            diagnose(s, POLICY, {"state": "complete"})

    def test_output_and_input_repr_and_report_do_not_expose_values(self):
        secret = "SYNTHETIC-PRIVATE-STRING"
        s = snap(**{"income.receipts": confirmed(secret), "identity.ref": confirmed(secret)})
        self.assertNotIn(secret, repr(s))
        self.assertNotIn(secret, repr(s.facts["income.receipts"]))
        self.assertNotIn(secret, repr(verified(secret)))
        self.assertNotIn(secret, json.dumps(diagnose(s, POLICY).as_dict()))
        self.assertNotIn(s.snapshot_id, json.dumps(diagnose(s, POLICY).as_dict()))

    def test_report_is_deterministic_under_input_and_policy_order(self):
        s = snap(**{"income.receipts": Fact(FactState.MISSING), "identity.ref": confirmed(0)})
        reverse = Snapshot(s.scope, s.snapshot_id, dict(reversed(list(s.facts.items()))))
        p = replace(POLICY, inputs=tuple(reversed(POLICY.inputs)))
        self.assertEqual(diagnose(s, POLICY).as_dict(), diagnose(reverse, p).as_dict())


if __name__ == "__main__":
    unittest.main()
