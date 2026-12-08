"""Generic headless return-entry model built from verified field specifications.

This layer owns screen behavior only. Form adapters must supply the official
form, line, caption, kind, and choices; no tax fields are invented here.
"""
from dataclasses import asdict, dataclass
from collections.abc import Mapping
import re

from .diagnostics import make

_MONEY = re.compile(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,2})?\Z")


@dataclass(frozen=True)
class EntryField:
    name: str
    caption: str
    form: str
    line: str
    kind: str = "money"
    required: bool = True
    choices: tuple = ()


@dataclass(frozen=True)
class EntrySection:
    key: str
    title: str
    fields: tuple


@dataclass(frozen=True)
class EntryFieldView:
    name: str
    caption: str
    form: str
    line: str
    value: str
    status: str


@dataclass(frozen=True)
class EntryDiagnostic:
    severity: str
    form: str
    line: str
    message: str
    fix: str
    field: str


@dataclass(frozen=True)
class EntrySectionView:
    key: str
    title: str
    status: str
    fields: tuple


@dataclass(frozen=True)
class EntryScreenModel:
    tax_year: int
    sections: tuple
    diagnostics: tuple
    ready: bool
    focus: str | None

    def to_dict(self):
        return asdict(self)


def _validate_specs(sections):
    if not isinstance(sections, tuple):
        sections = tuple(sections)
    names = set()
    for section in sections:
        if not isinstance(section, EntrySection) or not section.key or not section.title:
            raise ValueError("Entry sections require non-empty keys and titles.")
        for field in section.fields:
            if (not isinstance(field, EntryField) or not field.name or field.name in names
                    or not field.caption or not field.form or not field.line):
                raise ValueError("Entry fields require unique names and verified captions.")
            if field.kind not in ("money", "choice"):
                raise ValueError("Entry field kind must be money or choice.")
            if field.kind == "choice" and (not field.choices or any(not isinstance(x, str) for x in field.choices)):
                raise ValueError("Choice fields require non-empty string choices.")
            names.add(field.name)
    return sections


def build_entry_screen(source: Mapping, *, tax_year: int, sections) -> EntryScreenModel:
    """Build an immutable entry model from verified caller-supplied specifications."""
    if not isinstance(source, Mapping):
        raise TypeError("Return entry values must be a mapping.")
    if type(tax_year) is not int or tax_year < 2010:
        raise ValueError("Return entry tax year must be a supported integer.")
    sections = _validate_specs(sections)
    fields = tuple(field for section in sections for field in section.fields)
    values = {field.name: "" if source.get(field.name) is None else str(source.get(field.name)).strip()
              for field in fields}
    diagnostics = []
    for field in fields:
        value = values[field.name]
        if not value:
            if field.required:
                diagnostics.append(EntryDiagnostic("blocker", field.form, field.line,
                    f"{field.caption} is blank.", f"Enter {field.caption.lower()}.", field.name))
            continue
        if field.kind == "money" and not _MONEY.fullmatch(value):
            diagnostics.append(EntryDiagnostic("blocker", field.form, field.line,
                f"{field.caption} must be a non-negative amount with up to two decimals.",
                f"Re-enter {field.caption.lower()} as digits such as 1200.50.", field.name))
        elif field.kind == "choice" and value not in field.choices:
            diagnostics.append(EntryDiagnostic("blocker", field.form, field.line,
                f"{field.caption} must be one of: {', '.join(field.choices)}.",
                f"Choose one of: {', '.join(field.choices)}.", field.name))
    by_field = {field.name: tuple(d for d in diagnostics if d.field == field.name) for field in fields}
    views = []
    for section in sections:
        field_views = []
        section_diags = [d for field in section.fields for d in by_field[field.name]]
        for field in section.fields:
            value = values[field.name]
            status = "missing" if not value and field.required else "empty" if not value else "invalid" if by_field[field.name] else "ok"
            field_views.append(EntryFieldView(field.name, field.caption, field.form, field.line, value, status))
        status = "blocked" if any(d.severity == "blocker" for d in section_diags) else "ok"
        views.append(EntrySectionView(section.key, section.title, status, tuple(field_views)))
    return EntryScreenModel(tax_year, tuple(views), tuple(diagnostics), not diagnostics,
                            diagnostics[0].field if diagnostics else None)


def personal_return_sections():
    """Adapt the existing verified Form 1040 screen specs to this generic model."""
    from .personal_return_screen import SECTIONS as PERSONAL_SECTIONS

    return tuple(EntrySection(
        section.key,
        section.title,
        tuple(EntryField(field.name, field.label, field.form, field.line,
                         field.kind, field.required, field.choices)
              for field in section.fields),
    ) for section in PERSONAL_SECTIONS)
