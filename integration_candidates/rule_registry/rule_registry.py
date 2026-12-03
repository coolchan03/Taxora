"""Strict, year-specific rule metadata and exact integer-cent evaluation.

This is an integration candidate, not an implemented tax-law package.
No statutory rates, legal formulas, or claims of tax coverage are embedded.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
import heapq
import re
from types import MappingProxyType
from typing import Callable, Iterable, Mapping
from urllib.parse import urlsplit


class RegistryError(ValueError):
    """Invalid metadata or request; never silently fall back to another year."""


class CoverageError(RegistryError):
    pass


class MissingInputs(RegistryError):
    def __init__(self, names: Iterable[str]):
        self.names = tuple(sorted(names))
        super().__init__(f"Missing explicit inputs: {', '.join(self.names)}")


class CalculationError(RegistryError):
    pass


_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]*\Z")
_JURISDICTION = re.compile(r"US-(?:FED|[A-Z]{2})(?:/[A-Z0-9][A-Z0-9-]*)*\Z")


def _token(value: str, label: str) -> None:
    if not isinstance(value, str) or not _TOKEN.fullmatch(value):
        raise RegistryError(f"Invalid {label}: {value!r}")


def _sequence(items: Iterable, label: str) -> tuple:
    if isinstance(items, (str, bytes)):
        raise RegistryError(f"{label} must be a sequence, not text")
    return tuple(items)


def _names(items: Iterable[str], label: str) -> tuple[str, ...]:
    names = _sequence(items, label)
    for name in names:
        _token(name, label)
    if len(set(names)) != len(names):
        raise RegistryError(f"Duplicate {label}")
    return names


@dataclass(frozen=True, order=True)
class Scope:
    year: int
    jurisdiction: str
    return_type: str

    def __post_init__(self) -> None:
        if type(self.year) is not int or not 2010 <= self.year <= 9999:
            raise RegistryError("Only tax years 2010 onward are supported by this registry")
        if not isinstance(self.jurisdiction, str) or not _JURISDICTION.fullmatch(self.jurisdiction):
            raise RegistryError("Invalid jurisdiction identifier")
        _token(self.return_type, "return type")


class Status(str, Enum):
    UNIMPLEMENTED = "unimplemented"
    PARTIAL = "partial"
    VERIFIED = "verified"


@dataclass(frozen=True)
class Evidence:
    """A reference declared by the rule package maintainer, not an automated attestation."""
    authority_url: str
    locator: str
    test_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.authority_url, str):
            raise RegistryError("Invalid authority URL")
        url = urlsplit(self.authority_url)
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise RegistryError("Evidence requires an HTTPS source without credentials")
        if not isinstance(self.locator, str) or not self.locator.strip():
            raise RegistryError("Evidence requires a source section or page locator")
        _token(self.test_id, "test evidence identifier")


@dataclass(frozen=True)
class Coverage:
    form: str
    status: Status
    outputs: tuple[str, ...] = ()
    evidence: tuple[Evidence, ...] = ()
    limitation: str = ""

    def __post_init__(self) -> None:
        _token(self.form, "form")
        if not isinstance(self.status, Status):
            raise RegistryError("Coverage status must be a Status value")
        object.__setattr__(self, "outputs", _names(self.outputs, "output identifier"))
        object.__setattr__(self, "evidence", _sequence(self.evidence, "evidence"))
        if any(not isinstance(item, Evidence) for item in self.evidence):
            raise RegistryError("Invalid coverage evidence")
        if not isinstance(self.limitation, str):
            raise RegistryError("Invalid coverage limitation")
        if self.status is Status.VERIFIED:
            if not self.outputs or not self.evidence or self.limitation.strip():
                raise RegistryError("Verified metadata needs outputs, evidence and no unresolved limitation")
        elif not self.limitation.strip():
            raise RegistryError("Nonverified coverage requires an explicit limitation")
        if self.status is Status.UNIMPLEMENTED and self.outputs:
            raise RegistryError("Unimplemented coverage cannot advertise calculation outputs")


# All monetary facts are signed integer cents. No implicit rounding, float
# coercion, or missing-value defaults. Nonmonetary facts belong in an adapter.
Formula = Callable[[Mapping[str, int]], int]


@dataclass(frozen=True)
class Rule:
    key: str
    dependencies: tuple[str, ...] = ()
    formula: Formula | None = None

    def __post_init__(self) -> None:
        _token(self.key, "rule identifier")
        object.__setattr__(self, "dependencies", _names(self.dependencies, "dependency"))
        if self.formula is None and self.dependencies:
            raise RegistryError(f"Input rule {self.key} cannot have dependencies")
        if self.formula is not None and not callable(self.formula):
            raise RegistryError(f"Formula for {self.key} is not callable")

    @property
    def is_input(self) -> bool:
        return self.formula is None


def _index(items: Iterable, attribute: str, kind: type) -> Mapping:
    result = {}
    for item in items:
        if not isinstance(item, kind):
            raise RegistryError(f"Expected {kind.__name__} metadata")
        key = getattr(item, attribute)
        if key in result:
            raise RegistryError(f"Duplicate {kind.__name__}: {key}")
        result[key] = item
    return MappingProxyType(result)


def _cents(value: int, key: str) -> int:
    if type(value) is not int:
        raise CalculationError(f"{key} must be signed integer cents; got {type(value).__name__}")
    return value


@dataclass(frozen=True)
class Result:
    scope: Scope
    revision: str
    forms: tuple[str, ...]
    outputs: Mapping[str, int]
    trace: Mapping[str, int]


@dataclass(frozen=True, init=False)
class RulePack:
    scope: Scope
    revision: str
    rules: Mapping[str, Rule]
    coverage: Mapping[str, Coverage]
    _order: tuple[str, ...]

    def __init__(self, scope: Scope, revision: str, rules: Iterable[Rule],
                 coverage: Iterable[Coverage]):
        if not isinstance(scope, Scope):
            raise RegistryError("Invalid rule pack scope")
        _token(revision, "revision")
        rule_map = _index(rules, "key", Rule)
        form_map = _index(coverage, "form", Coverage)
        if not form_map:
            raise RegistryError("A rule pack must declare at least one coverage record")
        children: dict[str, list[str]] = defaultdict(list)
        degree = {}
        for name, rule in rule_map.items():
            degree[name] = len(rule.dependencies)
            for dep in rule.dependencies:
                if dep not in rule_map:
                    raise RegistryError(f"Rule {name} references unknown dependency {dep}")
                children[dep].append(name)
        for form in form_map.values():
            for output in form.outputs:
                if output not in rule_map:
                    raise RegistryError(f"Form {form.form} references unknown output {output}")
                if rule_map[output].is_input:
                    raise RegistryError(f"Form {form.form} output {output} must be calculated")
        ready = [name for name, count in degree.items() if count == 0]
        heapq.heapify(ready)
        order = []
        while ready:
            name = heapq.heappop(ready)
            order.append(name)
            for child in children[name]:
                degree[child] -= 1
                if degree[child] == 0:
                    heapq.heappush(ready, child)
        if len(order) != len(rule_map):
            unresolved = sorted(name for name, count in degree.items() if count)
            raise RegistryError(f"Cyclic dependency or dependent of cycle: {', '.join(unresolved)}")
        object.__setattr__(self, "scope", scope)
        object.__setattr__(self, "revision", revision)
        object.__setattr__(self, "rules", rule_map)
        object.__setattr__(self, "coverage", form_map)
        object.__setattr__(self, "_order", tuple(order))

    def plan(self, forms: Iterable[str]) -> tuple[str, ...]:
        names = _names(forms, "requested form")
        if not names:
            raise CoverageError("At least one form must be requested")
        blocked = []
        needed = set()
        for name in names:
            item = self.coverage.get(name)
            if item is None:
                blocked.append(f"{name}: unknown")
            elif item.status is not Status.VERIFIED:
                blocked.append(f"{name}: {item.status.value} ({item.limitation})")
            else:
                needed.update(item.outputs)
        if blocked:
            raise CoverageError("Calculation coverage blocked: " + "; ".join(blocked))
        pending = list(needed)
        while pending:
            name = pending.pop()
            for dep in self.rules[name].dependencies:
                if dep not in needed:
                    needed.add(dep)
                    pending.append(dep)
        return tuple(name for name in self._order if name in needed)

    def calculate(self, forms: Iterable[str], inputs: Mapping[str, int]) -> Result:
        names = _names(forms, "requested form")
        plan = self.plan(names)
        # Snapshot caller inputs before calculation; do not allow an override
        # of derived facts or a typo to masquerade as a source input.
        supplied = dict(inputs)
        for key, value in supplied.items():
            if not isinstance(key, str) or key not in self.rules:
                raise CalculationError(f"Unknown input {key!r}")
            if not self.rules[key].is_input:
                raise CalculationError(f"Cannot override derived rule {key}")
            _cents(value, key)
        required = {name for name in plan if self.rules[name].is_input}
        if required - supplied.keys():
            raise MissingInputs(required - supplied.keys())
        values: dict[str, int] = {}
        for name in plan:
            rule = self.rules[name]
            if rule.is_input:
                values[name] = supplied[name]
            else:
                deps = MappingProxyType({key: values[key] for key in rule.dependencies})
                try:
                    # Callbacks must be trusted, pure and deterministic. This
                    # is not a sandbox for uploaded or AI-generated code.
                    assert rule.formula is not None
                    values[name] = _cents(rule.formula(deps), name)
                except Exception as exc:
                    raise CalculationError(f"Calculation failed at {name}: {type(exc).__name__}") from exc
        output_names = sorted({key for name in names for key in self.coverage[name].outputs})
        return Result(self.scope, self.revision, tuple(sorted(names)),
                      MappingProxyType({key: values[key] for key in output_names}),
                      MappingProxyType(values))


@dataclass(frozen=True, init=False)
class Registry:
    """Immutable collection of explicitly selected year/jurisdiction revisions."""
    _packs: Mapping[tuple[Scope, str], RulePack]

    def __init__(self, packs: Iterable[RulePack] = ()):
        result = {}
        for pack in packs:
            if not isinstance(pack, RulePack):
                raise RegistryError("Invalid rule pack")
            key = (pack.scope, pack.revision)
            if key in result:
                raise RegistryError(f"Duplicate rule pack {key}")
            result[key] = pack
        object.__setattr__(self, "_packs", MappingProxyType(result))

    def get(self, scope: Scope, revision: str) -> RulePack:
        if not isinstance(scope, Scope):
            raise RegistryError("Invalid rule pack scope")
        _token(revision, "revision")
        try:
            return self._packs[(scope, revision)]
        except KeyError as exc:
            raise CoverageError(f"No exact package for {scope} revision {revision}") from exc

    def inventory(self) -> tuple[tuple[Scope, str, Coverage], ...]:
        return tuple((scope, revision, pack.coverage[form])
                     for (scope, revision), pack in sorted(self._packs.items())
                     for form in sorted(pack.coverage))

    def manifest(self) -> dict:
        """JSON-ready coverage inventory; contains no return inputs or results."""
        packages = []
        for (scope, revision), pack in sorted(self._packs.items()):
            packages.append({
                "tax_year": scope.year,
                "jurisdiction": scope.jurisdiction,
                "return_type": scope.return_type,
                "revision": revision,
                "forms": [{
                    "form": item.form,
                    "status": item.status.value,
                    "outputs": list(item.outputs),
                    "limitation": item.limitation,
                    "evidence": [{"authority_url": ref.authority_url,
                                  "locator": ref.locator, "test_id": ref.test_id}
                                 for ref in item.evidence],
                } for _, item in sorted(pack.coverage.items())],
                "rules": [{"key": key, "kind": "input" if rule.is_input else "calculated",
                           "dependencies": list(rule.dependencies)}
                          for key, rule in sorted(pack.rules.items())],
            })
        return {"schema_version": 1, "packages": packages}
