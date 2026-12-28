"""A small deterministic rule interpreter, with no dynamic code evaluation."""
from dataclasses import asdict
from decimal import Decimal, localcontext
from collections.abc import Mapping
from .money import money, amount, arithmetic_context, rate
from .model import (Input, Rule, Source, Package, Diagnostic, CalculationResult,
                    validate_year, canonical_json, fingerprint)
from .diagnostics import refuse

def _ordered_rules(package):
    validate_year(package.tax_year)
    if not package.version or package.coverage not in ("partial", "validated"):
        raise refuse('Engine', 'n/a', "Invalid year package identity or coverage.", "Invalid year package identity or coverage.")
    inputs = {x.name: x for x in package.inputs}
    rules = {x.id: x for x in package.rules}
    sources = {x.id: x for x in package.sources}
    if len(inputs) != len(package.inputs) or len(rules) != len(package.rules) or inputs.keys() & rules.keys():
        raise refuse('Engine', 'n/a', "Duplicate input or rule identifiers.", "Duplicate input or rule identifiers.")
    if len(sources) != len(package.sources):
        raise refuse('Engine', 'n/a', "Duplicate source identifiers.", "Duplicate source identifiers.")
    for item in package.inputs:
        if item.kind not in ("money", "choice") or (item.kind == "choice" and not item.choices):
            raise refuse('Engine', 'n/a', "Invalid input schema.", "Invalid input schema.")
    available = set(inputs)
    remaining = dict(rules)
    ordered = []
    for rule in remaining.values():
        if len(set(rule.dependencies)) != len(rule.dependencies):
            raise refuse('Engine', 'n/a', "A dependency cannot be counted twice.", "A dependency cannot be counted twice.")
        if any(x not in inputs and x not in rules for x in rule.dependencies):
            raise refuse('Engine', 'n/a', "Unknown rule dependency.", "Unknown rule dependency.")
        if not rule.sources or any(x not in sources for x in rule.sources):
            raise refuse('Engine', 'n/a', "Every rule requires known authoritative sources.", "Every rule requires known authoritative sources.")
        if any(sources[x].tax_year != package.tax_year for x in rule.sources):
            raise refuse('Engine', 'n/a', "Source year must match package year.", "Source year must match package year.")
        if rule.operation not in ("sum", "difference", "floor_difference", "constant", "tax"):
            raise refuse('Engine', 'n/a', "Unsupported rule operation.", "Unsupported rule operation.")
        if rule.operation in ("difference", "floor_difference", "tax") and len(rule.dependencies) != 2:
            raise refuse('Engine', 'n/a', "This operation requires two dependencies.", "This operation requires two dependencies.")
        if rule.operation == "constant" and rule.dependencies:
            raise refuse('Engine', 'n/a', "Constants cannot have dependencies.", "Constants cannot have dependencies.")
        if len(dict(rule.parameters)) != len(rule.parameters):
            raise refuse('Engine', 'n/a', "Duplicate rule parameter.", "Duplicate rule parameter.")
    while remaining:
        ready = sorted(x for x, r in remaining.items() if set(r.dependencies) <= available)
        if not ready:
            raise refuse('Engine', 'n/a', "Calculation graph contains a cycle.", "Calculation graph contains a cycle.")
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
    raise refuse('Engine', 'n/a', "Unknown rule operation.", "Unknown rule operation.")

def evaluate(package, inputs, *, input_sources=None):
    ordered = _ordered_rules(package)
    if not isinstance(inputs, Mapping):
        raise refuse('Engine', 'n/a', "Inputs must be a mapping.", "Inputs must be a mapping.")
    if any(not isinstance(name, str) or not name for name in inputs):
        raise refuse('Engine', 'n/a', "Input names must be nonempty strings.", "Input names must be nonempty strings.")
    if input_sources is not None and not isinstance(input_sources, Mapping):
        raise refuse('Engine', 'n/a', "Input source references must be a mapping or null.", "Input source references must be a mapping or null.")
    refs = dict(input_sources or {})
    if any(not isinstance(k, str) or not isinstance(v, str) or not v for k, v in refs.items()):
        raise refuse('Engine', 'n/a', "Input source references must be nonempty strings.", "Input source references must be nonempty strings.")
    if refs.keys() - inputs.keys():
        raise refuse('Engine', 'n/a', "A source reference cannot refer to an absent input.", "A source reference cannot refer to an absent input.")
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
                    raise refuse('Engine', 'n/a', "This input cannot be negative.", "This input cannot be negative.")
                normalized[name] = amount(value)
            else:
                value = inputs[name]
                if not isinstance(value, str) or value not in item.choices:
                    raise refuse('Engine', 'n/a', "Choose one of: " + ", ".join(item.choices), "Choose one of: " + ", ".join(item.choices))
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
    if any(not isinstance(source.sha256, str) or len(source.sha256) != 64
           or any(char not in "0123456789abcdef" for char in source.sha256)
           for source in package.sources):
        result.diagnostics.append(Diagnostic("SOURCE_EVIDENCE_INCOMPLETE", "error",
            "One or more authoritative sources lack a valid SHA-256 pin. Source evidence requires verification."))
    if package.coverage != "validated":
        result.diagnostics.append(Diagnostic("COVERAGE_PARTIAL", "error",
            "Arithmetic foundation only: return qualification, all schedules and complete filing coverage are not validated."))
    result.diagnostics.append(Diagnostic("FILING_UNAVAILABLE", "error",
        "Electronic filing is not implemented or authorized in this foundation."))
    return result
