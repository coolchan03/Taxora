"""Printable print model for Form 1065 page 1 and Schedule K-1 (Form 1065).

The caller supplies, for each form, an ordered line list, the computed amounts,
and the printed caption text for every line. This module never invents a caption,
line order, or field ID:

- A line in line_order with no caption (or a blank caption) is refused.
- A value for a line not in line_order is refused.
- A line in line_order with no amount is kept as None and prints MISSING; it is
  never printed as zero, and the set is marked incomplete.
- A value of NONE marks a reviewed line with nothing to report; it prints "none".
- FIELD_NAME_MAP is the field-name mapping hook. It is empty until official field
  names are verified against the printed 2025 Form 1065 and K-1. Until then every
  row's field_id is None.

Amounts use taxora.money.money (exact decimal, cents, half-up). Synthetic inputs only
in tests; no government copy is produced here.
"""
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

from taxora.money import money
from .diagnostics import refuse

# Verified official field names are not yet available. Do not add entries without a source.
FIELD_NAME_MAP: Mapping[Tuple[str, str], str] = {}

PAGE1_FORM = "Form 1065 page 1"
K1_FORM = "Schedule K-1 (Form 1065)"
MISSING = "MISSING"
# A reviewed "nothing to report" entry for a line that has no amount on the form
# (an empty coded K-1 box or an unchecked K-1 checkbox). Prints "none", not 0.00,
# and counts as present for completeness.
NONE = "NONE"
# A coded K-1 entry whose information is on an attached statement, printed "STMT".
STMT = "STMT"


@dataclass(frozen=True)
class PrintRow:
    line: str
    caption: str
    amount: Optional[object]
    field_id: Optional[str]
    attachments: Tuple[str, ...]


@dataclass(frozen=True)
class PrintSet:
    form: str
    rows: Tuple[PrintRow, ...]
    attachments: Tuple[str, ...]

    @property
    def complete(self) -> bool:
        return all(row.amount is not None for row in self.rows)


def _clean_caption(form: str, line: str, captions: Mapping[str, str]) -> str:
    if line not in captions:
        raise refuse('Form 1065', 'see message', f"{form}: missing printed caption for line {line}", f"{form}: missing printed caption for line {line}")
    caption = captions[line]
    if not isinstance(caption, str) or not caption.strip():
        raise refuse('Form 1065', 'see message', f"{form}: missing printed caption for line {line}", f"{form}: missing printed caption for line {line}")
    return caption.strip()


def _clean_attachments(form: str, line: str, names: Sequence[str]) -> Tuple[str, ...]:
    cleaned = []
    for name in names:
        if not isinstance(name, str) or not name.strip():
            raise refuse('Form 1065', 'see message', f"{form}: blank attachment name on line {line}", f"{form}: blank attachment name on line {line}")
        cleaned.append(name.strip())
    return tuple(cleaned)


def _build(form: str, line_order: Sequence[str], values: Mapping[str, Optional[str]],
           captions: Mapping[str, str], attachments: Mapping[str, Sequence[str]],
           field_map: Mapping[Tuple[str, str], str]) -> PrintSet:
    order = tuple(line_order)
    unknown = [line for line in values if line not in order]
    if unknown:
        raise refuse('Form 1065', 'see message', f"{form}: unknown line {unknown[0]}", f"{form}: unknown line {unknown[0]}")
    unknown_att = [line for line in attachments if line not in order]
    if unknown_att:
        raise refuse('Form 1065', 'see message', f"{form}: unknown line {unknown_att[0]} for attachment", f"{form}: unknown line {unknown_att[0]} for attachment")

    rows = []
    set_attachments = []
    for line in order:
        caption = _clean_caption(form, line, captions)
        raw = values.get(line)
        amount = None if raw is None else raw if raw in (NONE, STMT) else money(raw)
        line_att = _clean_attachments(form, line, attachments.get(line, ()))
        set_attachments.extend(line_att)
        rows.append(PrintRow(
            line=line,
            caption=caption,
            amount=amount,
            field_id=field_map.get((form, line)),
            attachments=line_att,
        ))
    return PrintSet(form=form, rows=tuple(rows), attachments=tuple(set_attachments))


def build_page_print(form: str, line_order: Sequence[str], values: Mapping[str, Optional[str]],
                     captions: Mapping[str, str], attachments: Optional[Mapping[str, Sequence[str]]] = None,
                     field_map: Optional[Mapping[Tuple[str, str], str]] = None) -> PrintSet:
    """Print model for Form 1065 page 1. `form` is the caller's form key (e.g. '1065-p1')."""
    return _build(form, line_order, values, captions, attachments or {},
                  FIELD_NAME_MAP if field_map is None else field_map)


def build_k1_print(line_order: Sequence[str], values: Mapping[str, Optional[str]],
                   captions: Mapping[str, str], attachments: Optional[Mapping[str, Sequence[str]]] = None,
                   field_map: Optional[Mapping[Tuple[str, str], str]] = None) -> PrintSet:
    """Print model for one Schedule K-1 (Form 1065) set."""
    return _build(K1_FORM, line_order, values, captions, attachments or {},
                  FIELD_NAME_MAP if field_map is None else field_map)


def render_text(model: PrintSet) -> str:
    """Plain-text rendering of a print model. Missing amounts print MISSING, never 0.00."""
    out = [model.form, "-" * 78]
    for row in model.rows:
        value = (MISSING if row.amount is None else "none" if row.amount == NONE
                 else "STMT" if row.amount == STMT else f"{row.amount:.2f}")
        out.append(f"{row.line:>4}  {row.caption:<60} {value:>12}")
        for name in row.attachments:
            out.append(f"      attach: {name}")
    if not model.complete:
        out.append("One or more lines are MISSING; the set is incomplete.")
    return "\n".join(out) + "\n"
