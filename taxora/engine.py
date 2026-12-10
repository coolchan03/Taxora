"""A small deterministic rule interpreter, with no dynamic code evaluation."""
from dataclasses import asdict
from decimal import Decimal, localcontext
from collections.abc import Mapping
from urllib.parse import urlsplit
from .money import money, amount, arithmetic_context, rate
from .model import (Input, Rule, Source, Package, Diagnostic, CalculationResult,
                    validate_year, canonical_json, fingerprint)
from .diagnostics import make
from .result_evidence import verify_result_evidence


class RulePackageError(ValueError):
    """Invalid rule-package structure with a structured package diagnostic."""

    def __init__(self, message, line="package"):
        self.diagnostic = make(
            "blocker", "Rule package", line, message,
            "Correct the rule package structure and authoritative source references.",
        )
        super().__init__(self.diagnostic.text())


def _invalid(message, line="package"):
    raise RulePackageError(message, line)


def _validate_source(source, tax_year):
    if not isinstance(source, Source):
        _invalid("Every source must use the versioned Source contract.")
    if not isinstance(source.id, str) or not source.id.strip():
        _invalid("Every source requires a nonempty identifier.", "sources")
    if not isinstance(source.title, str) or not source.title.strip():
        _invalid("Every source requires a title.", source.id)
    if type(source.tax_year) is not int or source.tax_year != tax_year:
        _invalid("Source year must match package year.", source.id)
    if not isinstance(source.url, str):
        _invalid("Every source requires an HTTPS citation.", source.id)
    try:
        parsed = urlsplit(source.url)
    except ValueError:
        _invalid("Every source requires a valid HTTPS citation.", source.id)
    if parsed.scheme != "https" or not parsed.netloc:
        _invalid("Every source requires an HTTPS citation.", source.id)
    if not isinstance(source.locator, str) or not source.locator.strip():
        _invalid("Every source requires a specific page, section, or table locator.", source.id)
    if (not isinstance(source.sha256, str) or len(source.sha256) != 64
            or any(char not in "0123456789abcdef" for char in source.sha256)):
        _invalid("Every source requires a valid lowercase SHA-256 pin.", source.id)


def _ordered_rules(package):
    if not isinstance(package, Package):
        _invalid("Calculation requires a versioned Package object.")
    try:
        validate_year(package.tax_year)
    except ValueError:
        _invalid("Package tax year must be an integer from 2010 onward.")
    if (not isinstance(package.jurisdiction, str) or not package.jurisdiction.strip()
            or not isinstance(package.form, str) or not package.form.strip()
            or not isinstance(package.version, str) or not package.version.strip()
            or package.coverage not in ("partial", "validated")):
        _invalid("Invalid year package identity or coverage.")
    if any(not isinstance(collection, tuple)
           for collection in (package.inputs, package.rules, package.sources)):
        _invalid("Package inputs, rules, and sources must be immutable tuples.")
    for item in package.inputs:
        if not isinstance(item, Input):
            _invalid("Every package input must use the versioned Input contract.")
        if (not isinstance(item.name, str) or not item.name.strip()
                or not isinstance(item.label, str) or not item.label.strip()):
            _invalid("Input identifiers and labels must be nonempty text.", "inputs")
    for rule in package.rules:
        if not isinstance(rule, Rule):
            _invalid("Every package rule must use the versioned Rule contract.")
        if (not isinstance(rule.id, str) or not rule.id.strip()
                or not isinstance(rule.label, str) or not rule.label.strip()
                or not isinstance(rule.operation, str) or not rule.operation):
            _invalid("Rule identifiers, labels, and operations must be nonempty text.", "rules")
        if (not isinstance(rule.sources, tuple)
                or any(not isinstance(source_id, str) or not source_id
                       for source_id in rule.sources)):
            _invalid("Rule source references must be an immutable tuple.", rule.id)
    for source in package.sources:
        _validate_source(source, package.tax_year)
    inputs = {x.name: x for x in package.inputs}
    rules = {x.id: x for x in package.rules}
    sources = {x.id: x for x in package.sources}
    if len(inputs) != len(package.inputs) or len(rules) != len(package.rules) or inputs.keys() & rules.keys():
        _invalid("Duplicate input or rule identifiers.")
    if len(sources) != len(package.sources):
        _invalid("Duplicate source identifiers.")
    for item in package.inputs:
        if item.kind not in ("money", "choice") or (item.kind == "choice" and not item.choices):
            _invalid("Invalid input schema.", item.name)
        if (not isinstance(item.name, str) or not item.name.strip()
                or not isinstance(item.label, str) or not item.label.strip()):
            _invalid("Input identifiers and labels must be nonempty text.", "inputs")
        if (not isinstance(item.choices, tuple)
                or any(not isinstance(choice, str) or not choice for choice in item.choices)
                or len(set(item.choices)) != len(item.choices)
                or (item.kind == "money" and item.choices)):
            _invalid("Input choices must be unique nonempty labels on choice inputs only.", item.name)
    available = set(inputs)
    remaining = dict(rules)
    ordered = []
    for rule in remaining.values():
        if len(set(rule.dependencies)) != len(rule.dependencies):
            _invalid("A dependency cannot be counted twice.", rule.id)
        if any(x not in inputs and x not in rules for x in rule.dependencies):
            _invalid("Unknown rule dependency.", rule.id)
        if not rule.sources or any(x not in sources for x in rule.sources):
            _invalid("Every rule requires known authoritative sources.", rule.id)
        if rule.operation not in ("sum", "difference", "floor_difference", "constant", "tax"):
            _invalid("Unsupported rule operation.", rule.id)
        if rule.operation in ("difference", "floor_difference", "tax") and len(rule.dependencies) != 2:
            _invalid("This operation requires two dependencies.", rule.id)
        monetary_dependencies = rule.dependencies
        if rule.operation == "tax":
            monetary_dependencies = rule.dependencies[:1]
            selector = inputs.get(rule.dependencies[1])
            if selector is None or selector.kind != "choice":
                _invalid("Tax selectors must reference a declared choice input.", rule.id)
            if set(dict(rule.parameters)) != set(selector.choices):
                _invalid("Tax rates must match every declared selector choice exactly.", rule.id)
        for dependency in monetary_dependencies:
            input_item = inputs.get(dependency)
            if input_item is not None and input_item.kind != "money":
                _invalid("Arithmetic dependencies must be monetary inputs or rule results.", rule.id)
        if rule.operation == "constant" and rule.dependencies:
            _invalid("Constants cannot have dependencies.", rule.id)
        if len(dict(rule.parameters)) != len(rule.parameters):
            _invalid("Duplicate rule parameter.", rule.id)
    while remaining:
        ready = sorted(x for x, r in remaining.items() if set(r.dependencies) <= available)
        if not ready:
            _invalid("Calculation graph contains a cycle.")
        for name in ready:
            ordered.append(remaining.pop(name))
            available.add(name)
    return ordered

def _apply(rule, values):
    args = [values[x] for x in rule.dependencies]
    params = dict(rule.parameters)
    if rule.operation == "sum":
        return sum(args, Decimal(0))
    if rule.operation == "difference":
        return args[0] - args[1]
    if rule.operation == "floor_difference":
        return max(Decimal(0), args[0] - args[1])
    if rule.operation == "constant":
        return money(params["value"])
    if rule.operation == "tax":
        return max(Decimal(0), args[0]) * rate(params[args[1]])
    _invalid("Unknown rule operation.", rule.id)

def evaluate(package, inputs, *, input_sources=None):
    ordered = _ordered_rules(package)
    if not isinstance(inputs, Mapping):
        raise ValueError("Inputs must be a mapping.")
    if any(not isinstance(name, str) or not name for name in inputs):
        raise ValueError("Input names must be nonempty strings.")
    if input_sources is not None and not isinstance(input_sources, Mapping):
        raise ValueError("Input source references must be a mapping or null.")
    refs = dict(input_sources or {})
    if any(not isinstance(k, str) or not isinstance(v, str) or not v for k, v in refs.items()):
        raise ValueError("Input source references must be nonempty strings.")
    if refs.keys() - inputs.keys():
        raise ValueError("A source reference cannot refer to an absent input.")
    spec = asdict(package)
    spec["rules"] = sorted(spec["rules"], key=lambda x: x["id"])
    result = CalculationResult(package.tax_year, package.jurisdiction, package.form,
                               package.version, fingerprint(spec), None)
    result.source_catalog = {source.id: asdict(source) for source in package.sources}
    known = {x.name: x for x in package.inputs}
    values = {}
    normalized = {}
    for name in sorted(set(inputs) - set(known)):
        result.diagnostics.append(Diagnostic("UNSUPPORTED_INPUT", "error",
            "This package does not support input " + str(name) + ".", (str(name),)))
    for name, item in known.items():
        if name not in inputs or inputs[name] is None or inputs[name] == "":
            result.diagnostics.append(Diagnostic("MISSING_INPUT", "error",
                item.label + " is required; confirm zero explicitly if applicable.", (name,)))
            continue
        try:
            if item.kind == "money":
                value = money(inputs[name])
                if value < 0 and not item.allow_negative:
                    raise ValueError("This input cannot be negative.")
                normalized[name] = amount(value)
            else:
                value = inputs[name]
                if not isinstance(value, str) or value not in item.choices:
                    raise ValueError("Choose one of: " + ", ".join(item.choices))
                normalized[name] = value
            values[name] = value
        except ValueError as exc:
            result.diagnostics.append(Diagnostic("INVALID_INPUT", "error", str(exc), (name,)))
    result.input_digest = fingerprint({"values": normalized, "source_references": refs})
    dependencies = {name: {name} for name in values}
    source_sets = {name: set() for name in values}
    with localcontext(arithmetic_context()):
        for rule in ordered:
            if any(name not in values for name in rule.dependencies):
                continue
            value = Decimal(amount(_apply(rule, values)))
            values[rule.id] = value
            leaves = set().union(*(dependencies[x] for x in rule.dependencies))
            citations = set(rule.sources).union(*(source_sets[x] for x in rule.dependencies))
            dependencies[rule.id] = leaves
            source_sets[rule.id] = citations
            result.lines[rule.id] = amount(value)
            result.trace[rule.id] = {"rule": rule.id, "label": rule.label,
                "operation": rule.operation, "dependencies": list(rule.dependencies),
                "inputs": sorted(leaves), "sources": sorted(citations),
                "input_sources": {x: refs.get(x, "manual:" + x) for x in sorted(leaves)}}
    if package.coverage != "validated":
        result.diagnostics.append(Diagnostic("COVERAGE_PARTIAL", "error",
            "Arithmetic foundation only: return qualification, all schedules and complete filing coverage are not validated."))
    result.diagnostics.append(Diagnostic("FILING_UNAVAILABLE", "error",
        "Electronic filing is not implemented or authorized in this foundation."))
    return result


def verify_result(package, inputs, result, *, input_sources=None):
    """Verify a stored result by recalculating against the active package and request."""
    expected = evaluate(package, inputs, input_sources=input_sources)
    return verify_result_evidence(result, expected)
