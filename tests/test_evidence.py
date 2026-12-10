import unittest
from decimal import Decimal
from taxora.rules import calculate, package_1120h
from taxora.engine import evaluate
from taxora.model import Input, Rule, Source, Package

class EvidenceTests(unittest.TestCase):
    def test_source_reference_container_must_be_mapping(self):
        for invalid in (1, True, False, "", [], [("interest", "manual:x")]):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                calculate(2024, "1120-H", {}, input_sources=invalid)

    def test_input_names_must_be_nonempty_strings(self):
        for inputs in ({"bad": "0", 7: "0"}, {"": "0"}):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                calculate(2024, "1120-H", inputs)

    def test_installed_sources_are_pinned_and_exposed(self):
        package = package_1120h(2024)
        for source in package.sources:
            self.assertRegex(source.sha256, r"^[0-9a-f]{64}$")
        result = calculate(2024, "1120-H", {})
        for source in package.sources:
            evidence = result.to_dict()["source_catalog"][source.id]
            self.assertEqual(evidence["sha256"], source.sha256)
            self.assertEqual(evidence["url"], source.url)
            self.assertEqual(evidence["tax_year"], 2024)

    def test_fractional_rate_is_exact_without_creating_tax_coverage(self):
        from taxora.money import rate
        self.assertEqual(rate("0.035"), Decimal("0.035"))
        for invalid in (0.035, True, "-0.01", "1.01", "1e-2", "NaN", "0.0000000000001"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                rate(invalid)
        # This is only an arithmetic fixture, not a statutory rule package.
        source = Source("fixture", "Synthetic arithmetic fixture",
            "https://example.test/fractional-rate", 2024,
            "Synthetic test only; no legal or filing coverage", "0" * 64)
        package = Package(2024, "TEST", "SYNTHETIC", "fixture.1",
            (Input("base", "Base"), Input("selector", "Selector", "choice", ("test",))),
            (Rule("tax", "Synthetic rate product", "tax", ("base", "selector"),
                  (("test", "0.035"),), ("fixture",)),), (source,))
        result = evaluate(package, {"base": "1000.00", "selector": "test"})
        self.assertEqual(result.lines["tax"], "35.00")
        self.assertFalse(result.can_file)

class ExportJSONContractTests(unittest.TestCase):
    def test_export_is_json_native_with_empty_and_populated_diagnostic_fields(self):
        import json
        for year, form, inputs in ((2024, "1120-H", {}), (2023, "1065", {})):
            with self.subTest(year=year, form=form):
                result = calculate(year, form, inputs)
                exported = result.to_dict()
                self.assertTrue(exported["diagnostics"])
                for diagnostic in exported["diagnostics"]:
                    self.assertIs(type(diagnostic["fields"]), list)
                self.assertEqual(exported,
                    json.loads(json.dumps(exported, allow_nan=False)))
                self.assertFalse(exported["can_file"])
                # Export normalization must not mutate frozen internal evidence.
                for diagnostic in result.diagnostics:
                    self.assertIs(type(diagnostic.fields), tuple)
