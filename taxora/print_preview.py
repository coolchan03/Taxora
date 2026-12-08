"""Plain-text print preview and print for form and schedule print models.

A print model is a ``PrintModel`` (title plus ``PrintLine`` rows). Each row has a printed
line number, a caption, an amount and optional attachment names. Rendering produces
fixed-width plain-text pages. A missing amount prints ``MISSING``, never zero. A row with
a missing or blank caption, or a model with no title, is refused with ``ValueError``.

Printing goes through an injectable ``sender`` callable that receives the list of pages.
The default sender writes the pages to a text file in a scratch directory, so no Windows
printer is touched unless a caller supplies a real sender.
"""
from __future__ import annotations

import textwrap
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable, Iterable, Optional, Sequence

from taxora.diagnostics import DiagnosticError, make

WIDTH = 78
LINE_W = 4
AMOUNT_W = 14
CAPTION_W = WIDTH - LINE_W - 2 - 1 - AMOUNT_W  # 57
DEFAULT_PAGE_SIZE = 40
MISSING = "MISSING"
PAGE_BREAK = "\f"


@dataclass(frozen=True)
class PrintLine:
    line: str
    caption: Optional[str]
    amount: object = None  # Decimal, int, str or None
    attachments: tuple = field(default_factory=tuple)


@dataclass(frozen=True)
class PrintModel:
    title: str
    lines: tuple = field(default_factory=tuple)


def _refused(line, message, fix):
    raise DiagnosticError(make("blocker", "Print Preview", line, message, fix))


def _format_amount(amount: object, *, line="amount") -> str:
    if amount is None:
        return MISSING
    try:
        value = amount if isinstance(amount, Decimal) else Decimal(str(amount))
        return f"{value.quantize(Decimal('0.01')):,.2f}"
    except (InvalidOperation, TypeError, ValueError):
        _refused(line, f"Print amount {amount!r} is not a valid number.",
                 "Provide a finite reviewed amount with no more than two decimal places.")


def _validate(model: PrintModel) -> None:
    if not isinstance(model.title, str) or not model.title.strip():
        _refused("title", "Print model has no title.", "Provide the reviewed form or schedule title before printing.")
    for row in model.lines:
        if not isinstance(row.caption, str) or not row.caption.strip():
            _refused(row.line, f"Line {row.line!r} has a missing or blank caption.",
                     "Provide the verified printed caption before printing this line.")


def _row_block(row: PrintLine) -> list[str]:
    """Physical rows for one print line: caption (wrapped), amount on the first row, attachments after."""
    if not isinstance(row.attachments, tuple):
        _refused(row.line, "Print-line attachments must be a tuple of names.",
                 "Provide reviewed attachment names as a tuple.")
    seen_attachments = set()
    for name in row.attachments:
        if not isinstance(name, str) or not name.strip():
            _refused(row.line, "Print-line attachment names must be non-empty strings.",
                     "Provide a nonblank reviewed attachment name or remove the attachment.")
        normalized = name.strip()
        if normalized in seen_attachments:
            _refused(row.line, f"Print-line attachment {normalized!r} is duplicated.",
                     "List each attachment name once on the printed line.")
        seen_attachments.add(normalized)
    captions = textwrap.wrap(row.caption.strip(), width=CAPTION_W) or [""]
    amount = _format_amount(row.amount, line=row.line)
    block = []
    for index, text in enumerate(captions):
        number = row.line if index == 0 else ""
        amt = amount if index == 0 else ""
        block.append(f"{number:>{LINE_W}}  {text:<{CAPTION_W}} {amt:>{AMOUNT_W}}".rstrip())
    for name in row.attachments:
        for text in textwrap.wrap(f"Attachment: {name}", width=WIDTH - LINE_W - 2) or []:
            block.append(" " * (LINE_W + 2) + text)
    return block


def _header(title: str) -> list[str]:
    return [
        title.strip()[:WIDTH],
        "-" * WIDTH,
        f"{'Line':>{LINE_W}}  {'Caption':<{CAPTION_W}} {'Amount':>{AMOUNT_W}}",
        "-" * WIDTH,
    ]


def _paginate(blocks: list[list[str]], page_size: int) -> list[list[str]]:
    """Group blocks into pages of at most page_size body rows; a block moves whole to the next page when it fits."""
    if page_size < 1:
        _refused("page size", "Print page size must be at least 1.", "Use a positive page size for the print preview.")
    pages: list[list[str]] = []
    current: list[str] = []
    for block in blocks:
        if len(block) > page_size:
            # An oversized block is split so no page exceeds page_size.
            if current:
                pages.append(current)
                current = []
            for start in range(0, len(block), page_size):
                pages.append(block[start:start + page_size])
            continue
        if len(current) + len(block) > page_size:
            pages.append(current)
            current = []
        current.extend(block)
    if current or not pages:
        pages.append(current)
    return pages


def render_preview(model: PrintModel, *, page_size: int = DEFAULT_PAGE_SIZE) -> list[str]:
    """Return the model as a list of plain-text pages, each a string of lines joined by newlines."""
    _validate(model)
    blocks = [_row_block(row) for row in model.lines]
    bodies = _paginate(blocks, page_size)
    total = len(bodies)
    pages = []
    for number, body in enumerate(bodies, start=1):
        rows = _header(model.title) + body
        rows += ["-" * WIDTH, f"Page {number} of {total}".rjust(WIDTH)]
        pages.append("\n".join(rows))
    return pages


def write_to_scratch(pages: Sequence[str], scratch_dir: Path, *, name: str = "print") -> Path:
    """Write pages to scratch_dir/<name>.txt, separated by form feeds, and return the path."""
    if not isinstance(pages, (list, tuple)) or any(not isinstance(page, str) for page in pages):
        _refused("pages", "Print pages must be a list or tuple of strings.",
                 "Render the print model before writing its text pages.")
    if not isinstance(name, str) or not name.strip() or name in {".", ".."} or any(c in name for c in "\\/:"):
        _refused("filename", "Print scratch filename must be a simple name without path separators.",
                 "Provide a safe filename such as form-1040-preview.")
    scratch_dir = Path(scratch_dir)
    scratch_dir.mkdir(parents=True, exist_ok=True)
    path = scratch_dir / f"{name}.txt"
    path.write_text(PAGE_BREAK.join(pages) + "\n", encoding="utf-8")
    return path


def print_model(
    model: PrintModel,
    *,
    sender: Optional[Callable[[list[str]], object]] = None,
    scratch_dir: Optional[Path] = None,
    page_size: int = DEFAULT_PAGE_SIZE,
) -> object:
    """Render the model and hand the pages to sender. Refusal raises before any output is sent.

    The default sender writes the pages to a scratch file and returns its path. A real printer
    call belongs in a caller-supplied sender, which keeps this module testable on any platform.
    """
    pages = render_preview(model, page_size=page_size)
    if sender is None:
        target = Path(scratch_dir) if scratch_dir is not None else Path.cwd() / "scratch" / "print"
        safe_name = "".join(c if c.isalnum() else "_" for c in model.title.strip()) or "print"
        return write_to_scratch(pages, target, name=safe_name)
    return sender(pages)


__all__ = [
    "WIDTH",
    "PrintLine",
    "PrintModel",
    "print_model",
    "render_preview",
    "write_to_scratch",
]
