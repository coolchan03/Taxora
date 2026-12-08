"""Return entry field lists per form, each field carrying its printed line number and caption.

A field is (form, line, caption, type). Captions come only from a caption registry keyed by
(form, line). A line with no caption in the registry, or a blank one, refuses the whole form;
nothing is invented. Line lists come only from a sourced spec mapping; a form with no sourced
line list is refused as well.

SUPPORTED_FORMS lists the forms this model covers. form_1120s_p1 is excluded until that
print model exists.
"""
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

from taxora.diagnostics import DiagnosticError, make

FIELD_TYPES = frozenset(("amount", "text", "checkbox"))

SUPPORTED_FORMS = (
    "1040",
    "schedule_a",
    "schedule_c",
    "schedule_e",
    "form_8949",
    "form_4797",
    "form_8995a",
    "form_6251",
    "form_1120_p1",
)

# Sourced line lists (line, type) per form. Empty until each form's printed line numbers are
# verified against the official 2025 form; nothing is guessed here.
FORM_SPECS: Mapping[str, Tuple[Tuple[str, str], ...]] = {}


def _refused(form, line, message, fix):
    raise DiagnosticError(make("blocker", form, line, message, fix))


@dataclass(frozen=True)
class EntryField:
    form: str
    line: str
    caption: str
    type: str


def build_form_fields(
    form: str,
    *,
    registry: Mapping[Tuple[str, str], str],
    specs: Optional[Mapping[str, Sequence[Tuple[str, str]]]] = None,
) -> Tuple[EntryField, ...]:
    """Return the ordered field list for one form. Refuses the form if any field lacks a caption."""
    if form not in SUPPORTED_FORMS and specs is None:
        _refused(form, "form", f"unknown form {form!r}.", "Choose a form with a sourced entry specification.")
    source = FORM_SPECS if specs is None else specs
    if form not in source:
        if form not in SUPPORTED_FORMS:
            _refused(form, "form", f"unknown form {form!r}.", "Choose a form with a sourced entry specification.")
        _refused(form, "form", f"{form}: no sourced line list.", "Add and verify the official printed line list before entering this form.")

    fields = []
    for line, field_type in source[form]:
        if field_type not in FIELD_TYPES:
            _refused(form, line, f"{form}: line {line} has unknown field type {field_type!r}.", "Use amount, text, or checkbox for the sourced field type.")
        caption = registry.get((form, line))
        if not isinstance(caption, str) or not caption.strip():
            _refused(form, line, f"{form}: missing printed caption for line {line}.", "Add the verified official caption before enabling this input.")
        fields.append(EntryField(form=form, line=line, caption=caption.strip(), type=field_type))
    return tuple(fields)


__all__ = [
    "EntryField",
    "FIELD_TYPES",
    "FORM_SPECS",
    "SUPPORTED_FORMS",
    "build_form_fields",
]
