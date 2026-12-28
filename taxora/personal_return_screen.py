"""Headless view model for the personal (Form 1040) return screen.

Gathers the personal return inputs, runs diagnostic checks, and returns a
ScreenModel: sections, field values, status per section and field, and error
guidance that targets the field to fix. No Tk, no I/O, no mutation of inputs.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass

from .diagnostics import Diagnostic, DiagnosticError, make

TAX_YEAR = 2025
GENERAL = "general"
SEVERITY_RANK = {"blocker": 0, "warning": 1, "info": 2}
MONEY_RE = re.compile(r"\d+(?:\.\d{1,2})?")


@dataclass(frozen=True)
class FieldSpec:
    name: str
    label: str
    kind: str  # "money" or "choice"
    form: str
    line: str
    required: bool = True
    choices: tuple = ()


@dataclass(frozen=True)
class SectionSpec:
    key: str
    title: str
    fields: tuple


SECTIONS = (
    SectionSpec("filing", "Filing status", (
        FieldSpec("filing_status", "Filing status", "choice", "Form 1040", "1",
                  choices=("single", "mfj", "mfs", "hoh", "qss")),
    )),
    SectionSpec("income", "Income", (
        FieldSpec("wages", "Wages, salaries, tips", "money", "Form 1040", "1a"),
        FieldSpec("interest", "Taxable interest", "money", "Form 1040", "2b"),
        FieldSpec("ordinary_dividends", "Ordinary dividends", "money", "Form 1040", "3b"),
        FieldSpec("business_income", "Business income", "money", "Schedule 1", "3"),
    )),
    SectionSpec("deductions", "Deductions", (
        FieldSpec("deduction_method", "Deduction method", "choice", "Form 1040", "12",
                  choices=("standard", "itemized")),
        FieldSpec("itemized_total", "Itemized deductions total", "money", "Schedule A", "17",
                  required=False),
    )),
    SectionSpec("payments", "Payments", (
        FieldSpec("withholding", "Federal income tax withheld", "money", "Form 1040", "25a"),
        FieldSpec("estimated_payments", "Estimated tax payments", "money", "Form 1040", "26"),
    )),
)

FIELDS = {f.name: f for s in SECTIONS for f in s.fields}
_SECTION_OF = {f.name: s.key for s in SECTIONS for f in s.fields}
_FIELD_AT = {(f.form, f.line): f.name for f in FIELDS.values()}


@dataclass(frozen=True)
class FieldView:
    name: str
    label: str
    form: str
    line: str
    value: str
    status: str  # ok, missing, invalid, warning, empty


@dataclass(frozen=True)
class SectionView:
    key: str
    title: str
    status: str  # ok, warning, blocked
    fields: tuple


@dataclass(frozen=True)
class GuidanceItem:
    severity: str
    form: str
    line: str
    message: str
    fix: str
    section: str
    field: str | None


@dataclass(frozen=True)
class ScreenModel:
    tax_year: int
    sections: tuple
    guidance: tuple
    ready: bool
    focus: str | None

    def to_dict(self) -> dict:
        return asdict(self)


def gather_values(source: Mapping) -> dict:
    """Normalize raw inputs to every known field as a stripped string."""
    if not isinstance(source, Mapping):
        raise TypeError("Personal return inputs must be a mapping.")
    values = {}
    for name in FIELDS:
        raw = source.get(name)
        values[name] = "" if raw is None else str(raw).strip()
    return values


def _missing_check(values: dict) -> list:
    found = []
    for f in FIELDS.values():
        if f.required and values[f.name] == "":
            found.append(make(
                "blocker", f.form, f.line, f"{f.label} is blank.",
                f"Enter {f.label.lower()} on {f.form} line {f.line}.",
            ))
    return found


def _format_check(values: dict) -> list:
    found = []
    for f in FIELDS.values():
        value = values[f.name]
        if value == "":
            continue
        if f.kind == "money" and not MONEY_RE.fullmatch(value):
            found.append(make(
                "blocker", f.form, f.line,
                f"{f.label} must be a non-negative amount with up to two decimals.",
                f"Re-enter {f.label.lower()} as digits such as 1200 or 1200.50.",
            ))
        if f.kind == "choice" and value not in f.choices:
            found.append(make(
                "blocker", f.form, f.line,
                f"{f.label} must be one of: {', '.join(f.choices)}.",
                f"Pick one of: {', '.join(f.choices)}.",
            ))
    return found


def _deduction_check(values: dict) -> list:
    found = []
    method = values["deduction_method"]
    total = values["itemized_total"]
    if method == "itemized" and total == "":
        found.append(make(
            "blocker", "Schedule A", "17",
            "Itemized deductions are elected but the Schedule A total is blank.",
            "Enter the Schedule A line 17 total, or change Form 1040 line 12 to standard.",
        ))
    if method == "standard" and total != "":
        found.append(make(
            "warning", "Schedule A", "17",
            "A Schedule A total is entered but the standard deduction is elected.",
            "Clear Schedule A line 17, or elect itemized on Form 1040 line 12.",
        ))
    return found


DEFAULT_CHECKS = (_missing_check, _format_check, _deduction_check)


def _run_checks(checks: Iterable[Callable], values: dict) -> list:
    """Collect diagnostics from every check. A refusal keeps its own diagnostic."""
    found = []
    for check in checks:
        try:
            found.extend(list(check(values)))
        except DiagnosticError as exc:
            found.append(exc.diagnostic)
        except ValueError as exc:
            found.append(make(
                "blocker", "Form 1040", "general",
                str(exc).strip() or "A return check failed.",
                "Review the inputs and run the check again.",
            ))
    return found


def _guidance(diagnostic: Diagnostic) -> GuidanceItem:
    field = _FIELD_AT.get((diagnostic.form, diagnostic.line))
    return GuidanceItem(
        severity=diagnostic.severity,
        form=diagnostic.form,
        line=diagnostic.line,
        message=diagnostic.message,
        fix=diagnostic.fix,
        section=_SECTION_OF[field] if field else GENERAL,
        field=field,
    )


def _field_view(spec: FieldSpec, value: str, guidance: tuple) -> FieldView:
    targeting = [g for g in guidance if g.field == spec.name]
    if value == "":
        status = "missing" if spec.required else "empty"
    elif any(g.severity == "blocker" for g in targeting):
        status = "invalid"
    elif targeting:
        status = "warning"
    else:
        status = "ok"
    return FieldView(spec.name, spec.label, spec.form, spec.line, value, status)


def _section_view(spec: SectionSpec, values: dict, guidance: tuple) -> SectionView:
    severities = {g.severity for g in guidance if g.section == spec.key}
    if "blocker" in severities:
        status = "blocked"
    elif "warning" in severities:
        status = "warning"
    else:
        status = "ok"
    fields = tuple(_field_view(f, values[f.name], guidance) for f in spec.fields)
    return SectionView(spec.key, spec.title, status, fields)


def build_screen(source: Mapping, checks: Iterable[Callable] = DEFAULT_CHECKS) -> ScreenModel:
    values = gather_values(source)
    diagnostics = _run_checks(checks, values)
    guidance = tuple(sorted(
        (_guidance(d) for d in diagnostics),
        key=lambda g: SEVERITY_RANK.get(g.severity, len(SEVERITY_RANK)),
    ))
    sections = tuple(_section_view(s, values, guidance) for s in SECTIONS)
    ready = not any(g.severity == "blocker" for g in guidance)
    focus = next((g.field for g in guidance if g.field), None)
    return ScreenModel(TAX_YEAR, sections, guidance, ready, focus)


def render_text(model: ScreenModel) -> str:
    """Return a plain-text summary of a personal return screen model for printing or export."""
    if not isinstance(model, ScreenModel):
        raise TypeError("Personal return export needs a ScreenModel.")
    lines = [f"Form 1040 ({model.tax_year}) personal return - "
             + ("ready for review" if model.ready else "needs attention")]
    for section in model.sections:
        lines.append(f"{section.title} [{section.status}]")
        for field in section.fields:
            value = field.value if field.value != "" else "-"
            lines.append(f"  {field.label} ({field.form} line {field.line}): {value} [{field.status}]")
    if model.guidance:
        lines.append("Guidance")
        for item in model.guidance:
            lines.append(f"  [{item.severity}] {item.form} line {item.line}: {item.message} Fix: {item.fix}")
    return "\n".join(lines) + "\n"
