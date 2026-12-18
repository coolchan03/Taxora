"""Fail-closed preparation diagnostics; no statutory tax rules or filing API.

The application must supply a trusted policy and truthful engine/review receipts.
No values, raw exceptions, taxpayer identifiers or source document text appear
in diagnostic messages. The adapter owns authentication and receipt issuance.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum, IntEnum
import re
from types import MappingProxyType
from typing import Mapping
from uuid import UUID


class PolicyError(ValueError):
    """Malformed configuration or adapter contract, never a taxpayer value."""


_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z", re.ASCII)
_JURISDICTION = re.compile(r"US-(?:FED|[A-Z]{2})(?:/[A-Z0-9][A-Z0-9-]*)*\Z", re.ASCII)


def _token(value: str) -> None:
    if not isinstance(value, str) or not _TOKEN.fullmatch(value):
        raise PolicyError("Expected a controlled metadata identifier")


def _uuid(value: str) -> bool:
    try:
        return type(value) is str and str(UUID(value)) == value and UUID(value).int != 0
    except (TypeError, ValueError, AttributeError):
        return False


def _require_uuid(value: str) -> None:
    if not _uuid(value):
        raise PolicyError("Expected an opaque, nonzero canonical UUID")


def _enum(value, cls) -> None:
    if not isinstance(value, cls):
        raise PolicyError("Invalid contract enumeration")


def _flag(value) -> None:
    if type(value) is not bool:
        raise PolicyError("Expected explicit Boolean attestation")


def _frozen_map(values, cls):
    if not isinstance(values, Mapping):
        raise PolicyError("Expected a mapping of typed records")
    copy = dict(values)
    for key, value in copy.items():
        _token(key)
        if type(value) is not cls:
            raise PolicyError("Invalid record type")
    return MappingProxyType(copy)


def _scalar(value) -> None:
    # Floats are accepted only as invalid data to be diagnosed, never as money.
    if value is not None and type(value) not in (str, int, bool, float):
        raise PolicyError("Input adapter must supply an immutable scalar")


def decimal_to_cents(value: Decimal) -> int:
    """Convert an upstream Decimal exactly, without ambient-context rounding.

    Subcent values require the selected year's explicit rounding rule upstream.
    The 128-digit/exponent guard is an adapter resource limit, not a tax limit.
    """
    if type(value) is not Decimal or not value.is_finite():
        raise PolicyError("Expected a finite Decimal monetary result")
    if value.is_zero():
        return 0
    sign, digits, exponent = value.as_tuple()
    if len(digits) > 128 or abs(exponent) > 128:
        raise PolicyError("Monetary result exceeds adapter resource limits")
    coefficient = 0
    for digit in digits:
        coefficient = coefficient * 10 + digit
    shift = exponent + 2
    if shift >= 0:
        cents = coefficient * 10 ** shift
    else:
        cents, remainder = divmod(coefficient, 10 ** (-shift))
        if remainder:
            raise PolicyError("Monetary result requires explicit subcent rounding upstream")
    return -cents if sign else cents


@dataclass(frozen=True)
class Scope:
    year: int
    jurisdiction: str
    return_type: str

    def __post_init__(self):
        if type(self.year) is not int or not 2010 <= self.year <= 9999:
            raise PolicyError("Tax year outside supported range")
        if not isinstance(self.jurisdiction, str) or not _JURISDICTION.fullmatch(self.jurisdiction):
            raise PolicyError("Invalid jurisdiction identifier")
        _token(self.return_type)


class Kind(Enum):
    CENTS = "integer_cents"
    INTEGER = "integer"
    FLAG = "boolean"
    TEXT = "nonblank_text"

    def accepts(self, value) -> bool:
        if self in (Kind.CENTS, Kind.INTEGER):
            return type(value) is int
        if self is Kind.FLAG:
            return type(value) is bool
        return type(value) is str and bool(value.strip()) and not any(ord(c) < 32 for c in value)


class FactState(Enum):
    MISSING = "missing"
    PROPOSED = "proposed"
    CONFIRMED = "confirmed"
    NOT_APPLICABLE = "not_applicable"


@dataclass(frozen=True)
class Fact:
    state: FactState
    value: object = field(default=None, repr=False)
    evidence_ref: str | None = field(default=None, repr=False)

    def __post_init__(self):
        _enum(self.state, FactState)
        _scalar(self.value)
        if self.evidence_ref is not None:
            _require_uuid(self.evidence_ref)
        if self.state in (FactState.MISSING, FactState.NOT_APPLICABLE) and self.value is not None:
            raise PolicyError("Missing or inapplicable facts cannot carry values")


@dataclass(frozen=True)
class Snapshot:
    scope: Scope
    snapshot_id: str = field(repr=False)
    facts: Mapping[str, Fact] = field(repr=False)

    def __post_init__(self):
        if type(self.scope) is not Scope:
            raise PolicyError("Expected scope")
        _require_uuid(self.snapshot_id)
        object.__setattr__(self, "facts", _frozen_map(self.facts, Fact))


@dataclass(frozen=True)
class Condition:
    """Applicability determined by an explicitly confirmed Boolean fact."""
    key: str
    expected: bool = True

    def __post_init__(self):
        _token(self.key)
        _flag(self.expected)


@dataclass(frozen=True)
class Requirement:
    key: str
    kind: Kind
    when: tuple[Condition, ...] = ()
    advisory: bool = False  # input-only; must not be used in computation

    def __post_init__(self):
        _token(self.key)
        _enum(self.kind, Kind)
        _flag(self.advisory)
        object.__setattr__(self, "when", tuple(self.when))
        if any(type(c) is not Condition for c in self.when):
            raise PolicyError("Invalid applicability condition")
        if len({c.key for c in self.when}) != len(self.when):
            raise PolicyError("Duplicate applicability condition")


def _requirements(values):
    items = tuple(values)
    if not items or any(type(r) is not Requirement for r in items):
        raise PolicyError("Explicit, nonempty requirement inventory needed")
    if len({r.key for r in items}) != len(items):
        raise PolicyError("Duplicate requirement")
    return tuple(sorted(items, key=lambda r: r.key))


@dataclass(frozen=True)
class Policy:
    """Trusted, reviewed metadata; must be selected by exact scope, never fallback."""
    scope: Scope
    revision: str
    rule_revision: str
    inputs: tuple[Requirement, ...]
    outputs: tuple[Requirement, ...]

    def __post_init__(self):
        if type(self.scope) is not Scope:
            raise PolicyError("Expected scope")
        _token(self.revision)
        _token(self.rule_revision)
        object.__setattr__(self, "inputs", _requirements(self.inputs))
        object.__setattr__(self, "outputs", _requirements(self.outputs))
        if not any(not r.advisory and not r.when for r in self.inputs):
            raise PolicyError("At least one unconditional required input needed")
        if not any(not r.when for r in self.outputs) or any(r.advisory for r in self.outputs):
            raise PolicyError("Required output inventory cannot be entirely conditional or advisory")
        flags = {r.key for r in self.inputs if r.kind is Kind.FLAG and not r.when and not r.advisory}
        for r in self.inputs + self.outputs:
            if any(c.key not in flags for c in r.when):
                raise PolicyError("Applicability must use an unconditional required Boolean input")


class OutputState(Enum):
    VERIFIED = "verified"
    MISSING = "missing"
    DEFAULTED = "defaulted"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class Output:
    state: OutputState
    value: object = field(default=None, repr=False)
    trace_ref: str | None = field(default=None, repr=False)

    def __post_init__(self):
        _enum(self.state, OutputState)
        _scalar(self.value)
        if self.trace_ref is not None:
            _require_uuid(self.trace_ref)


class EngineState(Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class CalculationReceipt:
    scope: Scope
    snapshot_id: str = field(repr=False)
    policy_revision: str
    rule_revision: str
    run_id: str = field(repr=False)
    state: EngineState
    coverage_confirmed: bool
    dependencies_confirmed: bool
    outputs: Mapping[str, Output] = field(repr=False)

    def __post_init__(self):
        if type(self.scope) is not Scope:
            raise PolicyError("Expected scope")
        _require_uuid(self.snapshot_id)
        _require_uuid(self.run_id)
        _token(self.policy_revision)
        _token(self.rule_revision)
        _enum(self.state, EngineState)
        _flag(self.coverage_confirmed)
        _flag(self.dependencies_confirmed)
        object.__setattr__(self, "outputs", _frozen_map(self.outputs, Output))


@dataclass(frozen=True)
class ReviewReceipt:
    """Issued by authorized review workflow, not by this evaluator."""
    snapshot_id: str = field(repr=False)
    policy_revision: str
    run_id: str = field(repr=False)
    reviewer_ref: str = field(repr=False)
    acknowledged_warnings: tuple[str, ...] = ()

    def __post_init__(self):
        for value in (self.snapshot_id, self.run_id, self.reviewer_ref):
            _require_uuid(value)
        _token(self.policy_revision)
        object.__setattr__(self, "acknowledged_warnings", tuple(self.acknowledged_warnings))
        for key in self.acknowledged_warnings:
            _token(key)
        if len(set(self.acknowledged_warnings)) != len(self.acknowledged_warnings):
            raise PolicyError("Duplicate warning acknowledgment")


class Stage(IntEnum):
    CALCULATION = 1
    REVIEW = 2
    FINALIZATION = 3  # local finalization only, never transmission permission


class Severity(Enum):
    BLOCKER = "blocker"
    WARNING = "warning"


_MESSAGES = {
    "POLICY_MISSING": "No diagnostic policy is available for this exact return scope.",
    "POLICY_SCOPE_MISMATCH": "Diagnostic policy does not match the return scope.",
    "APPLICABILITY_UNKNOWN": "Confirm the applicability inputs before proceeding.",
    "INPUT_MISSING": "Required input has not been supplied.",
    "INPUT_UNCONFIRMED": "Review and confirm the proposed input.",
    "INPUT_INAPPLICABLE": "The input is required but has been marked inapplicable.",
    "INPUT_INVALID": "Input does not match the expected data type.",
    "INPUT_EVIDENCE_MISSING": "Input lacks a confirmed source or entry record.",
    "CALCULATION_MISSING": "Run a calculation for the current return.",
    "CALCULATION_STALE": "Calculation belongs to another snapshot, scope or policy revision.",
    "CALCULATION_INCOMPLETE": "Calculation did not complete successfully.",
    "CALCULATION_FAILED": "Calculation failed; review protected engine logs.",
    "CALCULATION_UNSUPPORTED": "Calculation engine reports unsupported coverage.",
    "COVERAGE_UNCONFIRMED": "Required form and rule coverage has not been verified.",
    "DEPENDENCIES_UNCONFIRMED": "Complete dependency resolution has not been verified.",
    "OUTPUT_MISSING": "A required result is missing.",
    "OUTPUT_DEFAULTED": "A required result depends on an unverified default.",
    "OUTPUT_FAILED": "A required result failed calculation.",
    "OUTPUT_UNSUPPORTED": "A required result is unsupported.",
    "OUTPUT_INVALID": "A required result has an invalid data type.",
    "OUTPUT_TRACE_MISSING": "A required result lacks calculation trace evidence.",
    "REVIEW_MISSING": "Authorized local review has not been recorded.",
    "REVIEW_STALE": "Review does not match the current snapshot and calculation.",
    "WARNINGS_UNACKNOWLEDGED": "Review must acknowledge all current advisory findings.",
}


@dataclass(frozen=True)
class Issue:
    code: str
    stage: Stage
    severity: Severity
    target: str = "return"

    @property
    def message(self) -> str:
        return _MESSAGES[self.code]

    @property
    def issue_id(self) -> str:
        return f"{self.code}:{self.target}"

    def as_dict(self) -> dict:
        return {"id": self.issue_id, "code": self.code, "stage": self.stage.name.lower(),
                "severity": self.severity.value, "target": self.target, "message": self.message}


@dataclass(frozen=True)
class Report:
    issues: tuple[Issue, ...]

    def ready(self, stage: Stage) -> bool:
        _enum(stage, Stage)
        return not any(i.severity is Severity.BLOCKER and i.stage <= stage for i in self.issues)

    def as_dict(self) -> dict:
        return {"calculation_ready": self.ready(Stage.CALCULATION),
                "review_ready": self.ready(Stage.REVIEW),
                "local_finalization_ready": self.ready(Stage.FINALIZATION),
                "issues": [i.as_dict() for i in self.issues]}


def _input_code(fact: Fact | None, kind: Kind) -> str | None:
    if fact is None or fact.state is FactState.MISSING:
        return "INPUT_MISSING"
    if fact.state is FactState.PROPOSED:
        return "INPUT_UNCONFIRMED"
    if fact.state is FactState.NOT_APPLICABLE:
        return "INPUT_INAPPLICABLE"
    if not kind.accepts(fact.value):
        return "INPUT_INVALID"
    if fact.evidence_ref is None:
        return "INPUT_EVIDENCE_MISSING"
    return None


def _applicable(req: Requirement, facts: Mapping[str, Fact]) -> bool | None:
    unknown = False
    for condition in req.when:
        fact = facts.get(condition.key)
        if _input_code(fact, Kind.FLAG) is not None:
            unknown = True
        elif fact.value is not condition.expected:
            return False  # AND condition already false
    return None if unknown else True


def _output_code(output: Output | None, kind: Kind) -> str | None:
    if output is None:
        return "OUTPUT_MISSING"
    if output.state is not OutputState.VERIFIED:
        return "OUTPUT_" + output.state.name
    if not kind.accepts(output.value):
        return "OUTPUT_INVALID"
    if output.trace_ref is None:
        return "OUTPUT_TRACE_MISSING"
    return None


def diagnose(snapshot: Snapshot, policy: Policy | None,
             calculation: CalculationReceipt | None = None,
             review: ReviewReceipt | None = None) -> Report:
    """Recompute findings from immutable inputs; no cached or dismissible blockers."""
    if type(snapshot) is not Snapshot or (policy is not None and type(policy) is not Policy):
        raise PolicyError("Invalid snapshot or policy")
    if calculation is not None and type(calculation) is not CalculationReceipt:
        raise PolicyError("Invalid calculation receipt")
    if review is not None and type(review) is not ReviewReceipt:
        raise PolicyError("Invalid review receipt")
    issues: list[Issue] = []

    def add(code, stage, target="return", severity=Severity.BLOCKER):
        issues.append(Issue(code, stage, severity, target))

    def finish():
        return Report(tuple(sorted(issues, key=lambda i: (i.stage, i.target, i.code))))

    if policy is None:
        add("POLICY_MISSING", Stage.CALCULATION)
        return finish()
    if policy.scope != snapshot.scope:
        add("POLICY_SCOPE_MISMATCH", Stage.CALCULATION)
        return finish()

    for req in policy.inputs:
        applies = _applicable(req, snapshot.facts)
        if applies is False:
            continue
        code = ("APPLICABILITY_UNKNOWN" if applies is None else
                _input_code(snapshot.facts.get(req.key), req.kind))
        if code:
            add(code, Stage.CALCULATION, req.key,
                Severity.WARNING if req.advisory else Severity.BLOCKER)

    # Do not flood the reviewer with downstream errors before inputs are fixed.
    if not finish().ready(Stage.CALCULATION):
        return finish()
    if calculation is None:
        add("CALCULATION_MISSING", Stage.REVIEW)
        return finish()
    if (calculation.scope != snapshot.scope or calculation.snapshot_id != snapshot.snapshot_id
            or calculation.policy_revision != policy.revision
            or calculation.rule_revision != policy.rule_revision):
        add("CALCULATION_STALE", Stage.REVIEW)
        return finish()
    if calculation.state is not EngineState.COMPLETE:
        add("CALCULATION_" + calculation.state.name, Stage.REVIEW)
    if not calculation.coverage_confirmed:
        add("COVERAGE_UNCONFIRMED", Stage.REVIEW)
    if not calculation.dependencies_confirmed:
        add("DEPENDENCIES_UNCONFIRMED", Stage.REVIEW)
    for req in policy.outputs:
        applies = _applicable(req, snapshot.facts)
        if applies is False:
            continue
        code = ("APPLICABILITY_UNKNOWN" if applies is None else
                _output_code(calculation.outputs.get(req.key), req.kind))
        if code:
            add(code, Stage.REVIEW, req.key)
    if not finish().ready(Stage.REVIEW):
        return finish()
    if review is None:
        add("REVIEW_MISSING", Stage.FINALIZATION)
    elif (review.snapshot_id != snapshot.snapshot_id or review.policy_revision != policy.revision
          or review.run_id != calculation.run_id):
        add("REVIEW_STALE", Stage.FINALIZATION)
    elif set(review.acknowledged_warnings) != {i.issue_id for i in issues if i.severity is Severity.WARNING}:
        add("WARNINGS_UNACKNOWLEDGED", Stage.FINALIZATION)
    return finish()
