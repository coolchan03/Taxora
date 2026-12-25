"""Versioned rule package and calculation evidence contracts."""
from dataclasses import asdict, dataclass, field
from typing import Any
import hashlib
import json
from .diagnostics import refuse

def validate_year(year):
    if type(year) is not int or not 2010 <= year <= 9999:
        raise refuse('Model', 'n/a', "Tax year must be an integer from 2010 onward.", "Tax year must be an integer from 2010 onward.")
    return year

def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)

def fingerprint(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()

@dataclass(frozen=True)
class Input:
    name: str
    label: str
    kind: str = "money"
    choices: tuple[str, ...] = ()
    allow_negative: bool = False

@dataclass(frozen=True)
class Rule:
    id: str
    label: str
    operation: str
    dependencies: tuple[str, ...] = ()
    parameters: tuple[tuple[str, str], ...] = ()
    sources: tuple[str, ...] = ()

@dataclass(frozen=True)
class Source:
    id: str
    title: str
    url: str
    tax_year: int
    locator: str
    sha256: str = ""

@dataclass(frozen=True)
class Package:
    tax_year: int
    jurisdiction: str
    form: str
    version: str
    inputs: tuple[Input, ...]
    rules: tuple[Rule, ...]
    sources: tuple[Source, ...]
    coverage: str = "partial"

@dataclass(frozen=True)
class Diagnostic:
    code: str
    severity: str
    message: str
    fields: tuple[str, ...] = ()

    @property
    def blocks_filing(self):
        return self.severity == "error"

@dataclass
class CalculationResult:
    tax_year: int
    jurisdiction: str
    form: str
    package_version: str | None
    package_digest: str | None
    input_digest: str | None  # Validated normalized values and source refs, not a complete request digest.
    lines: dict[str, str] = field(default_factory=dict)
    trace: dict[str, Any] = field(default_factory=dict)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    required_attachments: list[dict[str, Any]] = field(default_factory=list)
    source_catalog: dict[str, Any] = field(default_factory=dict)

    @property
    def can_file(self):
        return self.package_version is not None and not any(d.blocks_filing for d in self.diagnostics)

    def to_dict(self):
        result = asdict(self)
        result["can_file"] = self.can_file
        # Frozen diagnostic tuples are internal; persistence uses JSON arrays.
        for diagnostic in result["diagnostics"]:
            diagnostic["fields"] = list(diagnostic["fields"])
        return result
