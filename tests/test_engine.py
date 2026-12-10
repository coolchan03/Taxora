import dataclasses
import copy
import unittest
from decimal import Decimal
from taxora.engine import (Input, Rule, Source, Package, RulePackageError,
                           evaluate, money, verify_result)
from taxora.rules import calculate, package_1120h

def complete_inputs(**changes):
    package = package_1120h(2024)
    values = {item.name: "0.00" for item in package.inputs if item.kind == "money"}
    values["association_type"] = "residential"
    values.update(changes)
    return values

class MoneyTests(unittest.TestCase):
    def test_exact_addition(self):
        self.assertEqual(money("0.10") + money("0.20"), Decimal("0.30"))
    def test_invalid_money(self):
        for value in (0.1, True, "NaN", "Infinity", "1e4", "0.001", "1,000", " 1", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                money(value)
    def test_canonical_negative_zero(self):
        self.assertEqual(str(money("-0.00")), "0.00")

class HomeownersTests(unittest.TestCase):
    def test_2026_regular_tax_is_available_through_standard_engine_route(self):
        inputs = {"taxable_income_cents": 2_530_000, "filing_status": "mfj"}
        refs = {"taxable_income_cents": "1040-review/line15"}
        result = calculate(2026, "regular-income-tax", inputs, input_sources=refs)
        self.assertEqual(result.lines["line16"], "2543.00")
        self.assertEqual(result.trace["line16"]["method"], "irs_tax_table")
        self.assertEqual(result.trace["line16"]["input_sources"]["taxable_income_cents"],
                         "1040-review/line15")
        self.assertEqual(result.package_version, "2026.US.1040.regular-income-tax.0.2.0")
        self.assertFalse(result.can_file)
        self.assertIn("FILING_UNAVAILABLE", [item.code for item in result.diagnostics])

    def test_2026_result_evidence_rejects_stale_digests_and_source_catalog(self):
        from taxora.tax_rates_2026 import verify_result as verify_2026_result
        inputs = {"taxable_income_cents": 2_530_000, "filing_status": "mfj"}
        refs = {"taxable_income_cents": "1040-review/line15"}
        result = calculate(2026, "regular-income-tax", inputs, input_sources=refs)
        self.assertTrue(verify_2026_result(inputs, result, input_sources=refs))
        self.assertIn("source_hashes", next(iter(result.source_catalog.values())))
        with self.assertRaises(ValueError):
            verify_2026_result(
                inputs, result,
                input_sources={"taxable_income_cents": "revised-1040-review/line15"})
        for field, mutate in (
            ("input_digest", lambda value: "0" * 64),
            ("package_digest", lambda value: "f" * 64),
        ):
            altered = copy.deepcopy(result)
            setattr(altered, field, mutate(getattr(altered, field)))
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_2026_result(inputs, altered, input_sources=refs)
        altered = copy.deepcopy(result)
        next(iter(altered.source_catalog.values()))["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            verify_2026_result(inputs, altered, input_sources=refs)

    def test_2025_result_evidence_rejects_stale_digests_and_source_catalog(self):
        package = package_1120h(2025)
        inputs = {item.name: "0.00" for item in package.inputs if item.kind == "money"}
        inputs["association_type"] = "residential"
        refs = {"interest": "bank-statement/page-1"}
        result = evaluate(package, inputs, input_sources=refs)
        self.assertTrue(verify_result(package, inputs, result, input_sources=refs))
        altered = copy.deepcopy(result)
        altered.input_digest = "0" * 64
        with self.assertRaises(ValueError):
            verify_result(package, inputs, altered, input_sources=refs)
        altered = copy.deepcopy(result)
        next(iter(altered.source_catalog.values()))["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            verify_result(package, inputs, altered, input_sources=refs)

    def test_2026_regular_tax_invalid_input_returns_standard_diagnostic(self):
        result = calculate(2026, "regular-income-tax",
                           {"taxable_income_cents": -1, "filing_status": "single"})
        self.assertFalse(result.can_file)
        self.assertNotIn("line16", result.lines)
        self.assertIn("INVALID_INPUT", [item.code for item in result.diagnostics])
        self.assertEqual(result.diagnostics[0].fields, ("taxable_income_cents",))

    def test_2026_regular_tax_invalid_filing_status_returns_status_diagnostic(self):
        result = calculate(2026, "regular-income-tax",
                           {"taxable_income_cents": 10000000, "filing_status": "invalid"})
        self.assertFalse(result.can_file)
        self.assertNotIn("line16", result.lines)
        self.assertEqual(result.diagnostics[0].code, "INVALID_INPUT")
        self.assertEqual(result.diagnostics[0].fields, ("filing_status",))

    def test_official_line_arithmetic_and_source_trace(self):
        result = calculate(2024, "1120-H", complete_inputs(interest="1000.10", other_deductions="90.25"))
        self.assertEqual(result.lines["line8"], "1000.10")
        self.assertEqual(result.lines["line16"], "90.25")
        self.assertEqual(result.lines["line17"], "909.85")
        self.assertEqual(result.lines["line19"], "809.85")
        self.assertEqual(result.lines["line20"], "242.96")
        self.assertFalse(result.can_file)
        self.assertIn("COVERAGE_PARTIAL", [d.code for d in result.diagnostics])
        self.assertIn("interest", result.trace["line20"]["inputs"])
        self.assertIn("irs-1120h-2024-instructions", result.trace["line20"]["sources"])
    def test_timeshare_rate(self):
        result = calculate(2024, "1120-H", complete_inputs(interest="1100.00", association_type="timeshare"))
        self.assertEqual(result.lines["line20"], "320.00")
    def test_negative_tax_base_keeps_loss_and_never_negative_tax(self):
        result = calculate(2024, "1120-H", complete_inputs(interest="20", repairs="100"))
        self.assertEqual(result.lines["line19"], "-180.00")
        self.assertEqual(result.lines["line20"], "0.00")
    def test_missing_is_not_zero(self):
        values = complete_inputs()
        del values["interest"]
        result = calculate(2024, "1120-H", values)
        self.assertNotIn("line8", result.lines)
        self.assertNotIn("line20", result.lines)
        self.assertIn("MISSING_INPUT", [d.code for d in result.diagnostics])
    def test_unknown_field_cannot_be_silently_ignored(self):
        result = calculate(2024, "1120-H", complete_inputs(nol_deduction="500"))
        self.assertIn("UNSUPPORTED_INPUT", [d.code for d in result.diagnostics])
        self.assertFalse(result.can_file)
    def test_unsupported_attachments_activate_blockers(self):
        result = calculate(2024, "1120-H", complete_inputs(depreciation="100", capital_gain="200"))
        required = {x["form"] for x in result.required_attachments}
        self.assertTrue({"4562", "1120-Schedule-D"}.issubset(required))
        self.assertIn("UNSUPPORTED_ATTACHMENT", [d.code for d in result.diagnostics])
    def test_sources_and_repeatability(self):
        values = complete_inputs(interest="1100")
        refs = {"interest": "statement-1/page-2/interest"}
        a = calculate(2024, "1120-H", values, input_sources=refs)
        b = calculate(2024, "1120-H", dict(reversed(list(values.items()))), input_sources=refs)
        self.assertEqual(a.to_dict(), b.to_dict())
        self.assertEqual(a.trace["line20"]["input_sources"]["interest"], refs["interest"])
        changed = calculate(2024, "1120-H", complete_inputs(interest="1101"))
        self.assertNotEqual(a.input_digest, changed.input_digest)
    def test_unsupported_year_and_form_never_use_other_year(self):
        for year, form in [(2010, "1120-H"), (2026, "1120-H"), (2024, "1065"), (2025, "1120")]:
            result = calculate(year, form, {})
            self.assertEqual(result.lines, {})
            self.assertFalse(result.can_file)
            self.assertIn("UNSUPPORTED_RETURN", [d.code for d in result.diagnostics])
        for year in (2009, True, "2024"):
            with self.assertRaises(ValueError):
                calculate(year, "1120-H", {})
    def test_invalid_association_and_negative_deduction(self):
        result = calculate(2024, "1120-H", complete_inputs(association_type="unknown", depreciation="-1"))
        self.assertGreaterEqual(sum(d.code == "INVALID_INPUT" for d in result.diagnostics), 2)

class GraphTests(unittest.TestCase):
    def test_unpinned_rule_source_refuses_to_produce_calculation_lines(self):
        package = package_1120h(2024)
        sources = tuple(dataclasses.replace(source, sha256="")
                        if source.id == "irs-1120h-2024-form" else source
                        for source in package.sources)
        package = dataclasses.replace(package, sources=sources)
        with self.assertRaises(RulePackageError) as ctx:
            evaluate(package, complete_inputs(interest="1100"))
        self.assertIn("SHA-256", ctx.exception.diagnostic.message)

    def test_non_https_rule_source_refuses_to_produce_calculation_lines(self):
        package = package_1120h(2024)
        sources = tuple(dataclasses.replace(source, url="http://example.test/form.pdf")
                        if source.id == "irs-1120h-2024-form" else source
                        for source in package.sources)
        package = dataclasses.replace(package, sources=sources)
        with self.assertRaises(RulePackageError) as ctx:
            evaluate(package, complete_inputs(interest="1100"))
        self.assertIn("HTTPS", ctx.exception.diagnostic.message)

    def test_dependency_graph_rejects_choice_inputs_in_monetary_arithmetic(self):
        package = package_1120h(2024)
        broken_rules = (
            dataclasses.replace(package.rules[0], dependencies=("association_type", "interest")),
            dataclasses.replace(package.rules[2], dependencies=("association_type", "line16")),
            dataclasses.replace(package.rules[5], dependencies=("line19", "line16")),
        )
        for broken in broken_rules:
            rules = tuple(broken if rule.id == broken.id else rule for rule in package.rules)
            with self.subTest(rule=broken.id), self.assertRaises(RulePackageError):
                evaluate(dataclasses.replace(package, rules=rules), complete_inputs())

    def test_tax_rule_rejects_monetary_selector_dependency(self):
        package = package_1120h(2024)
        tax_rule = package.rules[5]
        rules = tuple(dataclasses.replace(tax_rule, dependencies=("line19", "line16"))
                      if rule.id == tax_rule.id else rule for rule in package.rules)
        with self.assertRaises(RulePackageError) as ctx:
            evaluate(dataclasses.replace(package, rules=rules), complete_inputs())
        self.assertIn("choice input", ctx.exception.diagnostic.message)

    def test_malformed_package_identifiers_fail_with_structured_diagnostic(self):
        package = package_1120h(2024)
        malformed = (
            dataclasses.replace(package, inputs=(
                dataclasses.replace(package.inputs[0], name=[]), *package.inputs[1:])),
            dataclasses.replace(package, rules=(
                dataclasses.replace(package.rules[0], id=[]), *package.rules[1:])),
            dataclasses.replace(package, sources=(
                dataclasses.replace(package.sources[0], id=[]), *package.sources[1:])),
            dataclasses.replace(package, form=[]),
        )
        for candidate in malformed:
            with self.subTest(candidate=candidate):
                with self.assertRaises(RulePackageError):
                    evaluate(candidate, complete_inputs())

    def test_invalid_package_has_structured_diagnostic(self):
        package = package_1120h(2024)
        rule = Rule("a", "a", "sum", ("not_a_field",), (), ("irs-1120h-2024-form",))
        with self.assertRaises(RulePackageError) as ctx:
            evaluate(dataclasses.replace(package, rules=(rule,)), complete_inputs())
        self.assertEqual(ctx.exception.diagnostic.line, "a")

    def test_cycle_rejected(self):
        package = package_1120h(2024)
        rules = (Rule("a", "a", "sum", ("b",), (), ("irs-1120h-2024-form",)),
                 Rule("b", "b", "sum", ("a",), (), ("irs-1120h-2024-form",)))
        with self.assertRaises(ValueError):
            evaluate(dataclasses.replace(package, rules=rules), complete_inputs())
    def test_unknown_dependency_rejected(self):
        package = package_1120h(2024)
        rule = Rule("a", "a", "sum", ("not_a_field",), (), ("irs-1120h-2024-form",))
        with self.assertRaises(ValueError):
            evaluate(dataclasses.replace(package, rules=(rule,)), complete_inputs())
    def test_package_fingerprint_changes_with_rule_revision(self):
        package = package_1120h(2024)
        a = evaluate(package, complete_inputs())
        b = evaluate(dataclasses.replace(package, version="different"), complete_inputs())
        self.assertNotEqual(a.package_digest, b.package_digest)
    def test_global_decimal_context_cannot_change_result(self):
        import decimal
        with decimal.localcontext() as context:
            context.prec = 5
            context.rounding = decimal.ROUND_DOWN
            result = calculate(2024, "1120-H", complete_inputs(interest="1000000.05"))
        self.assertEqual(result.lines["line20"], "299970.02")


class AdditionalTaxTests(unittest.TestCase):
    def test_credit_recapture_is_required_and_added_to_tax(self):
        result = calculate(2024, "1120-H", complete_inputs(interest="1100", credit_recapture="25"))
        self.assertEqual(result.lines["line22"], "325.00")
        self.assertIn("Credit-recapture-support", {x["form"] for x in result.required_attachments})
    def test_overpayment_and_backup_withholding(self):
        result = calculate(2024, "1120-H", complete_inputs(interest="1100", estimated_payments="200", backup_withholding="150"))
        self.assertEqual(result.lines["line23g"], "350.00")
        self.assertEqual(result.lines["line24"], "0.00")
        self.assertEqual(result.lines["line25"], "50.00")


class RuntimeIsolationTests(unittest.TestCase):
    def test_host_decimal_traps_cannot_break_cent_rounding(self):
        import decimal
        with decimal.localcontext() as context:
            context.traps[decimal.Inexact] = True
            context.traps[decimal.Rounded] = True
            result = calculate(2024, "1120-H", complete_inputs(interest="100.05"))
        self.assertEqual(result.lines["line20"], "0.02")

if __name__ == "__main__":
    unittest.main()
